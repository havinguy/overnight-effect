"""Pull data for the closing-auction study into data/raw_closeauction_20261229/ (gitignored).

Paced (PAUSE seconds between requests), resumable (existing files are skipped), capped at DATA_CAP.
VCI publishes no robots.txt on trading.vietcap.com.vn (HTTP 400 on 2026-12-29).
Run: python3 closing_auction/fetch.py
"""
import datetime as dt, json, sys, time
from pathlib import Path
import numpy as np, pandas as pd, requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from data_cap import DATA_CAP
from fetch_vci_direct import HEADERS, URL

OUT = ROOT / "data" / "raw_closeauction_20261229"
PAUSE = 1.2
CAP_TS = int((dt.datetime.fromisoformat(DATA_CAP + "T23:59:00+07:00")).timestamp())
IQ = "https://iq.vietcap.com.vn/api/iq-insight-service/v1"
S = requests.Session()


def req(method, url, **kw):
    for attempt in range(4):
        time.sleep(PAUSE * (1 + 4 * attempt))
        try:
            r = S.request(method, url, headers=HEADERS, timeout=90, **kw)
        except requests.RequestException as e:
            print("retry", url, type(e).__name__, flush=True)
            continue
        if r.status_code == 200:
            return r.json()
        if r.status_code in (403, 429):
            sys.exit(f"BLOCKED: HTTP {r.status_code} from {url}. Stopping.")
        print("retry", url, r.status_code, flush=True)
    raise RuntimeError(f"gave up: {url} {kw.get('json')}")


def bars(symbol, frame, count):
    j = req("POST", URL, json={"timeFrame": frame, "symbols": [symbol], "to": CAP_TS, "countBack": count})
    j = j.get("data") if isinstance(j, dict) else j
    if not j or not j[0].get("t"):
        return None
    d = j[0]
    t = pd.to_datetime(np.array(d["t"], dtype="int64") + 7 * 3600, unit="s")
    df = pd.DataFrame({"time": t, **{k: d[k] for k in ("o", "h", "l", "c", "v")}, "accval": d["accumulatedValue"]})
    return df[df.time < pd.Timestamp(DATA_CAP) + pd.Timedelta(days=1)]


def main():
    for sub in ("daily", "minute", "events", "stats"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    f = OUT / "symbols.json"
    if not f.exists():
        f.write_text(json.dumps(req("GET", "https://trading.vietcap.com.vn/api/price/symbols/getAll")))
    syms = sorted({x["symbol"] for x in json.loads(f.read_text())
                   if x["type"] == "STOCK" and x["board"] in ("HSX", "HNX", "UPCOM", "DELISTED") and len(x["symbol"]) == 3})
    print("pool", len(syms), flush=True)

    for i, s in enumerate(syms):
        p = OUT / "daily" / f"{s}.csv.gz"
        if p.exists():
            continue
        df = bars(s, "ONE_DAY", 900)
        (df if df is not None else pd.DataFrame(columns=["time", "o", "h", "l", "c", "v", "accval"])).to_csv(p, index=False)
        if i % 200 == 0:
            print("daily", i, flush=True)

    val = {}
    for s in syms:
        d = pd.read_csv(OUT / "daily" / f"{s}.csv.gz", parse_dates=["time"])
        if len(d):
            val[s] = (d.set_index("time").c * d.set_index("time").v)
    V = pd.DataFrame(val).sort_index().loc["2023-09-11":]
    med = V.fillna(0).rolling(60, min_periods=60).median()
    ends = med.groupby(med.index.to_period("M")).tail(1)
    cand = sorted({s for _, row in ends.iterrows() for s in row[row > 0].nlargest(200).index})
    (OUT / "candidates.json").write_text(json.dumps(cand))
    print("candidates", len(cand), flush=True)

    for i, s in enumerate(cand):
        p = OUT / "minute" / f"{s}.csv.gz"
        if not p.exists():
            df = bars(s, "ONE_MINUTE", 300000)
            if df is not None:
                df.to_csv(p, index=False)
        p = OUT / "events" / f"{s}.json"
        if not p.exists():
            j = req("GET", f"{IQ}/events?ticker={s}&fromDate=20230901&toDate={DATA_CAP.replace('-', '')}"
                           "&eventCode=DIV,ISS&page=0&size=200")
            p.write_text(json.dumps(j["data"]["content"]))
        p = OUT / "stats" / f"{s}.json"
        if not p.exists():
            j = req("GET", f"{IQ}/company/{s}/statistics-financial")
            p.write_text(json.dumps([{k: x.get(k) for k in ("year", "quarter", "marketCap")} for x in (j.get("data") or [])]))
        if i % 20 == 0:
            print("minute", i, s, flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
