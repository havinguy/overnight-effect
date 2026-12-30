"""Download 1-minute bars for the VN30F vs VN30 lead-lag test (lead_lag/RULES.md).

Read-only public chart endpoints, no login. Writes to data/raw_intraday/lead_lag/ (gitignored), capped at the frozen
data boundary. A file already there is kept. Pacing: DNSE 2 s, VCI 10 s (its robots.txt Crawl-delay).
Usage: python3 lead_lag/fetch.py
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

OUT = ROOT / "data" / "raw_intraday" / "lead_lag"
END = dt.date.fromisoformat(DATA_CAP)
ICT = dt.timezone(dt.timedelta(hours=7))
DNSE = "https://services.entrade.com.vn/chart-api/v2/ohlcs/"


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
        print(f"  retry {attempt + 1} ({err})", flush=True)
        time.sleep(pause + 5 * 2 ** attempt)
    raise RuntimeError(f"giving up on {url}: {err}")


def frame(j: dict) -> pd.DataFrame:
    t = [int(x) for x in j.get("t") or []]
    ts = pd.to_datetime(t, unit="s", utc=True).tz_convert("Asia/Ho_Chi_Minh").tz_localize(None)
    return pd.DataFrame({"ts": ts, "open": j.get("o") or [], "close": j.get("c") or [], "volume": j.get("v") or []})


def save(parts: list[pd.DataFrame], name: str) -> None:
    d = pd.concat([p for p in parts if len(p)], ignore_index=True)
    d = d[d.ts.dt.date <= END].drop_duplicates("ts").sort_values("ts")
    d.to_csv(OUT / f"{name}.csv", index=False)
    print(f"{name}: {len(d)} bars, {d.ts.min()} .. {d.ts.max()}", flush=True)


def dnse(kind: str, symbol: str, name: str, start: dt.date) -> None:
    if (OUT / f"{name}.csv").exists():
        return
    parts, a = [], start
    while a <= END:
        b = min(a + dt.timedelta(days=13), END)
        parts.append(frame(request("GET", DNSE + kind, 2.0, headers={"User-Agent": HEADERS["User-Agent"]},
                                   params={"symbol": symbol, "resolution": "1", "from": unix(a), "to": unix(b, True)})))
        a = b + dt.timedelta(days=1)
    save(parts, name)


def vci(symbol: str, name: str) -> None:
    if (OUT / f"{name}.csv").exists():
        return
    to, parts = unix(END, True), []
    while True:
        j = request("POST", VCI_URL, 10.0, headers=HEADERS,
                    json={"timeFrame": "ONE_MINUTE", "symbols": [symbol], "to": to, "countBack": 20000})
        j = j.get("data", j) if isinstance(j, dict) else j
        if not j or not j[0].get("t"):
            break
        parts.append(frame(j[0]))
        oldest = int(min(int(x) for x in j[0]["t"]))
        if oldest >= to:
            break
        to = oldest - 1
    save(parts, name)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    dnse("derivative", "VN30F1M", "dnse_F1M_1m", dt.date(2018, 8, 10))
    dnse("index", "VN30", "dnse_VN30_1m", dt.date(2020, 1, 1))
    vci("VN30F1M", "vci_F1M_1m")
    vci("VN30", "vci_VN30_1m")
