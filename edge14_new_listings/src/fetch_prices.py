"""VCI adjusted daily OHLCV (split- and cash-dividend-adjusted prices, unadjusted matched volume), one code per request.
Only codes that HOSE's record shows traded on HOSE, plus VNINDEX."""
import json, sys, time
from common import DATA, fetch_json, save

U = "https://trading.vietcap.com.vn/api/chart/OHLCChart/gap-chart"
TO = 1798675200  # 2026-12-31


def get(code):
    j = fetch_json(U, body={"timeFrame": "ONE_DAY", "symbols": [code], "to": TO, "countBack": 6500})
    d = j[0] if j else {}
    return {k: d.get(k, []) for k in ("t", "o", "h", "l", "c", "v")}


if __name__ == "__main__":
    codes = ["VNINDEX"] + json.load(open(DATA / "codes.json"))
    pending = [c for c in codes if not (DATA / "vci" / f"{c}.json").exists()]
    done = 0
    while pending:
        ready = [c for c in pending if c == "VNINDEX" or (DATA / "hose" / f"{c}.json").exists()]
        if not ready:
            time.sleep(30)
            continue
        for c in ready:
            if c == "VNINDEX" or json.load(open(DATA / "hose" / f"{c}.json"))["total"]:
                save(DATA / "vci" / f"{c}.json", get(c))
                done += 1
                if done % 25 == 0:
                    print(done, c, flush=True)
            pending.remove(c)
    print("DONE", done)
