"""Paper test of the limit-up selling rule. Rules: limitup/paper_test/RULES.md. No orders, no broker.

Run (rebuilds the whole log from the first signal date):   python3 src/limitup_paper_test.py
    --full    scan every symbol now (otherwise: Fridays, or when no daily list exists). About 5 hours.
    --table   also print the per-case percent table
    --match   instead, compare this code with the frozen backtest on the snapshot (ends 2026-11-17)

Writes limitup/paper_test/local/cases.csv (gitignored) and limitup/paper_test/status.json (commit this one).
Never touches data/raw/, data/snapshots/ or DATA_CAP.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).parent))
import limitup_backtest as bt  # noqa: E402  (pure functions)
from fetch_vci_direct import HEADERS, URL, fetch  # noqa: E402
from limitup_fetch import FIELDS, HIST_URL, SYMBOLS_URL, get  # noqa: E402
from limitup_framework import paced_ratio  # noqa: E402  (the frozen sale rule)

DIR = bt.OUT / "paper_test"
FIRST, DEADLINE = "2026-12-30", "2027-06-30"
MOVED = frozenset((DIR / "moved_from_hnx.txt").read_text().split())   # RULES.md amendment 2
FEE, FEE_OLD = 0.00127, 0.0025          # RULES.md amendment 1: 0.127% decides, 0.25% is reported beside it
LIQ, SIZES, MAIN = 1e10, (10, 50), 10
NEED, PROGRESS, FULL, MAX_WAIT = 30, 30, 60, 20
GAP = 10.0                                  # seconds between Vietcap requests (amendment 3)
LIST_LIQ, FULL_EVERY = 5e9, 8               # daily list floor; a full scan is forced after this many days
MEASURES = ["rule", "open_only", "avg_0915_0929", "next_close", "hold_5"]


def last_finished(now: dt.datetime) -> str:
    """The latest calendar date whose session is over (now is Vietnam time)."""
    day = now.date() if (now.hour, now.minute) >= (15, 30) else now.date() - dt.timedelta(days=1)
    return day.isoformat()


def prepare(d: pd.DataFrame) -> pd.DataFrame:
    d = d.sort_values("date").drop_duplicates("date").reset_index(drop=True)
    d["ref"], d["hose"], _ = bt.reference(d)
    d["traded"] = (d.volume > 0) & (d.open > 0) & (d.ref > 0) & (d.close > 0)
    d["liq"] = d.value.fillna(0).rolling(20, min_periods=20).median().shift(1)
    return d


def fits_by_0929(x: pd.DataFrame, shares: int) -> bool:
    early = x[x.time <= "09:29"]
    return int(sum(int(0.10 * v // 100) * 100 for v in early.v)) >= shares


def window_ratio(x: pd.DataFrame) -> float:
    """09:15-09:29 volume-weighted minute close over the first bar's open."""
    w = x[x.time <= "09:29"]
    if not len(w):
        w = x.head(1)
    return float((w.c * w.v).sum() / w.v.sum() / x.o.iloc[0])


