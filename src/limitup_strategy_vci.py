"""Convert the VCI snapshot into the input of src/limitup_strategy.py (run before any strategy result).

One vendor repair, carried over from limitup/RULES.md amendment 1: on dates where over 5% of traded rows break
their own ceiling/floor, the limits are blanked for every stock (no signal on that date; reference = VCI field).
Writes to the gitignored snapshot. Nothing is downloaded.
Usage: python3 src/limitup_strategy_vci.py  then  python3 src/limitup_strategy.py data/snapshots/limitup_20261229/strategy_input
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from limitup_backtest import SNAP, reference  # noqa: E402
from limitup_strategy import COLS  # noqa: E402

OUT = SNAP / "strategy_input"


def main() -> None:
    (OUT / "prices").mkdir(parents=True, exist_ok=True)
    frames = {f.name.split(".")[0]: pd.read_csv(f) for f in sorted((SNAP / "prices").glob("*.csv.gz"))}
    flags = []
    for d in frames.values():
        if len(d):
            bad = reference(d)[2]
            flags.append(pd.DataFrame({"date": d.date, "bad": bad})[d.volume > 0])
    share = pd.concat(flags).groupby("date").bad.mean()
    corrupt = sorted(share[share > 0.05].index)
    rows = 0
    for sym, d in frames.items():
        d = d[COLS].copy()
        d.loc[d.date.isin(corrupt), ["ceiling", "floor"]] = 0
        rows += len(d)
        d.to_csv(OUT / "prices" / f"{sym}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    shutil.copy(SNAP / "VNINDEX.csv", OUT / "VNINDEX.csv")
    print(f"symbols {len(frames)} (with rows {sum(len(d) > 0 for d in frames.values())}), rows {rows}, corrupt dates {corrupt}")


if __name__ == "__main__":
    main()
