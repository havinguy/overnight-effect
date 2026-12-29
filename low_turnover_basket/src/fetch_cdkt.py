"""Quarterly balance-sheet capital (CafeF), back to 2006, delisted names included: paid-in capital (411), treasury (415)."""
import json, time
from common import DATA, fetch_json, save

U = "https://apiweb.cafef.vn/api/v2/BCTC/GetReportCDKT?symbol={}&pageIndex=1&pageSize=90&reportType=NV&TypeTime=QUY"

if __name__ == "__main__":
    pending = [c for c in json.load(open(DATA / "codes.json")) if not (DATA / "cdkt" / f"{c}.json").exists()]
    n = 0
    while pending:
        ready = [c for c in pending if (DATA / "hose" / f"{c}.json").exists()]
        if not ready:
            time.sleep(30)
            continue
        for c in ready:
            if json.load(open(DATA / "hose" / f"{c}.json"))["total"]:
                try:
                    j = fetch_json(U.format(c), tries=2) or {}
                except RuntimeError as e:          # CafeF answers 500 for codes it has no sheet for
                    print("NO SHEET", c, e, flush=True)
                    j = {}
                v = j.get("value") or (j.get("data") or {}).get("value") or {}
                out = []
                for block in v.get("data") or []:
                    for t in block.get("data") or []:
                        d = {y["code"]: y["value"] for y in t["data"]}
                        out.append({"year": t["year"], "q": t["quater"], "cap": d.get("411"), "treasury": d.get("415")})
                save(DATA / "cdkt" / f"{c}.json", out)
                n += 1
                if n % 50 == 0:
                    print(n, c, flush=True)
            pending.remove(c)
    print("DONE", n)
