"""PAPER ONLY daily check for the limit-up exit framework (limitup/framework/RULES.md). No broker, no orders.

Reads limitup/framework/tool/holdings.csv (ticker,shares,bought_on), says in plain words what to do tomorrow,
and keeps a paper log that is filled in once the sale morning has traded.
Usage: python3 src/limitup_daily.py [--date YYYY-MM-DD] [--holdings FILE] [--log FILE]
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).parent))
import limitup_backtest as bt  # noqa: E402
import limitup_framework as fw  # noqa: E402
import limitup_minute as mn  # noqa: E402
from fetch_vci_direct import fetch  # noqa: E402
from limitup_fetch import FIELDS, HIST_URL, get  # noqa: E402

TOOL = bt.OUT / "framework" / "tool"
COLS = ["signal_date", "ticker", "shares", "ceiling_close", "status", "sale_date", "open_price",
        "first_minute_volume", "order_within_10pct", "rule_price_vs_ceiling_close"]


def history(session, sym: str, start: str, end: str) -> pd.DataFrame:
    rows, page = [], 0
    while True:
        d = get(session, HIST_URL.format(sym), timeFrame="ONE_DAY", fromDate=start.replace("-", ""),
                toDate=end.replace("-", ""), page=page, size=1000)["data"]
        rows += d["content"]
        if d["last"] or not d["content"]:
            break
        page += 1
    x = pd.DataFrame([{v: r.get(k) for k, v in FIELDS.items()} for r in rows], columns=list(FIELDS.values()))
    x["date"] = x.date.str[:10]
    x = x[x.date <= end].sort_values("date").reset_index(drop=True)
    x["ref_vci"] = x.ref
    x["ref"], x["hose"], _ = bt.reference(x)
    x["traded"] = (x.volume > 0) & (x.open > 0) & (x.ref > 0) & (x.close > 0)
    return x


def fill_log(log: pd.DataFrame, data: dict, session, say) -> None:
    for i, r in log[log.status == "pending"].iterrows():
        d = data.get(r.ticker)
        if d is None or r.signal_date not in set(d.date):
            continue
        t = int(d.index[d.date == r.signal_date][0])
        carry = 1.0
        for s in range(t + 1, len(d)):
            row = d.iloc[s]
            if not row.traded:
                continue
            if row.high <= row.floor + 0.5:                       # locked at the floor: rule 5
                carry *= row.close / row.ref
                continue
            x = fw.minute_bars(r.ticker, row.date, session)
            ratio, vol = 1.0, None
            if x is not None:
                ratio, _ = fw.paced_ratio(x, int(r.shares) // 100 * 100, "c", 1.0)
                vol = float(x.v.iloc[0]) if x.time.iloc[0] == "09:15" else 0.0
            gain = carry * row.open / row.ref * ratio - 1
            log.loc[i, ["status", "sale_date", "open_price", "first_minute_volume", "order_within_10pct",
                        "rule_price_vs_ceiling_close"]] = [
                "filled", row.date, row.open, vol, None if vol is None else bool(r.shares <= 0.10 * vol), round(gain, 5)]
            break
        if log.status[i] == "pending" and len(d) > t + 1:
            say(f"{r.ticker}: the sale from {r.signal_date} is still not done (floor or no trade). "
                f"Place the ATO sell order again next session.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=(dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date().isoformat())
    ap.add_argument("--holdings", type=Path, default=TOOL / "holdings.csv")
    ap.add_argument("--log", type=Path, default=TOOL / "paper_log.csv")
    args = ap.parse_args()
    if not args.holdings.exists():
        sys.exit(f"First make {args.holdings}: copy holdings_example.csv and put your own shares in it.")
    mn.OUT = TOOL / ".cache"                       # never mix live bars into the research snapshot
    fw.minute_bars = _live_minutes
    mn.OUT.mkdir(parents=True, exist_ok=True)

    hold = pd.read_csv(args.holdings, dtype={"ticker": str, "bought_on": str})
    hold["ticker"] = hold.ticker.str.strip().str.upper()
    log = pd.read_csv(args.log, dtype={"signal_date": str, "sale_date": str}) if args.log.exists() else pd.DataFrame(columns=COLS)
    log = log.astype(object)
    lines: list[str] = []
    say = lines.append

    ix = fetch("VNINDEX", 1500)
    days = [d for d in ix.date.dt.strftime("%Y-%m-%d") if d <= args.date]
    if not days or days[-1] != args.date:
        say(f"No market data for {args.date} (weekend, holiday, or not published yet). Last session: {days[-1] if days else '?'}.")

    session, data = requests.Session(), {}
    first = min([*hold.bought_on, *log.signal_date[log.status == "pending"], args.date])
    start = (dt.date.fromisoformat(first) - dt.timedelta(days=90)).isoformat()
    for sym in sorted(set(hold.ticker) | set(log.ticker[log.status == "pending"])):
        try:
            data[sym] = history(session, sym, start, args.date)
        except Exception as e:  # reported to the user, never silently skipped
            say(f"{sym}: COULD NOT GET DATA ({e}). Check this one by hand.")

    fill_log(log, data, session, say)

    for h in hold.itertuples():
        d = data.get(h.ticker)
        if d is None:
            continue
        if d.empty or d.date.iloc[-1] != args.date:
            say(f"{h.ticker}: no price for {args.date} yet. Run again later.")
            continue
        last = d.iloc[-1]
        if not (last.hose and last.volume > 0 and abs(last.close - last.ceiling) < 0.5):
            say(f"{h.ticker}: nothing to do.")
            continue
        before = d[d.date < h.bought_on].tail(20)
        since = [x for x in days if h.bought_on < x <= args.date]
        if len(before) < 20 or before.hose.sum() < 15 or before.value.fillna(0).median() < fw.LIQ10:
            say(f"{h.ticker}: closed at the ceiling, but this stock was not covered by the test (on HOSE for too short "
                f"a time, or traded under VND 10 billion a day when you bought). No instruction.")
            continue
        if len(since) < 2:
            say(f"{h.ticker}: closed at the ceiling, but your shares are not settled yet. Do nothing.")
            continue
        lots, odd = int(h.shares) // 100 * 100, int(h.shares) % 100
        say(f"{h.ticker}: closed at the ceiling ({last.close:,.0f}). Do NOT sell at today's close.\n"
            f"    If you had ALREADY decided to sell, tomorrow: before 09:15 place an ATO sell order for {lots:,} shares.\n"
            f"    If it is not all matched at 09:15, sell the rest in small pieces (at most a tenth of what trades each\n"
            f"    minute) until 09:30. If the price is stuck at the floor, try again the next day."
            + (f"\n    You also have {odd} odd-lot shares: they need a separate odd-lot limit order." if odd else "")
            + "\n    If you had not decided to sell: the test gives no reason to sell because of the ceiling.")
        if lots and not ((log.ticker == h.ticker) & (log.signal_date == args.date)).any():
            log.loc[len(log), ["signal_date", "ticker", "shares", "ceiling_close", "status"]] = [
                args.date, h.ticker, lots, last.close, "pending"]

    log.to_csv(args.log, index=False)
    done = log[log.status == "filled"]
    if len(done):
        x = done.rule_price_vs_ceiling_close.astype(float)
        say(f"\nPaper log: {len(x)} finished sales, {x.mean() * 100:+.2f}% on average against the ceiling close.")
    text = f"Check for {args.date} (paper only, no order was placed)\n\n" + "\n".join(lines) + "\n"
    (args.log.parent / "today.txt").write_text(text, encoding="utf-8")
    print(text)


def _live_minutes(sym: str, date: str, session):
    f = mn.OUT / f"{sym}_{date}.csv.gz"
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date().isoformat()
    if date >= today and f.exists():
        f.unlink()                                  # a same-day file may be partial
    if not f.exists():
        mn.pull(sym, date, session)
    if not f.exists():
        return None
    x = pd.read_csv(f)
    x = x[(x.date == date) & (x.v > 0)].sort_values("time")
    return x if len(x) else None


if __name__ == "__main__":
    main()
