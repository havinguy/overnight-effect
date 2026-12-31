"""Download VCI corporate events and daily prices for every HOSE-feed ticker. Cut-off 2026-11-17.
Usage: python3 fetch.py events | prices      (cache under data/, gitignored)"""
import datetime as dt, json, sys, time
from pathlib import Path
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
sys.path.insert(0, str(HERE.parent / "src"))
import fetch_vci_direct as F  # noqa: E402

CUT = "2026-11-17"
CUT_UNIX = int(dt.datetime(2026, 11, 17, tzinfo=dt.timezone.utc).timestamp())
EVENTS = "https://iq.vietcap.com.vn/api/iq-insight-service/v1/events"
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://trading.vietcap.com.vn/"}

def retry(fn):
    for k in range(4):
        try:
            return fn()
        except Exception as e:
            print("retry", type(e).__name__, str(e)[:80], flush=True)
            time.sleep(10 * (k + 1))
    return fn()

def events():
    rows = []
    for code in ("DIV", "ISS"):
        page = 0
        while True:
            def go():
                r = requests.get(EVENTS, headers=UA, timeout=60, params=dict(fromDate="20070101", toDate="20261231",
                                 eventCode=code, page=page, size=1000))
                r.raise_for_status()
                return r.json()["data"]
            d = retry(go)
            rows += d["content"]
            print(code, page, d["totalPages"], len(rows), flush=True)
            page += 1
            time.sleep(2)
            if page >= d["totalPages"]:
                break
    (DATA / "events.json").write_text(json.dumps(rows, ensure_ascii=False))

def chart(sym):
    r = requests.post(F.URL, json={"timeFrame": "ONE_DAY", "symbols": [sym], "to": CUT_UNIX, "countBack": 6000},
                      headers=F.HEADERS, timeout=60)
    r.raise_for_status()
    j = r.json()
    d = j["data"] if isinstance(j, dict) else j
    if not d:
        return pd.DataFrame(columns=["date", "open", "close", "volume", "value"])
    d = d[0]
    t = pd.to_datetime(pd.Series(d["t"]).astype(int), unit="s") + pd.Timedelta(hours=7)
    df = pd.DataFrame({"date": t.dt.strftime("%Y-%m-%d"), "open": d["o"], "close": d["c"], "volume": d["v"],
                       "value": d["accumulatedValue"]})            # value: VND million, unadjusted
    return df[df.date <= CUT]

def prices(reverse=False):
    syms = ["VNINDEX"] + sorted(p.stem for p in (HERE.parent / "insider_purchases" / "data" / "cafef").glob("*.json"))
    for i, s in enumerate(syms[::-1] if reverse else syms):
        f = DATA / "prices" / f"{s}.csv"
        if f.exists():
            continue
        retry(lambda: chart(s)).to_csv(f, index=False)
        print(i + 1, len(syms), s, flush=True)
        time.sleep(1.5)

if __name__ == "__main__":
    {"events": events, "prices": prices, "prices-reverse": lambda: prices(True)}[sys.argv[1]]()
