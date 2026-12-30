"""Data for RULES.md, into edge09_earnings_drift/data/ (gitignored, resumable).
  python3 fetch.py quotes   HOSE whole-market daily quote report 2018-01-01..2026-11-17 (3 workers)
  python3 fetch.py fin      VCI quarterly income statement and balance sheet for ever-liquid codes (3 s apart)
"""
import datetime as dt, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd, requests

DATA = Path(__file__).resolve().parent.parent / "data"
CAP = dt.date(2026, 11, 17)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"


def call(method, url, ref, pause):
    for k in range(4):
        time.sleep(pause if k == 0 else 15 * k)
        try:
            r = requests.request(method, url, json={} if method == "POST" else None, timeout=60,
                                 headers={"User-Agent": UA, "Referer": ref, "Origin": ref.rstrip("/")})
            if r.status_code in (401, 403, 429):
                sys.exit(f"refused {r.status_code} {url}: stopping")
            if r.status_code == 200:
                return r.json()
        except (requests.RequestException, ValueError):
            pass
    raise RuntimeError(url)


def quote(day):
    f = DATA / "quotes" / f"{day}.json"
    if f.exists():
        return
    j = call("POST", f"https://api.hsx.vn/mk/api/v1/market/quote-report?date={day}&tradingBy=VNINDEX",
             "https://www.hsx.vn/", 0.3)
    keep = ("securitySymbol", "priorClosePrice", "openPrice", "closePrice", "mainValue", "ceiling", "floor")
    f.write_text(json.dumps([{k: x.get(k) for k in keep} for x in j.get("data") or []]))


def quotes():
    (DATA / "quotes").mkdir(parents=True, exist_ok=True)
    days = [d.date() for d in pd.bdate_range("2018-01-01", CAP)]
    with ThreadPoolExecutor(3) as ex:
        for i, _ in enumerate(ex.map(quote, days)):
            if i % 200 == 0:
                print(i, len(days), flush=True)
    print("DONE", len(days))


def fin(codes):
    (DATA / "fin").mkdir(parents=True, exist_ok=True)
    for i, c in enumerate(codes):
        f = DATA / "fin" / f"{c}.json"
        if f.exists():
            continue
        out = {}
        for sec, keys in (("INCOME_STATEMENT", ("isa20", "isa22")), ("BALANCE_SHEET", ("bsa80",))):
            j = call("GET", f"https://iq.vietcap.com.vn/api/iq-insight-service/v1/company/{c}/financial-statement?section={sec}",
                     "https://trading.vietcap.com.vn/", 3.0)
            out[sec] = [{k: x.get(k) for k in ("yearReport", "lengthReport", "publicDate", *keys)}
                        for x in (j.get("data") or {}).get("quarters", [])]
        f.write_text(json.dumps(out))
        if i % 20 == 0:
            print(i, len(codes), c, flush=True)
    print("DONE")


if __name__ == "__main__":
    if sys.argv[1] == "quotes":
        quotes()
    else:
        fin(json.loads((DATA / "codes.json").read_text()))