def evaluate(data: dict, index: pd.DataFrame, minutes, first: str, last: str, signal_end: str | None = None,
             fee: float = FEE) -> pd.DataFrame:
    """All cases with signal date in [first, signal_end or last], using nothing dated after `last`.

    data: symbol -> daily frame (prepare()d); index: date, open, close; minutes(sym, date) -> frame(time,o,c,v) or None.
    """
    index = index[index.date <= last].sort_values("date").reset_index(drop=True)
    pos = {d: i for i, d in enumerate(index.date)}
    iopen, iclose = index.open.to_numpy(float), index.close.to_numpy(float)
    rows = []
    for sym, d in sorted(data.items()):
        d = d[d.date <= last].reset_index(drop=True)
        if d.empty:
            continue
        group = "moved_from_hnx" if sym in MOVED else "main"
        sel = (d.hose & (d.volume > 0) & (np.abs(d.close - d.ceiling) < 0.5) & (d.liq >= LIQ)
               & (d.date >= first) & (d.date <= (signal_end or last)))
        for t in np.flatnonzero(sel.to_numpy()):
            date, close = d.date.iat[t], d.close.iat[t]
            if date not in pos:
                continue
            it = pos[date]
            # first traded session, and first traded session not locked at the floor
            nxt, sale, carry, carry_nxt = None, None, 1.0, 1.0
            for u in range(t + 1, len(d)):
                if d.date.iat[u] not in pos or not d.traded.iat[u]:
                    continue
                if pos[d.date.iat[u]] > it + MAX_WAIT:
                    break
                if nxt is None:
                    nxt, carry_nxt = u, carry
                if d.high.iat[u] > d.floor.iat[u] + 0.5:
                    sale = u
                    break
                carry *= d.close.iat[u] / d.ref.iat[u]

            base = {"date": date, "sym": sym, "group": group, "sale_date": None}
            base.update({m: np.nan for m in [*MEASURES, "rule_fee25"]})

            def close_measure(u, c):
                return (1 - fee) * (c * d.close.iat[u] / d.ref.iat[u] - 1) - (iclose[pos[d.date.iat[u]]] / iclose[it] - 1)

            if nxt is not None:
                base["next_close"] = close_measure(nxt, carry_nxt)
            if it + 5 < len(index):
                target, c5 = index.date.iat[it + 5], 1.0
                for u in range(t + 1, len(d)):
                    if not d.traded.iat[u] or d.date.iat[u] not in pos:
                        continue
                    if d.date.iat[u] >= target:
                        base["hold_5"] = close_measure(u, c5)
                        break
                    c5 *= d.close.iat[u] / d.ref.iat[u]

            x, status = None, "open"
            if sale is not None:
                s_date = d.date.iat[sale]
                is_next = pos[s_date] == it + 1
                m = iopen[pos[s_date]] / iclose[it] - 1
                gross = carry * d.open.iat[sale] / d.ref.iat[sale]
                if not is_next and not d.hose.iat[sale] and d.ceiling.iat[sale] / d.ref.iat[sale] - 1 > 0.08:
                    gross = d.open.iat[sale] / close                   # moved off HOSE (../RULES.md)
                base["sale_date"] = s_date
                base["open_only"] = (1 - fee) * (gross - 1) - m
                x = minutes(sym, s_date)
                if x is None:
                    status = "dropped_no_minute" if len(index) - 1 - pos[s_date] >= 10 else "waiting_minute"
                else:
                    x = x[x.v > 0].sort_values("time")
                    status = "done"
                    base["avg_0915_0929"] = (1 - fee) * (gross * window_ratio(x) - 1) - m
            if status == "open" and len(index) - 1 - it >= MAX_WAIT:   # still unsold after 20 sessions
                status = "marked_unsold"
                end = index.date.iat[it + MAX_WAIT]
                held = d[(d.date > date) & (d.date <= end) & (d.volume > 0)]
                mark = float(np.prod(held.close / held.ref)) if len(held) else 1.0
                base["rule"] = (1 - fee) * (mark - 1) - (iclose[it + MAX_WAIT] / iclose[it] - 1)
                base["rule_fee25"] = (1 - FEE_OLD) * (mark - 1) - (iclose[it + MAX_WAIT] / iclose[it] - 1)

            for size in SIZES:
                shares = int(size * 1e6 // (close * 100)) * 100
                row = {**base, "size": size, "status": status if shares else "too_dear_for_one_lot", "fits": False}
                if shares and status == "done":
                    ratio, _ = paced_ratio(x, shares, "c", 1.0)
                    row["rule"] = (1 - fee) * (gross * ratio - 1) - m
                    row["rule_fee25"] = (1 - FEE_OLD) * (gross * ratio - 1) - m
                    row["fits"] = bool(pos[s_date] == it + 1 and sale == nxt and fits_by_0929(x, shares))
                rows.append(row)
    cols = ["date", "sym", "group", "size", "status", "sale_date", "fits", *MEASURES, "rule_fee25"]
    return pd.DataFrame(rows, columns=cols).sort_values(["date", "sym", "size"]).reset_index(drop=True)


FINAL = ("done", "marked_unsold", "dropped_no_minute", "too_dear_for_one_lot")


def verdict(cases: pd.DataFrame, last: str, complete: bool) -> dict:
    """Progress counts until the one verdict is due (RULES.md)."""
    m = cases[(cases.group == "main") & (cases["size"] == MAIN) & (cases.status != "too_dear_for_one_lot")]
    dates = sorted(d for d in m.date.unique() if d <= DEADLINE)
    out = {"signal_dates": len(dates), "verdict": None}
    due = len(dates) >= FULL or last >= DEADLINE
    if not due:
        out["progress"] = f"{len(dates)} of {FULL} signal dates" + (" (progress mark reached)" if len(dates) >= PROGRESS else "")
        return out
    if not complete:
        out["progress"] = "verdict due, but this run has missing data: run again"
        return out
    use = dates[:FULL]
    if len(use) < NEED:
        return {**out, "verdict": "NOT ENOUGH DATA"}
    v = m[m.date.isin(use)]
    if not v.status.isin(FINAL).all():
        out["progress"] = "verdict due, waiting for unfinished sales"
        return out
    s = bt.stat(v.rule, v.date)                                   # dropped cases have no value and are skipped
    fit = float(v.fits.mean())
    if s["mean_bp"] <= 0:
        word = "FAILS"
    elif s["mean_bp"] >= 100 and s["t"] >= 2 and fit >= 0.90:
        word = "HOLDS UP"
    else:
        word = "WEAKER"
    return {**out, "verdict": word, "mean_pct": round(s["mean_bp"] / 100, 3), "t": round(float(s["t"]), 2),
            "fit_share": round(fit, 3), "cases": int(s["n"]), "dates_used": len(use),
            "mean_pct_at_0.25_cost_not_deciding": round(float(v.rule_fee25.mean()) * 100, 3)}


def date_hashes(cases: pd.DataFrame) -> dict:
    """One hash per signal date whose rows are all final, so a revision by the source shows up."""
    out = {}
    for date, g in cases.groupby("date"):
        if g.status.isin(FINAL).all() and g.hold_5.notna().all():
            text = g.to_csv(index=False, float_format="%.6f")
            out[date] = hashlib.sha256(text.encode()).hexdigest()[:16]
    return out


def gaps(data: dict, days: list) -> list:
    """(symbol, date): a liquid HOSE stock with no row on a market day after its previous row."""
    out = []
    for sym, d in data.items():
        have = set(d.date)
        liquid = d[d.hose & (d.liq >= LIQ)]
        if liquid.empty:
            continue
        out += [(sym, day) for day in days if day >= FIRST and day > liquid.date.iat[0] and day not in have]
    return out


# ---------------------------------------------------------------- live source

class Paced(requests.Session):
    """One request at a time, at least `gap` seconds after the previous one finished. Retries go through here too.
    A refusal from the source stops the run."""

    def __init__(self, gap: float = GAP):
        super().__init__()
        self.gap, self.last_done, self.count = gap, None, 0

    def request(self, *args, **kwargs):
        if self.last_done is not None:
            time.sleep(max(0.0, self.gap - (time.monotonic() - self.last_done)))
        try:
            r = super().request(*args, **kwargs)
        finally:
            self.last_done = time.monotonic()
            self.count += 1
        if r.status_code in (401, 403, 429):
            raise SystemExit(f"Vietcap refused the request (HTTP {r.status_code}); run stopped")
        return r


def is_full_scan(today: dt.date, status: dict, forced: bool = False) -> bool:
    """Fridays, when there is no list yet, or when the last full scan is too old."""
    last = status.get("last_full_scan")
    if forced or today.weekday() == 4 or not status.get("daily_list") or not last:
        return True
    return (today - dt.date.fromisoformat(last)).days >= FULL_EVERY


def daily_list(data: dict) -> list:
    """From a full scan: HOSE stocks (or listed HNX movers) with a 20-session median value of at least VND 5bn."""
    out = []
    for sym, d in data.items():
        if len(d) >= 20 and (bool(d.hose.iloc[-1]) or sym in MOVED) and d.value.fillna(0).tail(20).median() >= LIST_LIQ:
            out.append(sym)
    return sorted(out)


def fetch_histories(session, symbols: list, start: str, last: str, cache: Path) -> tuple[dict, list, list]:
    """One symbol at a time. A symbol whose rows already reach `last` is reused if an interrupted run restarts."""
    data, failures, empty = {}, [], []
    cache.mkdir(parents=True, exist_ok=True)
    for i, sym in enumerate(symbols, 1):
        f = cache / f"{sym}.csv"
        try:
            if f.exists():
                d = pd.read_csv(f, dtype={"date": str})
            else:
                d = vci_history(session, sym, start, last)
                if len(d) and d.date.max() >= last:
                    d.to_csv(f, index=False)
        except Exception as e:  # listed in the status file
            failures.append(f"{sym}: {type(e).__name__}")
            continue
        if d.empty:
            empty.append(sym)
        else:
            data[sym] = prepare(d)
        if i % 50 == 0:
            print(f"  {i}/{len(symbols)} symbols", flush=True)
    return data, failures, empty

def vci_history(session, sym: str, start: str, end: str) -> pd.DataFrame:
    rows, page = [], 0
    while True:
        d = get(session, HIST_URL.format(sym), timeFrame="ONE_DAY", fromDate=start.replace("-", ""),
                toDate=end.replace("-", ""), page=page, size=1000)["data"]
        rows += d["content"]
        if d["last"] or not d["content"]:
            break
        page += 1
    x = pd.DataFrame([{v: r.get(k) for k, v in FIELDS.items()} for r in rows], columns=list(FIELDS.values()))
    x["date"] = x.date.astype(str).str[:10]
    return x[x.date <= end]


def vci_minutes(session, cache: Path | None = None, errors: list | None = None):
    def get_day(sym: str, date: str):
        f = cache / f"{sym}_{date}.csv" if cache else None
        if f and f.exists():
            return pd.read_csv(f, dtype={"time": str})
        to = int(pd.Timestamp(date + " 15:30", tz="Asia/Ho_Chi_Minh").timestamp())
        body = {"timeFrame": "ONE_MINUTE", "symbols": [sym], "to": to, "countBack": 300}
        for attempt in range(4):
            try:
                r = session.post(URL, json=body, headers=HEADERS, timeout=60)
                r.raise_for_status()
                j = r.json()
                time.sleep(0.2)
                break
            except (requests.RequestException, ValueError):
                time.sleep(3 * (attempt + 1))
        else:
            if errors is not None:
                errors.append(f"{sym} {date}: minute request failed")
            return None
        if not j:
            return None
        x = pd.DataFrame({k: j[0][k] for k in "tocv"}).astype(float)
        ts = pd.to_datetime(x.t.astype("int64"), unit="s", utc=True).dt.tz_convert("Asia/Ho_Chi_Minh")
        x["time"] = ts.dt.strftime("%H:%M")
        x = x[(ts.dt.strftime("%Y-%m-%d") == date) & (x.v > 0)][["time", "o", "c", "v"]]
        if not len(x):
            return None
        if f:
            f.parent.mkdir(parents=True, exist_ok=True)
            x.to_csv(f, index=False)
        return x
    return get_day


def only_one_run() -> Path:
    lock = DIR / "local" / "run.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    if lock.exists():
        try:
            os.kill(int(lock.read_text()), 0)
            sys.exit("A run is already going; not starting a second one.")
        except (ProcessLookupError, ValueError):
            pass
    lock.write_text(str(os.getpid()))
    return lock


def live(table: bool, force_full: bool = False) -> None:
    lock = only_one_run()
    started = time.monotonic()
    now = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).replace(tzinfo=None)
    last = last_finished(now)
    status_path = DIR / "status.json"
    old = json.loads(status_path.read_text()) if status_path.exists() else {}
    full = is_full_scan(now.date(), old, force_full)
    session = Paced()
    ix = fetch("VNINDEX", 400, session=session)
    ix["date"] = ix.date.dt.strftime("%Y-%m-%d")
    index = ix[ix.date <= last][["date", "open", "close", "open_suspicious"]]
    if index.empty:
        sys.exit("VN-Index returned nothing; no run.")
    last = index.date.max()

    local = DIR / "local" / "cases.csv"
    saved = pd.read_csv(local) if local.exists() else pd.DataFrame(columns=["sym", "date"])
    held = set(saved.sym)                                        # every stock with a saved case is always fetched
    if full:
        listed = get(session, SYMBOLS_URL)
        symbols = {x["symbol"] for x in listed if x.get("type") == "STOCK" and len(x["symbol"]) == 3}
    else:
        symbols = set(old["daily_list"])
    symbols = sorted(symbols | held)
    start = (dt.date.fromisoformat(FIRST) - dt.timedelta(days=120)).isoformat()

    print(f"last finished session {last}; {'FULL' if full else 'daily'} scan of {len(symbols)} symbols, "
          f"about {len(symbols) * (GAP + 1) / 60:.0f} minutes", flush=True)
    data, failures, empty = fetch_histories(session, symbols, start, last, DIR / "local" / "daily" / f"{last}")

    failures += [f"{s}: has saved cases but the source returned no rows" for s in sorted(set(saved.sym) - set(data))
                 if not any(f.startswith(s + ":") for f in failures)]
    minute_errors: list = []
    cases = evaluate(data, index, vci_minutes(session, DIR / "local" / "minute", minute_errors), FIRST, last)
    failures += minute_errors
    lost = sorted(set(zip(saved.sym, saved.date)) - set(zip(cases.sym, cases.date)))
    failures += [f"{s}: saved case of {d} not reproduced by this run" for s, d in lost]
    off_index = sorted({x for d in data.values() for x in d.date[(d.date >= FIRST) & (d.volume > 0)]} - set(index.date))
    failures += [f"VNINDEX: no bar for {d}, which stocks traded" for d in off_index]

    DIR.mkdir(parents=True, exist_ok=True)
    local.parent.mkdir(exist_ok=True)
    if not lost:                                                # never overwrite saved cases with fewer
        cases.to_csv(local, index=False, float_format="%.6f")
    days = sorted(index.date)
    missing_rows = gaps(data, days)
    hashes = date_hashes(cases) if full and not failures else {}   # a short list cannot be compared
    first_hashes = old.get("date_hashes", {})
    changed = sorted(d for d, h in first_hashes.items() if d in hashes and hashes[d] != h)
    keep = {**hashes, **first_hashes}                             # the first hash of a date is never replaced
    result = old.get("result") if old.get("result", {}).get("verdict") else None      # one verdict, then frozen
    if not result:
        result = verdict(cases, last, complete=full and not failures)    # the verdict needs a full scan
        if not full and result.get("progress", "").startswith("verdict due"):
            result["progress"] = "verdict due, waiting for the Friday full scan"
    main = cases[cases["size"] == MAIN]
    status = {
        "run_at_vietnam": now.strftime("%Y-%m-%d %H:%M"), "last_finished_session": last, "first_signal_date": FIRST,
        "scan": "full" if full else "daily",
        "last_full_scan": now.date().isoformat() if full and not failures else old.get("last_full_scan"),
        # case stocks join the list unlabelled: the status file never says which stock had a case
        "daily_list": sorted(set(daily_list(data) if full and not failures else old.get("daily_list", [])) | held | set(cases.sym)),
        "vietcap_requests": session.count, "run_minutes": round((time.monotonic() - started) / 60, 1),
        "symbols_queried": len(symbols), "symbols_with_rows": len(data), "symbols_with_no_rows": len(empty),
        "moved_from_hnx_symbols": len(MOVED & set(data)),
        "cases_by_group": main.group.value_counts().to_dict(), "cases_by_status": main.status.value_counts().to_dict(),
        "fetch_failures": failures, "missing_stock_days": [f"{s} {d}" for s, d in missing_rows][:200],
        "missing_stock_days_count": len(missing_rows),
        "cases_waiting_or_dropped_for_minutes": [f"{r.sym} {r.date}" for r in main.itertuples()
                                                 if r.status in ("waiting_minute", "dropped_no_minute")],
        "index_open_suspicious_days": sorted(index.date[index.open_suspicious.astype(bool) & (index.date >= FIRST)]),
        "dates_whose_finished_rows_changed": changed, "date_hashes": dict(sorted(keep.items())), "result": result,
    }
    status_path.write_text(json.dumps(status, indent=1) + "\n")

    for k, v in status.items():
        if k not in ("date_hashes", "missing_stock_days", "daily_list"):
            print(f"{k}: {v}")
    print(f"daily_list: {len(status['daily_list'])} symbols")
    lock.unlink(missing_ok=True)
    if failures or missing_rows:
        print("WARNING: data is missing (listed above and in status.json). Run again; no verdict is taken on failures.")
    if table:
        print_table(cases)


