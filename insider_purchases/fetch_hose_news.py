"""Pull HOSE disclosure-feed headlines (with publication timestamps), month by month.

Keeps only rows whose title mentions a transaction ("giao dịch"). Cache: data/hose/YYYY-MM.json
(gitignored; vendor data is never committed). Resumable: finished past months are skipped.
The `type` header is the public client id that www.hsx.vn's own page sends; it is not a credential.
Usage: python3 fetch_hose_news.py [first_month] [last_month] [--refresh]
"""
import calendar, datetime as dt, json, sys, time
from pathlib import Path
import requests

OUT = Path(__file__).parent / "data" / "hose"
URL = "https://api.hsx.vn/n/api/v1/1/news"
HDR = {"type": "HJ2HNS3SKICV4FNE", "Referer": "https://www.hsx.vn/"}
KEEP = ("id", "title", "postedDate", "publishFrom", "createdDate", "approvedDate", "relatedId", "catId", "code", "summary")
PAUSE = 2.0

def get(session, params):
    for attempt in range(5):
        try:
            r = session.get(URL, params=params, headers=HDR, timeout=90)
            r.raise_for_status()
            j = r.json()
            assert j.get("success"), str(j)[:200]
            return j["data"]
        except Exception as e:                      # back off, then retry
            print("retry", params["startDate"], params["pageIndex"], type(e).__name__, flush=True)
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"gave up on {params}")

def month(session, y, m):
    rows, page, total, seen = [], 1, None, 0
    while True:
        d = get(session, dict(startDate=f"{y}-{m:02d}-01", endDate=f"{y}-{m:02d}-{calendar.monthrange(y, m)[1]}",
                              pageIndex=page, pageSize=1000))
        total = d["paging"]["totalCount"]
        seen += len(d["list"])
        rows += [{k: x.get(k) for k in KEEP} for x in d["list"] if "giao dịch" in (x["title"] or "").lower()]
        time.sleep(PAUSE)
        if page >= d["paging"]["totalPages"] or not d["list"]:
            return dict(total=total, seen=seen, rows=rows)
        page += 1

def months(a, b):
    y, m = map(int, a.split("-"))
    while f"{y}-{m:02d}" <= b:
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    first = args[0] if args else "2008-01"
    last = args[1] if len(args) > 1 else dt.date.today().strftime("%Y-%m")
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    for y, m in months(first, last):
        f = OUT / f"{y}-{m:02d}.json"
        if f.exists() and "--refresh" not in sys.argv:
            continue
        res = month(s, y, m)
        f.write_text(json.dumps(res, ensure_ascii=False))
        print(y, m, "total", res["total"], "seen", res["seen"], "kept", len(res["rows"]), flush=True)
