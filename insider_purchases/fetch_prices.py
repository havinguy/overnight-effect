"""Adjusted daily prices from VCI (unrounded, VND), one request per ticker, 10 s apart.

Uses src/fetch_vci_direct's request (the repo's price source) but keeps the raw precision: the repo
helper rounds to 0.01 thousand VND, which is coarse for heavily back-adjusted old prices.
VCI serves back-adjusted OHLC and unadjusted volume. Cache: data/prices/SYM.csv (gitignored).
Usage: python3 fetch_prices.py [SYM ...]   (default: every ticker with a planned purchase, plus VNINDEX)
"""
import json, sys, time
from pathlib import Path
import pandas as pd
from common import DATA, HERE
sys.path.insert(0, str(HERE.parent / "src"))
from fetch_vci_direct import fetch_raw_json, INDEX_CODES  # noqa: E402

OUT = DATA / "prices"
PAUSE = 10.0

def fetch(sym):
    if sym not in INDEX_CODES and not (len(sym) == 3):
        raise ValueError(sym)
    j, _ = fetch_raw_json(sym, 6000)
    d = (j["data"] if isinstance(j, dict) else j)
    if not d:
        return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"])
    d = d[0]
    t = pd.to_datetime(pd.Series(d["t"]).astype(int), unit="s") + pd.Timedelta(hours=7)
    df = pd.DataFrame({"date": t.dt.normalize(), "open": d["o"], "high": d["h"], "low": d["l"],
                       "close": d["c"], "volume": d["v"]})
    assert not df["date"].duplicated().any(), sym
    return df

def buy_tickers():
    out = []
    for f in sorted((DATA / "cafef").glob("*.json")):
        if any((x["PlanBuyVolume"] or 0) > 0 for x in json.loads(f.read_text())["Data"]):
            out.append(f.stem)
    return out

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    syms = sys.argv[1:] or ["VNINDEX"] + buy_tickers()
    for i, s in enumerate(syms):
        f = OUT / f"{s}.csv"
        if f.exists() and not sys.argv[1:]:
            continue
        for attempt in range(4):
            try:
                df = fetch(s); break
            except Exception as e:
                print("retry", s, type(e).__name__, str(e)[:100], flush=True)
                time.sleep(30)
        else:
            print("FAILED", s, flush=True); continue
        df.to_csv(f, index=False)
        print(i + 1, len(syms), s, len(df), flush=True)
        time.sleep(PAUSE)
