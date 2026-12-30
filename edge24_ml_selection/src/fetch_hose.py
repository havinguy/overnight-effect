"""HOSE official daily trading results per stock (unadjusted close, matched volume and value).
HOSE only returns days a stock traded on HOSE, so these are also the point-in-time membership record.
Per code: whole-history count, first HOSE day, then the last <=20 days of every half-year from 2012."""
import datetime as dt, json, sys
from common import DATA, fetch_json, save

B = "https://api.hsx.vn/mk/api/v1/market/securities/tradingresult"
VN = dt.timezone(dt.timedelta(hours=7))
KEEP = ("reportDate", "openPrice", "highPrice", "lowPrice", "closePrice", "mainVolume", "mainValue", "bigLotVolume", "bigLotValue")


def day(x):
    return dt.datetime.fromtimestamp(x["reportDate"], VN).date().isoformat()


def page(code, p, a, b):
    d = (fetch_json(f"{B}/{code}?pageIndex={p}&pageSize=20&fromDate={a}&toDate={b}") or {}).get("data")
    if not d:
        return 0, 0, []
    rows = [{**{k: x.get(k) for k in KEEP}, "date": day(x)} for x in d["list"]]
    return d["paging"]["totalCount"], d["paging"]["totalPages"], rows


if __name__ == "__main__":
    k, m = (int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 1)
    codes = json.load(open(DATA / "codes.json"))[k::m]   # at most 3 workers: keep the load on HOSE small
    for i, c in enumerate(codes):
        out = DATA / "hose" / f"{c}.json"
        if out.exists():
            continue
        n, pages, rows = page(c, 1, "2008-01-01", "2026-12-31")
        rec = {"code": c, "total": n, "first": None, "last": None, "halves": {}}
        if n:
            rec["last"] = max(r["date"] for r in rows)
            old = page(c, pages, "2008-01-01", "2026-12-31")[2] if pages > 1 else rows
            rec["first"] = min(r["date"] for r in old)
            for y in range(2012, 2027):
                for h, (a, b) in enumerate([("01-01", "06-30"), ("07-01", "12-31")], 1):
                    a, b = f"{y}-{a}", f"{y}-{b}"
                    if b < rec["first"] or a > rec["last"]:
                        continue
                    hn, _, hr = page(c, 1, a, b)
                    rec["halves"][f"{y}H{h}"] = {"count": hn, "rows": hr}
        save(out, rec)
        if i % 25 == 0:
            print(i, len(codes), c, n, rec["first"], flush=True)
    print("DONE")
