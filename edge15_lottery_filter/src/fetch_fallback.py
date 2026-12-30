"""Fallback for HOSE codes with no Vietcap price series (RULES.md clarification): CafeF daily history, which carries
both the raw close and an adjusted close. Only codes that ever cleared the liquidity floor in a HOSE sample."""
import json
import numpy as np
from common import DATA, ROOT, fetch_json, save

U = ("https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx?Symbol={}&StartDate=01/01/{}"
     "&EndDate=12/31/{}&PageIndex={}&PageSize=30")


def needed():
    out = []
    for m in json.load(open(ROOT / "results" / "data_check.json"))["codes_missing_prices"]:
        h = json.load(open(DATA / "hose" / f"{m['code']}.json"))
        if any(v["rows"] and np.median([r["mainValue"] or 0 for r in v["rows"]]) >= 1e9 for v in h["halves"].values()):
            out.append((m["code"], int(m["hose_first"][:4]), int(m["hose_last"][:4])))
    return out


if __name__ == "__main__":
    for code, first, last in needed():
        out = DATA / "cafef" / f"{code}.json"
        if out.exists():
            continue
        rows = []
        for y in range(max(first, 2011), min(last + 1, 2026) + 1):
            page = 1
            while True:
                d = (fetch_json(U.format(code, y, y, page)) or {}).get("Data") or {}
                got = d.get("Data") or []
                rows += got
                if not got or page * 30 >= d.get("TotalCount", 0):
                    break
                page += 1
        save(out, rows)
        print(code, len(rows), flush=True)
    print("DONE")
