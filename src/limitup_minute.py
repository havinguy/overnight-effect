"""1-minute bars on the exit day of each limit-up event from 2023-09-11 (stress test Q1/Q2, VALIDATION_PLAN.md).

Source: VCI chart endpoint ONE_MINUTE. Prices are back-adjusted, volumes raw. One request per event. Writes to the gitignored snapshot; resumable. Usage: python3 src/limitup_minute.py
"""
from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).parent))
from data_cap import DATA_CAP  # noqa: E402
from fetch_vci_direct import HEADERS, URL  # noqa: E402
from limitup_backtest import SNAP  # noqa: E402

OUT = SNAP / "minute"
FIRST = "2023-09-11"


def pull(sym: str, date: str, session: requests.Session) -> str | None:
    """Exit-day minute bars for one event, plus the previous session's (for its closing-auction bar)."""
    f = OUT / f"{sym}_{date}.csv.gz"
    if f.exists():
        return None
    to = int(pd.Timestamp(date + " 15:30", tz="Asia/Ho_Chi_Minh").timestamp())
    body = {"timeFrame": "ONE_MINUTE", "symbols": [sym], "to": to, "countBack": 500}  # one symbol per request
    for attempt in range(5):
        try:
            r = session.post(URL, json=body, headers=HEADERS, timeout=60)
            r.raise_for_status()
            j = r.json()
            break
        except (requests.RequestException, ValueError):
            time.sleep(5 * (attempt + 1))
    else:
        return f"{sym} {date}: fetch failed"
    x = pd.DataFrame({k: (j[0][k] if j else []) for k in "tohlcv"}).astype(float)
    ts = pd.to_datetime(x.t.astype("int64"), unit="s", utc=True).dt.tz_convert("Asia/Ho_Chi_Minh")
    x["date"], x["time"] = ts.dt.strftime("%Y-%m-%d"), ts.dt.strftime("%H:%M")
    x = x[x.date <= date].drop(columns="t")
    prev = x.date[x.date < date].max() if (x.date < date).any() else None
    x[(x.date == date) | (x.date == prev)].to_csv(f, index=False, compression={"method": "gzip", "mtime": 0})
    time.sleep(0.35)
    return None


def main() -> None:
    e = pd.read_csv(SNAP / "events.csv")
    e = e[(e.status == "ok") & (e.exit >= FIRST) & (e.exit <= DATA_CAP)]
    OUT.mkdir(exist_ok=True)
    session, errors = requests.Session(), []
    keys = sorted(set(zip(e.sym, e.exit)))
    with ThreadPoolExecutor(3) as ex:
        for i, err in enumerate(ex.map(lambda k: pull(*k, session), keys), 1):
            if err:
                errors.append(err)
            if i % 500 == 0:
                print(f"{i}/{len(keys)}", flush=True)
    print(f"done: {len(keys)} exit days, {len(errors)} errors", *errors[:10], sep="\n")


if __name__ == "__main__":
    main()
