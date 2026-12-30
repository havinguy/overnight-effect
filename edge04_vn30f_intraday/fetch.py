"""Download VN30 futures bars for edge04 (RULES.md) into data/raw_intraday/edge04/ (gitignored), capped at DATA_CAP.
Public chart endpoints, no login. A file already there is kept. Usage: python3 edge04_vn30f_intraday/fetch.py
"""
from __future__ import annotations

import datetime as dt
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from data_cap import DATA_CAP                                    # noqa: E402
from fetch_vci_direct import HEADERS, URL as VCI_URL             # noqa: E402

OUT = ROOT / "data" / "raw_intraday" / "edge04"
END = dt.date.fromisoformat(DATA_CAP)
ICT = dt.timezone(dt.timedelta(hours=7))
DNSE = "https://services.entrade.com.vn/chart-api/v2/ohlcs/derivative"
VND = "https://dchart-api.vndirect.com.vn/dchart/history"


def unix(d: dt.date, end: bool = False) -> int:
    return int(dt.datetime.combine(d, dt.time(23, 59, 59) if end else dt.time(), ICT).timestamp())


def frame(j: dict) -> pd.DataFrame:
    t = [int(x) for x in j.get("t") or []]
    ts = pd.to_datetime(t, unit="s", utc=True).tz_convert("Asia/Ho_Chi_Minh").tz_localize(None)
    return pd.DataFrame({"ts": ts, **{n: j.get(n[0]) or [] for n in ("open", "high", "low", "close", "volume")}})


def udf(url: str, symbol: str, res: str, name: str, days: int) -> None:
    if (OUT / f"{name}.csv").exists():
        return
    parts, a = [], dt.date(2018, 8, 10)
    while a <= END:
        b = min(a + dt.timedelta(days=days - 1), END)
        r = requests.get(url, timeout=90, headers={"User-Agent": HEADERS["User-Agent"]},
                         params={"symbol": symbol, "resolution": res, "from": unix(a), "to": unix(b, True)})
        r.raise_for_status()
        parts.append(frame(r.json()))
        a = b + dt.timedelta(days=1)
        time.sleep(2)
    pd.concat([p for p in parts if len(p)]).drop_duplicates("ts").sort_values("ts").to_csv(OUT / f"{name}.csv", index=False)


def vci_daily(name: str) -> None:
    if (OUT / f"{name}.csv").exists():
        return
    r = requests.post(VCI_URL, timeout=90, headers=HEADERS,
                      json={"timeFrame": "ONE_DAY", "symbols": ["VN30F1M"], "to": unix(END, True), "countBack": 5000})
    r.raise_for_status()
    j = r.json()
    frame((j.get("data", j) if isinstance(j, dict) else j)[0]).to_csv(OUT / f"{name}.csv", index=False)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for c in ("F1M", "F2M"):
        udf(DNSE, f"VN30{c}", "1", f"dnse_{c}_1m", 14)
        udf(DNSE, f"VN30{c}", "5", f"dnse_{c}_5m", 30)
    udf(DNSE, "VN30F1M", "1D", "dnse_F1M_1d", 365)
    udf(VND, "VN30F1M", "D", "vnd_F1M_1d", 365)
    vci_daily("vci_F1M_1d")
