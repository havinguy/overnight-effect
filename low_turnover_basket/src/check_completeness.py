"""Survivorship check: does any delisted or UPCOM symbol NOT in HOSE's own lists still have HOSE trading history?"""
import json
from common import DATA, ROOT, fetch_json, save

if __name__ == "__main__":
    codes = set(json.load(open(DATA / "codes.json")))
    j = fetch_json("https://trading.vietcap.com.vn/api/price/symbols/getAll")
    other = sorted(x["symbol"] for x in j if x["type"] == "STOCK" and x["board"] in ("DELISTED", "UPCOM", "HNX")
                   and x["symbol"] not in codes and len(x["symbol"]) == 3)
    found = {}
    for i, c in enumerate(other):
        d = (fetch_json(f"https://api.hsx.vn/mk/api/v1/market/securities/tradingresult/{c}?pageIndex=1&pageSize=1"
                        "&fromDate=2012-01-01&toDate=2026-11-17") or {}).get("data")
        if d and d["paging"]["totalCount"]:
            found[c] = d["paging"]["totalCount"]
        if i % 200 == 0:
            print(i, len(other), len(found), flush=True)
    save(ROOT / "results" / "completeness_check.json", {"symbols_checked": len(other), "with_hose_history_since_2012": found})
    print("DONE", len(other), found)
