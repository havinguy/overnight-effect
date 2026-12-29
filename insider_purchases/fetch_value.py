"""CafeF daily rows around each matched purchase: raw open/close/reference and matched value.

Only the windows needed for the liquidity floor and ceiling test are requested (30 rows a page).
Cache: data/value/SYM.json (gitignored). Usage: python3 fetch_value.py
"""
import datetime as dt, json, time
import pandas as pd
import requests
from common import DATA

OUT = DATA / "value"
URL = "https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx"
PAUSE = 1.0
BACK, FWD = 38, 5           # calendar days around publication

def get(session, sym, a, b, page):
    for attempt in range(5):
        try:
            r = session.get(URL, params=dict(Symbol=sym, StartDate=a.strftime("%m/%d/%Y"), EndDate=b.strftime("%m/%d/%Y"),
                            PageIndex=page, PageSize=30), headers={"User-Agent": "Mozilla/5.0"}, timeout=90)
            r.raise_for_status()
            return r.json()["Data"]
        except Exception as e:
            print("retry", sym, type(e).__name__, flush=True)
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"gave up on {sym}")

def windows(days):
    """Merge overlapping request windows."""
    out = []
    for d in sorted(days):
        a, b = d - dt.timedelta(BACK), d + dt.timedelta(FWD)
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    ev = pd.read_csv(DATA / "events_all.csv", parse_dates=["published"])
    ev = ev[ev.matched]
    s = requests.Session()
    for i, (sym, g) in enumerate(ev.groupby("sym")):
        f = OUT / f"{sym}.json"
        if f.exists():
            continue
        rows = {}
        for a, b in windows(g.published.dt.date):
            page = 1
            while True:
                d = get(s, sym, a, b, page)
                for x in d["Data"] or []:
                    rows[x["Ngay"]] = x
                time.sleep(PAUSE)
                if not d["Data"] or page * 30 >= d["TotalCount"]:
                    break
                page += 1
        f.write_text(json.dumps(list(rows.values()), ensure_ascii=False))
        print(i + 1, ev.sym.nunique(), sym, len(rows), flush=True)