def print_table(cases: pd.DataFrame) -> None:
    if cases.empty:
        print("per-case table: no cases yet")
        return
    t = cases.copy()
    t[[*MEASURES, "rule_fee25"]] = (t[[*MEASURES, "rule_fee25"]] * 100).round(2)
    print(t.to_string(index=False, na_rep="-"))


# ---------------------------------------------------------------- match against the frozen backtest

def match() -> None:
    """Event by event against events.csv and framework_events.csv, signals 2023-09-11..2026-11-10."""
    lo, hi, cut = "2023-09-11", "2026-11-10", "2026-11-17"
    snap = bt.SNAP
    data = {f.name.split(".")[0]: pd.read_csv(f) for f in sorted((snap / "prices").glob("*.csv.gz"))}
    raw = {s: d[d.date <= cut].sort_values("date").drop_duplicates("date").reset_index(drop=True) for s, d in data.items() if len(d)}
    data = {s: prepare(d.copy()) for s, d in raw.items()}
    vni = pd.read_csv(snap / "VNINDEX.csv")
    vni["date"] = vni.date.astype(str).str[:10]
    # the frozen runs blank two corrupt dates; do the same here
    for sym, d in data.items():
        bad = d.date.isin(["2021-04-12", "2024-10-21"])
        d.loc[bad, "hose"] = False
        d.loc[bad, "ref"] = raw[sym].loc[bad, "ref"]

    def minutes(sym, date):
        f = snap / "minute" / f"{sym}_{date}.csv.gz"
        if not f.exists():
            return None
        x = pd.read_csv(f)
        x = x[(x.date == date) & (x.v > 0)]
        return x[["time", "o", "c", "v"]] if len(x) else None

    cases = evaluate(data, vni[["date", "open", "close"]], minutes, lo, cut, signal_end=hi, fee=FEE_OLD)   # frozen cost
    c = cases[cases["size"] == 10].set_index(["sym", "date"])
    e = pd.read_csv(snap / "events.csv")
    e = e[(e.date >= lo) & (e.date <= hi)]
    liq = {s: dict(zip(d.date, d.liq)) for s, d in data.items()}
    e = e[[liq[r.sym].get(r.date, 0) >= LIQ for r in e.itertuples()]].set_index(["sym", "date"])
    print("events: frozen", len(e), "this code", len(c), "only frozen", len(e.index.difference(c.index)),
          "only here", len(c.index.difference(e.index)))
    j = e.join(c, how="inner", rsuffix="_here")
    mine_open = j.open_only
    frozen_open = (1 - FEE_OLD) * j.H - j.m_vni
    print("sale date identical:", int((j.exit == j.sale_date).sum()), "of", len(j))
    print("open-only measure, max abs difference (pct points):", float((mine_open - frozen_open).abs().max()) * 100,
          "rows differing > 0.001 pct:", int(((mine_open - frozen_open).abs() > 1e-5).sum()))
    fe = pd.read_csv(snap / "framework_events.csv")
    fe = fe[(fe.trig >= lo) & (fe.trig <= hi)]
    ga, gb = (fe.A / fe.cost + 1.0015) / 0.9975, (fe.B / fe.cost + 1.0015) / 0.9975
    fe = fe.assign(H_rule=gb / ga - 1, date=fe.trig).set_index(["sym", "date"])
    k = c.join(fe[["H_rule", "exitB"]], how="inner")
    missing_in_here = fe.index.difference(c.index)
    idx = vni.set_index("date")
    m = idx.open.reindex(k.sale_date).to_numpy() / idx.close.reindex(k.index.get_level_values("date")).to_numpy() - 1
    diff = k.rule - ((1 - FEE_OLD) * k.H_rule - m)
    print("framework triggers", len(fe), "found here", len(k), "not found", len(missing_in_here),
          "| sale date identical:", int((k.exitB == k.sale_date).sum()))
    print("rule measure vs framework sale: max abs difference (pct points):", float(diff.abs().max()) * 100,
          "rows differing > 0.001 pct:", int((diff.abs() > 1e-5).sum()))
    print("statuses:", c.status.value_counts().to_dict())


if __name__ == "__main__":
    if "--match" in sys.argv:
        match()
    else:
        live("--table" in sys.argv, "--full" in sys.argv)
