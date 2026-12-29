"""CafeF daily history for HOSE-delisted codes that have no VCI rows (stress test Q7, VALIDATION_PLAN.md).

CafeF serves 30 rows a page and about a year per query. Nothing after DATA_CAP is requested.
Writes to the gitignored snapshot; resumable. Usage: python3 src/limitup_cafef.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).parent))
from limitup_backtest import SNAP  # noqa: E402

URL = "https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx"
OUT = SNAP / "cafef"


def missing_codes() -> dict:
    """code -> last delisting year, for HOSE-delisted codes with no VCI price rows."""
    out = {}
    for x in json.loads((SNAP / "hose_delisted.json").read_text()):
        c, t = x.get("code"), x.get("cancelDate")
        if not c or len(c) != 3 or not t:
            continue
        f = SNAP / "prices" / f"{c}.csv.gz"
        if f.exists() and len(pd.read_csv(f)):
            continue
        out[c] = max(out.get(c, 0), dt.datetime.fromtimestamp(t, dt.timezone.utc).year)
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    s = requests.Session()
    codes = missing_codes()
    print(len(codes), "codes", flush=True)
    for code, last in sorted(codes.items()):
        f = OUT / f"{code}.csv.gz"
        if f.exists() or last < 2011:
            continue
        rows = []
        for year in range(2011, min(last + 1, 2026) + 1):
            page = 1
            while True:
                p = dict(Symbol=code, StartDate=f"01/01/{year}", EndDate=f"{'11/17' if year == 2026 else '12/31'}/{year}",
                         PageIndex=page, PageSize=30)
                d = s.get(URL, params=p, headers={"User-Agent": "Mozilla/5.0"}, timeout=60).json()["Data"]
                time.sleep(0.25)
                rows += d["Data"]
                if not d["Data"] or page * 30 >= d["TotalCount"]:
                    break
                page += 1
        x = pd.DataFrame(rows)
        if len(x):
            x = pd.DataFrame({"date": pd.to_datetime(x.Ngay, format="%d/%m/%Y").dt.strftime("%Y-%m-%d"),
                              "ref": x.GiaThamChieu * 1000, "open": x.GiaMoCua * 1000, "high": x.GiaCaoNhat * 1000,
                              "low": x.GiaThapNhat * 1000, "close": x.GiaDongCua * 1000,
                              "volume": x.KhoiLuongKhopLenh, "value": x.GiaTriKhopLenh * 1e9})
            x = x.round({c: 0 for c in ("ref", "open", "high", "low", "close")}).drop_duplicates("date").sort_values("date")
        else:
            x = pd.DataFrame(columns=["date", "ref", "open", "high", "low", "close", "volume", "value"])
        x.to_csv(f, index=False, compression={"method": "gzip", "mtime": 0})
        print(code, len(x), flush=True)
    print("done")


if __name__ == "__main__":
    main()
