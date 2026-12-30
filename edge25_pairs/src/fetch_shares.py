"""Quarterly and annual balance sheets from VCI (2018+): paid-in capital (bsa80), treasury shares (bsa83), publicDate."""
import json, time
from common import DATA, fetch_json, save

U = "https://iq.vietcap.com.vn/api/iq-insight-service/v1/company/{}/financial-statement?section=BALANCE_SHEET"
KEEP = ("yearReport", "lengthReport", "publicDate", "updateDate", "bsa80", "bsa175", "bsa83")

if __name__ == "__main__":
    pending = [c for c in json.load(open(DATA / "codes.json")) if not (DATA / "bs" / f"{c}.json").exists()]
    while pending:
        ready = [c for c in pending if (DATA / "hose" / f"{c}.json").exists()]
        if not ready:
            time.sleep(30)
            continue
        for c in ready:
            if json.load(open(DATA / "hose" / f"{c}.json"))["total"]:
                d = (fetch_json(U.format(c)) or {}).get("data") or {}
                save(DATA / "bs" / f"{c}.json", {k: [{f: x.get(f) for f in KEEP} for x in d.get(k, [])] for k in ("quarters", "years")})
            pending.remove(c)
    print("DONE")
