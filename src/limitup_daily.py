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
            if x is None:                                         # no minute data yet: stays pending
                say(f"{r.ticker}: minute data for {row.date} is not available yet; the paper log will fill later.")
                break
            ratio, _ = fw.paced_ratio(x, int(r.shares) // 100 * 100, "c", 1.0)
            vol = float(x.v.iloc[0]) if x.time.iloc[0] == "09:15" else 0.0
            gain = carry * row.open / row.ref * ratio - 1
            log.loc[i, ["status", "sale_date", "open_price", "first_minute_volume", "order_within_10pct",
                        "rule_price_vs_ceiling_close"]] = [
                "filled", row.date, row.open, vol, bool(r.shares <= 0.10 * vol), round(gain, 5)]
            break
        untraded = d.iloc[t + 1:]
        if log.status[i] == "pending" and len(untraded) and not (untraded.traded & (untraded.high > untraded.floor + 0.5)).any():
            say(f"{r.ticker}: the sale from {r.signal_date} is still not done (floor or no trade). "
                f"Place the ATO sell order again next session.")


def read_holdings(path: Path) -> pd.DataFrame:
    hold = pd.read_csv(path, dtype=str).dropna(how="all")
    hold["ticker"] = hold.ticker.str.strip().str.upper()
    for i, raw in hold.bought_on.items():
        try:
            hold.loc[i, "bought_on"] = dt.date.fromisoformat(str(raw).strip()).isoformat()
        except ValueError:
            sys.exit(f"holdings.csv: cannot read the date '{raw}'. Write it as year-month-day, for example 2026-11-02. "
                     f"(Excel may change it: format the column as text.)")
    hold["shares"] = hold.shares.str.replace(",", "").astype(int)
    return hold


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="a past date to check; default is the last finished session")
    ap.add_argument("--holdings", type=Path, default=TOOL / "holdings.csv")
    ap.add_argument("--log", type=Path, default=TOOL / "paper_log.csv")
    args = ap.parse_args()
    if not args.holdings.exists():
        sys.exit(f"First make {args.holdings}: copy holdings_example.csv and put your own shares in it.")
    mn.OUT = TOOL / ".cache"                       # never mix live bars into the research snapshot
    fw.minute_bars = _live_minutes
    mn.OUT.mkdir(parents=True, exist_ok=True)

    hold = read_holdings(args.holdings)
    log = pd.read_csv(args.log, dtype={"signal_date": str, "sale_date": str}) if args.log.exists() else pd.DataFrame(columns=COLS)
    log = log.astype(object)
    lines: list[str] = []
    say = lines.append

    ix = fetch("VNINDEX", 1500)
    now = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)
    today = now.date().isoformat()
    # today's bar is only a close after about 15:00 Vietnam time; before that it is a half-finished day
    last_done = today if now.hour >= 15 else (now.date() - dt.timedelta(days=1)).isoformat()
    cap = min(args.date or last_done, last_done)
    days = [d for d in ix.date.dt.strftime("%Y-%m-%d") if d <= cap]
    live = args.date is None
    args.date = days[-1]
    if live and now.hour >= 9 and now.hour < 15 and args.date < today:
        say("The market is open or about to close. This check uses the last FINISHED day; if it says sell and the "
            "09:00-09:15 auction has passed, sell with a limit order at the current best buy price.")

    session, data = requests.Session(), {}
    first = min([*hold.bought_on, *log.signal_date[log.status == "pending"], args.date])
    start = (dt.date.fromisoformat(first) - dt.timedelta(days=90)).isoformat()
    for sym in sorted(set(hold.ticker) | set(log.ticker[log.status == "pending"])):
        try:
            data[sym] = history(session, sym, start, args.date)
        except Exception as e:  # reported to the user, never silently skipped
            say(f"{sym}: COULD NOT GET DATA ({e}). Check this one by hand.")

    fill_log(log, data, session, say)

    for ticker, lots_held in hold.groupby("ticker"):
        d = data.get(ticker)
        if d is None:
            continue
        if d.empty or d.date.iloc[-1] != args.date:
            say(f"{ticker}: no price for {args.date}. It may be halted, or the data is late. Run again later.")
            continue
        last = d.iloc[-1]
        if not (last.hose and last.volume > 0 and abs(last.close - last.ceiling) < 0.5):
            say(f"{ticker}: nothing to do.")
            continue
        settled = lots_held[[sum(b < x <= args.date for x in days) >= 2 for b in lots_held.bought_on]]
        if settled.empty:
            say(f"{ticker}: closed at the ceiling, but your shares are not settled yet. Do nothing.")
            continue
        before = d[d.date < settled.bought_on.min()].tail(20)
        if len(before) < 20 or before.hose.sum() < 15 or before.value.fillna(0).median() < fw.LIQ10:
            say(f"{ticker}: closed at the ceiling, but this stock was not covered by the test (on HOSE for too short "
                f"a time, or traded under VND 10 billion a day when you bought). No instruction.")
            continue
        total = int(settled.shares.sum())
        lots, odd = total // 100 * 100, total % 100
        msg = (f"{ticker}: closed at the ceiling on {args.date} ({last.close:,.0f}).\n"
               f"    If you had ALREADY decided to sell: do it at the next open, not at that close.")
        if lots:
            msg += (f"\n    1. Before 09:15, place an ATO sell order for {lots:,} shares."
                    f"\n    2. An unmatched ATO order lapses at 09:15. Sell whatever is left with a limit order at the"
                    f"\n       current best buy price, a small piece at a time, and keep going until it is sold."
                    f"\n    3. If the price is stuck at the floor all day, do the same the next day.")
        if odd:
            msg += f"\n    {odd} odd-lot shares need a separate odd-lot limit order (not part of the test)."
        say(msg + "\n    If you had not decided to sell: the test gives no reason to sell because of the ceiling.")
        if lots and not ((log.ticker == ticker) & (log.signal_date == args.date)).any():
            log.loc[len(log), ["signal_date", "ticker", "shares", "ceiling_close", "status"]] = [
                args.date, ticker, lots, last.close, "pending"]

    log.to_csv(args.log, index=False)
    done = log[log.status == "filled"]
    if len(done):
        x = done.rule_price_vs_ceiling_close.astype(float)
        say(f"\nPaper log: {len(x)} finished sales, {x.mean() * 100:+.2f}% on average against the ceiling close.")
    text = f"Check of the close on {args.date} (paper only, no order was placed)\n\n" + "\n".join(lines) + "\n"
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
