"""Full raw-price pull for the limit-up exit-rule backtest (see LIMITUP_RULES.md).

Source: VCI price-history (raw open/close/reference/ceiling/floor, delisted names included).
Writes to a NEW dated snapshot under data/snapshots/ (gitignored). Never touches data/raw/.
Nothing after DATA_CAP is requested. Resumable: symbols already on disk are skipped.
Usage: python3 src/limitup_fetch.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).parent))
from data_cap import DATA_CAP, ROOT  # noqa: E402

SNAP = ROOT / "data" / "snapshots" / "limitup_20261229"
PRICES = SNAP / "prices"
START, END = "20101001", DATA_CAP.replace("-", "")
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
           "Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn"}
HOSE_CANCEL_URL = "https://api.hsx.vn/l/api/v1/1/securities/cancel"
SYMBOLS_URL = "https://trading.vietcap.com.vn/api/price/symbols/getAll"
HIST_URL = "https://iq.vietcap.com.vn/api/iq-insight-service/v1/company/{}/price-history"
FIELDS = {"tradingDate": "date", "referencePrice": "ref", "ceilingPrice": "ceiling", "floorPrice": "floor",
          "openPrice": "open", "highestPrice": "high", "lowestPrice": "low", "closePrice": "close",
          "totalMatchVolume": "volume", "totalMatchValue": "value", "marketCap": "mcap", "stockType": "stock_type"}
PAUSE = 0.35          # seconds after each request, per worker
WORKERS = 3


def get(session: requests.Session, url: str, **params):
    for attempt in range(5):
        try:
            hdr = HEADERS if "vietcap" in url else {"User-Agent": "Mozilla/5.0"}   # HOSE rejects a foreign Referer
            r = session.get(url, params=params or None, headers=hdr, timeout=60)
            time.sleep(PAUSE)
            if r.status_code == 200:
                return r.json()
            err = f"HTTP {r.status_code}"
        except (requests.RequestException, ValueError) as e:
            err = type(e).__name__
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"{url}: {err}")


def pull(sym: str) -> str | None:
    out = PRICES / f"{sym}.csv.gz"
    if out.exists():
        return None
    s, rows, page = requests.Session(), [], 0
    try:
        while True:
            d = get(s, HIST_URL.format(sym), timeFrame="ONE_DAY", fromDate=START, toDate=END, page=page, size=1000)["data"]
            rows += d["content"]
            if d["last"] or not d["content"]:
                break
            page += 1
        assert len(rows) == d["totalElements"], f"got {len(rows)} of {d['totalElements']}"
    except Exception as e:  # logged and retried on the next run
        return f"{sym}: {e}"
    df = pd.DataFrame([{v: r.get(k) for k, v in FIELDS.items()} for r in rows], columns=list(FIELDS.values()))
    df["date"] = df["date"].str[:10]
    assert df.empty or df["date"].max() <= DATA_CAP
    df.sort_values("date").to_csv(out, index=False, compression={"method": "gzip", "mtime": 0})
    return None


def hose_delisted(session: requests.Session) -> list:
    """HOSE's own delisting list by year: the survivorship cross-check for the VCI symbol list."""
    out = []
    for year in range(2011, int(DATA_CAP[:4]) + 1):
        page = 1
        while True:
            d = get(session, HOSE_CANCEL_URL, pageIndex=page, pageSize=100, year=year)["data"]
            out += d["list"] or []
            if page >= d["paging"]["totalPages"]:
                break
            page += 1
    return out


def main() -> None:
    PRICES.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    sym_path = SNAP / "symbols.json"
    if not sym_path.exists():
        sym_path.write_text(json.dumps(get(s, SYMBOLS_URL), ensure_ascii=False))
    hose_path = SNAP / "hose_delisted.json"
    if not hose_path.exists():
        hose_path.write_text(json.dumps(hose_delisted(s), ensure_ascii=False))
    vci = {x["symbol"] for x in json.loads(sym_path.read_text()) if x.get("type") == "STOCK"}
    hose = {x["code"] for x in json.loads(hose_path.read_text()) if x.get("code")}
    syms = sorted(c for c in vci | hose if len(c) == 3)
    print(f"{len(syms)} stock symbols", flush=True)
    errors = []
    with ThreadPoolExecutor(WORKERS) as ex:
        for i, err in enumerate(ex.map(pull, syms), 1):
            if err:
                errors.append(err)
            if i % 100 == 0:
                print(f"{i}/{len(syms)} errors={len(errors)}", flush=True)
    idx_path = SNAP / "VNINDEX.csv"
    if not idx_path.exists():
        from fetch_vci_direct import fetch
        ix = fetch("VNINDEX", 4600)
        ix = ix[ix["date"] <= DATA_CAP]
        ix.to_csv(idx_path, index=False)
    files = sorted(SNAP.rglob("*.csv*"))
    (SNAP / "MANIFEST.sha256").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(SNAP)}\n" for p in files))
    print(f"done: {len(files)} files, {len(errors)} errors", *errors[:20], sep="\n")


if __name__ == "__main__":
    main()
