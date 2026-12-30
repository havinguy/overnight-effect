"""Quarterly income statements, used only to find each firm's financial year-end (RULES.md)."""
import json, time, subprocess
from common import DATA, ROOT, fetch_json, save
from fetch_statements import B, compact

OUT = ROOT / "data" / "quarters_20261230"

if __name__ == "__main__":
    while subprocess.run(["pgrep", "-f", "fetch_statements.py"], capture_output=True).returncode == 0:
        time.sleep(20)
    codes = [c for c in json.load(open(DATA / "codes.json")) if (h := json.load(open(DATA / "hose" / f"{c}.json")))["total"] and h["first"] <= "2026-05-31"]
    for i, c in enumerate(codes):
        f = OUT / f"{c}.json"
        if f.exists():
            continue
        try:
            j = fetch_json(B + f"/v1/BCTC/GetReportDetail?symbol={c}&pageIndex=1&pageSize=90&reportType=KQKD&TypeTime=QUY", tries=2)
        except RuntimeError:
            j = None
        v = (j or {}).get("value") or {}
        out = {f"{t['year']}-{t['quater']}": {y["code"]: y["value"] for y in t["data"] if y.get("code")} for t in v.get("data") or []}
        save(f, out)
        if i % 100 == 0:
            print(i, len(codes), c, flush=True)
    print("DONE", len(codes))
