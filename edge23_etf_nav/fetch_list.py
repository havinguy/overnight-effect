"""List every HOSE disclosure for E1VFVN30 (the feed has no working ticker filter, so page through all months).
Cache: data/list/YYYY-MM.json (gitignored). Usage: python3 fetch_list.py"""
import calendar, json, sys, time
from pathlib import Path
import requests
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "insider_purchases"))
import fetch_hose_news as H

OUT = HERE / "data" / "list"

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    for y, m in H.months("2014-10", "2026-11"):
        f = OUT / f"{y}-{m:02d}.json"
        if f.exists():
            continue
        rows, page = [], 1
        while True:
            d = H.get(s, dict(startDate=f"{y}-{m:02d}-01", endDate=f"{y}-{m:02d}-{calendar.monthrange(y, m)[1]}",
                              pageIndex=page, pageSize=1000))
            rows += [{k: x.get(k) for k in H.KEEP} for x in d["list"] if "E1VFVN30" in (x["title"] or "")]
            time.sleep(1.2)
            if page >= d["paging"]["totalPages"] or not d["list"]:
                break
            page += 1
        f.write_text(json.dumps(rows, ensure_ascii=False))
        print(y, m, len(rows), flush=True)
