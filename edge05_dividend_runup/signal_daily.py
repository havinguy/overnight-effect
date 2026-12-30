"""Paper signals for the pre-ex-dividend run-up (RULES.md). Lists what to buy at today's close and what to sell.
Paper only: reads public data, places no orders. Run after about 14:00 Vietnam time, before the 14:30 close.
Usage: python3 signal_daily.py [YYYY-MM-DD]
Future sessions are counted as weekdays: check for exchange holidays by hand."""
import datetime as dt, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import requests
import fetch as F

HERE = Path(__file__).resolve().parent

def main(today):
    syms = set((HERE / "hose_tickers.txt").read_text().split())   # HOSE names with a 2025-26 notice; refresh yearly
    r = requests.get(F.EVENTS, headers=F.UA, timeout=60, params=dict(fromDate=str(today - dt.timedelta(90)),
                     toDate=str(today + dt.timedelta(120)), eventCode="DIV", page=0, size=2000))
    r.raise_for_status()
    d = r.json()["data"]
    assert d["totalPages"] <= 1, "event list truncated"
    ev = {}
    for x in d["content"]:
        if x["ticker"] in syms and x.get("publicDate") and x.get("exrightDate"):
            key = (x["ticker"], x["exrightDate"][:10])
            pub = x["publicDate"][:10]
            ev[key] = min(pub, ev.get(key, pub))
    bday = lambda a, n: np.busday_offset(a, n, roll="forward").astype(dt.date)
    found = False
    for (sym, ex), pub in sorted(ev.items()):
        ex, pub = dt.date.fromisoformat(ex), dt.date.fromisoformat(pub)
        if not (pub < ex <= pub + dt.timedelta(90)):
            continue
        x = bday(ex, 0)
        first = bday(pub + dt.timedelta(1), 0)
        entry, exit_ = max(first, bday(x, -15)), bday(x, -1)
        if today == exit_ and entry < exit_:
            print(f"SELL at today's close (only if bought): {sym}  ex-date {ex}"); found = True
        if today != entry or np.busday_count(entry, exit_) < 2:
            continue
        time.sleep(1.5)
        c = requests.post(F.F.URL, timeout=60, headers=F.F.HEADERS, json={"timeFrame": "ONE_DAY", "symbols": [sym],
                          "to": int(time.time()), "countBack": 90}).json()
        c = (c["data"] if isinstance(c, dict) else c)
        if not c:
            continue
        c = c[0]
        days = pd.to_datetime(pd.Series(c["t"]).astype(int), unit="s") + pd.Timedelta(hours=7)
        past = days.dt.date < today
        value = pd.Series(c["accumulatedValue"])[past].tail(60).fillna(0)     # VND million
        if len(value) < 60 or value.median() < 1000:
            continue
        prev = pd.Series(c["c"])[past].iloc[-1]
        print(f"BUY at today's close: {sym}  sell {exit_}  ex-date {ex}  notice {pub}  "
              f"do not buy at or above {prev * 1.065:,.0f}  (last close {prev:,.0f}, max lots for VND 9m: {int(9e6 // (prev * 100))})")
        found = True
    if not found:
        print("no action", today)

if __name__ == "__main__":
    main(dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date())
