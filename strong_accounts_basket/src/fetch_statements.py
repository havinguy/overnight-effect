"""Annual balance sheet, cash flow and income statement (CafeF) for every code with HOSE history."""
import json
from common import DATA, ROOT, fetch_json, save

OUT = ROOT / "data" / "statements_20261230"
B = "https://apiweb.cafef.vn/api"
U = {"cdkt": B + "/v2/BCTC/GetReportCDKT?symbol={}&pageIndex=1&pageSize=30&reportType=ALL&TypeTime=NAM",
     "lctt": B + "/v2/BCTC/GetReportLCTT?symbol={}&pageIndex=1&pageSize=30&reportType=ALL&TypeTime=NAM",
     "kqkd": B + "/v1/BCTC/GetReportDetail?symbol={}&pageIndex=1&pageSize=30&reportType=KQKD&TypeTime=NAM"}


def compact(j):
    """{year: {field code: value}} from either response shape."""
    v = (j or {}).get("value") or {}
    out = {}
    data = v.get("data") or []
    blocks = [b["data"] for b in data] if data and "code" in data[0] else [data]
    for block in blocks:
        for t in block:
            row = out.setdefault(str(t["year"]), {})
            row.update({y["code"]: y["value"] for y in t["data"] if y.get("code")})
    return out


if __name__ == "__main__":
    codes = [c for c in json.load(open(DATA / "codes.json")) if (h := json.load(open(DATA / "hose" / f"{c}.json")))["total"] and h["first"] <= "2026-05-31"]
    for i, c in enumerate(codes):
        f = OUT / f"{c}.json"
        if f.exists():
            continue
        rec = {}
        for k, u in U.items():
            try:
                rec[k] = compact(fetch_json(u.format(c), tries=2))
            except RuntimeError as e:
                print("NONE", c, k, e, flush=True)
                rec[k] = {}
        save(f, rec)
        if i % 50 == 0:
            print(i, len(codes), c, flush=True)
    print("DONE", len(codes))
