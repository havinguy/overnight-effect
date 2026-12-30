"""HOSE's record of each new listing's first sessions: unadjusted open/close and matched value."""
import datetime as dt
import json
from common import DATA, ROOT, fetch_json, save
from fetch_hose import B, KEEP, day

OUT = ROOT / "data" / "first_days"

if __name__ == "__main__":
    codes = []
    for c in json.load(open(DATA / "codes.json")):
        h = json.load(open(DATA / "hose" / f"{c}.json"))
        if h["total"] and "2012-01-01" <= h["first"] <= "2026-11-17":
            codes.append((c, h["first"]))
    print(len(codes), flush=True)
    for i, (c, first) in enumerate(codes):
        f = OUT / f"{c}.json"
        if f.exists():
            continue
        end = (dt.date.fromisoformat(first) + dt.timedelta(days=26)).isoformat()
        d = (fetch_json(f"{B}/{c}?pageIndex=1&pageSize=20&fromDate={first}&toDate={end}") or {}).get("data") or {}
        save(f, {"first": first, "rows": sorted(({**{k: x.get(k) for k in KEEP}, "date": day(x)} for x in d.get("list") or []),
                                                 key=lambda r: r["date"])})
        if i % 50 == 0:
            print(i, c, flush=True)
    print("DONE", flush=True)
