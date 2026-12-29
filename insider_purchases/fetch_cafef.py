"""Pull CafeF's structured insider-transaction records (GDCoDong) for each ticker.

Gives what HOSE's headline does not: planned buy/sell volume, planned window, insider name and role.
CafeF's own "PublishedDate" is NOT used for timing (it often falls after the window opened).
Cache: data/cafef/TICKER.json (gitignored). Tickers come from the cached HOSE headlines.
Usage: python3 fetch_cafef.py [TICKER ...]
"""
import json, sys, time
from pathlib import Path
import requests
from common import DATA, hose_rows, ticker_of

OUT = DATA / "cafef"
URL = "https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/GDCoDong.ashx"
PAUSE = 2.0

def fetch(session, sym):
    for attempt in range(5):
        try:
            r = session.get(URL, params=dict(Symbol=sym, StartDate="", EndDate="", PageIndex=1, PageSize=5000),
                            headers={"User-Agent": "Mozilla/5.0"}, timeout=90)
            r.raise_for_status()
            j = r.json()
            assert j.get("Success", True) and j.get("Data") is not None, str(j)[:200]
            return j["Data"]
        except Exception as e:
            print("retry", sym, type(e).__name__, flush=True)
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"gave up on {sym}")

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    syms = sys.argv[1:] or sorted({t for t in map(ticker_of, hose_rows()) if t})
    s = requests.Session()
    for i, sym in enumerate(syms):
        f = OUT / f"{sym}.json"
        if f.exists() and not sys.argv[1:]:
            continue
        d = fetch(s, sym)
        assert d["TotalCount"] == len(d["Data"]), (sym, d["TotalCount"], len(d["Data"]))
        f.write_text(json.dumps(d, ensure_ascii=False))
        print(i + 1, len(syms), sym, d["TotalCount"], flush=True)
        time.sleep(PAUSE)
