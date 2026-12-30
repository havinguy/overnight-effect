"""PAPER ONLY: list held stocks that closed at the HOSE ceiling and log the hold-to-next-open result.

Rules as in limitup/RULES.md. No broker connection, no orders.
Run after the close (about 15:00 Vietnam time):  python3 src/limitup_paper.py
  --holdings FILE   one ticker per line (default limitup/holdings.txt)
  --date YYYY-MM-DD scan as of that date (default today in Vietnam)
Appends to limitup/paper_log.csv and fills earlier rows once their exit session has traded.
Both files are gitignored (your holdings; downloaded prices). Separate from the forward logger
src/track_forward.py; does not touch data/raw/ or DATA_CAP.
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
from fetch_vci_direct import fetch  # noqa: E402
from limitup_fetch import FIELDS, HIST_URL, get  # noqa: E402

LOG = bt.OUT / "paper_log.csv"
COLS = ["signal_date", "sym", "ceiling_close", "liquid", "status", "exit_date", "exit_open", "hold_return",
        "vnindex_overnight", "extra_after_fees"]


def history(session, sym: str, end: str) -> pd.DataFrame:
    start = (dt.date.fromisoformat(end) - dt.timedelta(days=200)).strftime("%Y%m%d")
    rows = get(session, HIST_URL.format(sym), timeFrame="ONE_DAY", fromDate=start, toDate=end.replace("-", ""),
               page=0, size=1000)["data"]["content"]
    d = pd.DataFrame([{v: r.get(k) for k, v in FIELDS.items()} for r in rows], columns=list(FIELDS.values()))
    d["date"] = d.date.str[:10]
    d = d[d.date <= end].sort_values("date").reset_index(drop=True)
    d["ref_vci"] = d.ref
    d["ref"], d["hose"], _ = bt.reference(d)
    d["traded"] = (d.volume > 0) & (d.open > 0) & (d.ref > 0) & (d.close > 0)
    d["liq"] = d.value.fillna(0).rolling(20, min_periods=20).median().shift(1)
    return d


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--holdings", type=Path, default=bt.OUT / "holdings.txt")
    ap.add_argument("--date", default=(dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date().isoformat())
    args = ap.parse_args()
    if not args.holdings.exists():
        sys.exit(f"Create {args.holdings} with one held ticker per line.")
    held = sorted({x.strip().upper() for x in args.holdings.read_text().splitlines() if x.strip() and x[0] != "#"})
    log = pd.read_csv(LOG, dtype={"signal_date": str, "exit_date": str}) if LOG.exists() else pd.DataFrame(columns=COLS)
    log = log.astype(object)

    ix = fetch("VNINDEX", 200)
    ix["date"] = ix.date.dt.strftime("%Y-%m-%d")
    ix = ix[ix.date <= args.date].reset_index(drop=True)
    cal = {d: i for i, d in enumerate(ix.date)}

    session, data, failed = requests.Session(), {}, []
    for sym in sorted(set(held) | set(log.sym[log.status == "pending"])):
        try:
            data[sym] = history(session, sym, args.date)
        except Exception as e:
            failed.append(f"{sym}: {e}")

    for i, row in log[log.status == "pending"].iterrows():
        d = data.get(row.sym)
        if d is None or row.signal_date not in set(d.date):
            continue
        t = int(d.index[d.date == row.signal_date][0])
        a = {c: d[c].to_numpy() for c in d.columns}
        status, H, _, m, s, _ = bt.exit_trade(a, t, cal, ix, {}, "open")
        if status == "ok":
            log.loc[i, ["status", "exit_date", "exit_open", "hold_return", "vnindex_overnight", "extra_after_fees"]] = [
                "filled", a["date"][s], a["open"][s], round(H, 5), round(m, 5), round((1 - bt.FEE) * H - m, 5)]

    hits = []
    for sym in held:
        d = data.get(sym)
        if d is None or d.empty or d.date.iloc[-1] != args.date:
            continue
        last = d.iloc[-1]
        if last.hose and last.volume > 0 and abs(last.close - last.ceiling) < 0.5:
            liquid = bool(last.liq >= bt.LIQ)
            hits.append((sym, last.close, liquid))
            if not ((log.sym == sym) & (log.signal_date == args.date)).any():
                log.loc[len(log), ["signal_date", "sym", "ceiling_close", "liquid", "status"]] = [
                    args.date, sym, last.close, liquid, "pending"]

    bt.OUT.mkdir(exist_ok=True)
    log.to_csv(LOG, index=False)
    print(f"{args.date}: {len(hits)} of {len(held)} held stocks closed at the HOSE ceiling")
    for sym, px, liquid in hits:
        note = "rule applies: hold, sell at the next open (ATO)" if liquid else "below the liquidity floor: not tested"
        print(f"  {sym}  close {px:,.0f}  -> {note}")
    stale = [s for s in held if s in data and (data[s].empty or data[s].date.iloc[-1] != args.date)]
    if stale:
        print("No bar for this date (holiday, halt or data not yet published):", ", ".join(stale))
    if failed:
        print("FAILED to fetch:", *failed, sep="\n  ")
    done = log[(log.status == "filled") & (log.liquid.astype(str) == "True")]
    if len(done):
        x = done.extra_after_fees.astype(float)
        print(f"Paper log: {len(x)} filled, mean extra {x.mean() * 1e4:.0f} bp, share positive {(x > 0).mean():.0%}")


if __name__ == "__main__":
    main()
