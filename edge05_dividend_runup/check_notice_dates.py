"""Compare VCI publicDate with HOSE's own record-date notices in four sample months (fixed before any return).
Downloads every HOSE headline for those months (cache data/hose_full/, gitignored)."""
import glob, json, re, sys, datetime as dt
from pathlib import Path
import pandas as pd
import requests
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "insider_purchases"))
import fetch_hose_news as H
from common import hose_time

MONTHS = ["2012-05", "2018-04", "2022-05", "2025-05"]
out = HERE / "data" / "hose_full"; out.mkdir(parents=True, exist_ok=True)
s = requests.Session()
for ym in MONTHS:
    f = out / f"{ym}.json"
    if f.exists():
        continue
    y, m = map(int, ym.split("-"))
    rows, page = [], 1
    while True:
        d = H.get(s, dict(startDate=f"{ym}-01", endDate=f"{ym}-30", pageIndex=page, pageSize=1000))
        rows += [{k: x.get(k) for k in H.KEEP} for x in d["list"]]
        H.time.sleep(2)
        if page >= d["paging"]["totalPages"] or not d["list"]:
            break
        page += 1
    f.write_text(json.dumps(rows, ensure_ascii=False))
    print(ym, len(rows), flush=True)

news = []
for f in glob.glob(str(out / "*.json")):
    for r in json.load(open(f)):
        t = (r["title"] or "") + " " + (r["summary"] or "")
        m = re.match(r"^\s*([A-Z][A-Z0-9]{2})\s*:", r["title"] or "")
        low = t.lower()
        if m and ("đăng ký cuối cùng" in low or "không hưởng quyền" in low) and ("cổ tức" in low or "tạm ứng" in low):
            ts = r["postedDate"] or r["publishFrom"]
            news.append((m.group(1), hose_time(ts if ts < 1e11 else ts / 1000)))
n = pd.DataFrame(news, columns=["ticker", "posted"])
e = pd.DataFrame(json.load(open(HERE / "data" / "events.json")))
e = e[e.eventCode == "DIV"].assign(pub=lambda x: pd.to_datetime(x.publicDate.str[:10]), ex=lambda x: pd.to_datetime(x.exrightDate.str[:10]))
e = e[e.pub.dt.strftime("%Y-%m").isin(MONTHS)]
res = []
for r in e.itertuples():
    c = n[(n.ticker == r.ticker) & (n.posted.dt.normalize() >= r.pub - pd.Timedelta(days=20)) & (n.posted.dt.normalize() < r.ex)]
    if len(c):
        first = c.posted.min()
        res.append(dict(ticker=r.ticker, pub=r.pub.date(), ex=r.ex.date(), hose=first, diff=(first.normalize() - r.pub).days))
res = pd.DataFrame(res)
print("events in sample months", len(e), "matched to a HOSE notice", len(res))
print("HOSE date minus VCI publicDate (days):", res["diff"].value_counts().sort_index().to_dict())
print("share where HOSE notice is after publicDate:", (res["diff"] > 0).mean().round(3))
res.to_csv(HERE / "results" / "notice_date_check.csv", index=False)
