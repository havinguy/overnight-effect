"""Download VN30 futures bars for the late-day momentum test (results/lastday_momentum/RULES.md).

Writes to data/raw_intraday/lastday_momentum/ (gitignored). Read-only public chart endpoints, no login.
Capped at the frozen data boundary (data_cap.DATA_CAP). Pacing: DNSE/VNDirect 2 s, VCI 10 s (its robots.txt Crawl-delay).

  dnse_F1M_1m / dnse_F2M_1m   primary intraday source (services.entrade.com.vn)
  dnse_F1M_5m / dnse_F2M_5m   used only on days with no 1m bars
  vci_F1M_1m                  second intraday source (from 2023-09-11)
  {dnse,vci,vnd}_F1M_1d, {dnse,vci}_F2M_1d   daily bars for the close cross-check

Usage: python3 src/fetch_intraday_lastday.py
"""
from __future__ import annotations

import datetime as dt
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).parent))
from data_cap import DATA_CAP, ROOT                              # noqa: E402
from fetch_vci_direct import HEADERS, URL as VCI_URL             # noqa: E402

OUT = ROOT / "data" / "raw_intraday" / "lastday_momentum"
START = dt.date(2017, 8, 10)
END = dt.date.fromisoformat(DATA_CAP)
ICT = dt.timezone(dt.timedelta(hours=7))
DNSE = "https://services.entrade.com.vn/chart-api/v2/ohlcs/derivative"
VND = "https://dchart-api.vndirect.com.vn/dchart/history"
UA = {"User-Agent": HEADERS["User-Agent"]}
COLS = ["ts", "open", "high", "low", "close", "volume"]


def unix(d: dt.date, end: bool = False) -> int:
    return int(dt.datetime.combine(d, dt.time(23, 59, 59) if end else dt.time(), ICT).timestamp())


def request(method: str, url: str, pause: float, **kw):
    for attempt in range(5):
        try:
            r = requests.request(method, url, timeout=90, **kw)
            if r.status_code == 200:
                time.sleep(pause)
                return r.json()
            err = f"HTTP {r.status_code}"
        except (requests.RequestException, ValueError) as e:
            err = type(e).__name__
        print(f"  retry {attempt + 1} ({err}) {url}", flush=True)
        time.sleep(pause + 5 * 2 ** attempt)
    raise RuntimeError(f"giving up on {url}: {err}")


def frame(j: dict) -> pd.DataFrame:
    t = j.get("t") or []
    d = pd.DataFrame({"ts": pd.to_datetime(t, unit="s", utc=True).tz_convert("Asia/Ho_Chi_Minh").tz_localize(None) if t else [],
                      **{n: pd.to_numeric(pd.Series(j.get(k) or [], dtype=float)) for n, k in
                         zip(COLS[1:], ["o", "h", "l", "c", "v"])}})
    return d[COLS]


def udf(url: str, symbol: str, res: str, days: int) -> pd.DataFrame:
    parts, a = [], START
    while a <= END:
        b = min(a + dt.timedelta(days=days - 1), END)
        j = request("GET", url, 2.0, params={"symbol": symbol, "resolution": res, "from": unix(a), "to": unix(b, True)}, headers=UA)
        parts.append(frame(j))
        a = b + dt.timedelta(days=1)
    return pd.concat([p for p in parts if len(p)], ignore_index=True)


def vci(symbol: str, tf: str, count: int) -> pd.DataFrame:
    """Page backwards from the boundary until the server returns nothing older."""
    to, parts = unix(END, True), []
    while True:
        j = request("POST", VCI_URL, 10.0, json={"timeFrame": tf, "symbols": [symbol], "to": to, "countBack": count}, headers=HEADERS)
        j = j.get("data", j) if isinstance(j, dict) else j
        if not j or not j[0].get("t"):
            break
        d = frame({**j[0], "t": [int(x) for x in j[0]["t"]]})
        oldest = int(min(int(x) for x in j[0]["t"]))
        parts.append(d)
        print(f"  VCI {symbol} {tf}: {len(d)} bars back to {d.ts.min()}", flush=True)
        if oldest >= to:
            break
        to = oldest - 1
    return pd.concat(parts, ignore_index=True)


def save(d: pd.DataFrame, name: str) -> None:
    d = d[d.ts.dt.date <= END].drop_duplicates("ts").sort_values("ts")
    d.to_csv(OUT / f"{name}.csv", index=False)
    print(f"{name}: {len(d)} bars, {d.ts.min()} .. {d.ts.max()}", flush=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for c in ("F1M", "F2M"):
        save(udf(DNSE, f"VN30{c}", "1", 14), f"dnse_{c}_1m")
        save(udf(DNSE, f"VN30{c}", "1D", 365), f"dnse_{c}_1d")
        save(udf(DNSE, f"VN30{c}", "5", 30), f"dnse_{c}_5m")          # fills days with no 1m bars
    save(udf(VND, "VN30F1M", "D", 365), "vnd_F1M_1d")
    for c in ("F1M", "F2M"):
        save(vci(f"VN30{c}", "ONE_DAY", 5000), f"vci_{c}_1d")
    save(vci("VN30F1M", "ONE_MINUTE", 20000), "vci_F1M_1m")


if __name__ == "__main__":
    main()
