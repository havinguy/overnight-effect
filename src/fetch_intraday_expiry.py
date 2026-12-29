"""Download VN30 INDEX bars for the expiry-day settlement test (results/expiry_day/RULES.md).

Futures bars come from src/fetch_intraday_lastday.py. Writes to data/raw_intraday/expiry_day/ (gitignored), from
2022-05-01 (just before the current settlement rule) to the frozen data boundary.
Usage: python3 src/fetch_intraday_expiry.py
"""
from __future__ import annotations

import datetime as dt

import fetch_intraday_lastday as F

F.OUT = F.ROOT / "data" / "raw_intraday" / "expiry_day"
F.START = dt.date(2022, 5, 1)


def main() -> None:
    F.OUT.mkdir(parents=True, exist_ok=True)
    index = F.DNSE.replace("/derivative", "/index")
    for res, name, days in (("1", "1m", 14), ("5", "5m", 30), ("1D", "1d", 365)):
        F.save(F.udf(index, "VN30", res, days), f"dnse_VN30_{name}")
    F.save(F.udf(F.VND, "VN30", "D", 365), "vnd_VN30_1d")
    F.save(F.vci("VN30", "ONE_DAY", 5000).query("ts >= '2022-05-01'"), "vci_VN30_1d")
    F.save(F.vci("VN30", "ONE_MINUTE", 20000), "vci_VN30_1m")


if __name__ == "__main__":
    main()
