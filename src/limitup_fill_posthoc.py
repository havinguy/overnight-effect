"""POST HOC, raised by review of FILL_SMALL.md; cannot change its pre-registered readings.

(a) Volume-paced split: take up to 10% of each minute's volume, in whole lots, from 09:15 until done.
(b) Whole order at the open if the auction were only 90% or 70% of the 09:15 bar.
Usage: python3 src/limitup_fill_posthoc.py  -> limitup/fill_small_posthoc.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import limitup_backtest as bt  # noqa: E402


def main() -> None:
    stocks, _, _ = bt.load()
    e = pd.read_csv(bt.SNAP / "events.csv")
    e = e[(e.status == "ok") & (e.exit >= "2023-09-11")]
    recs = []
    for r in e.itertuples():
        x = pd.read_csv(bt.SNAP / "minute" / f"{r.sym}_{r.exit}.csv.gz")
        x = x[(x.date == r.exit) & (x.v > 0)].sort_values("time")
        d = stocks[r.sym]
        t = d[d.date == r.date].iloc[0]
        first = x.v.iloc[0] if x.time.iloc[0] == "09:15" else 0
        for V in (40e6, 50e6):
            shares = int(V // (100 * t.close)) * 100
            left, paid = shares, 0.0
            for i, bar in enumerate(x[x.time <= "09:29"].itertuples()):
                take = min(left, int(0.10 * bar.v // 100) * 100)
                paid += take * (bar.o if i == 0 else bar.c)
                left -= take
            done = left == 0
            if left:                                   # remainder at the next traded minute after 09:29
                late = x[x.time > "09:29"]
                paid += left * (late.c.iloc[0] if len(late) else x.c.iloc[-1])
            cost = (1 - bt.FEE) * (1 + r.H) * (paid / shares / x.o.iloc[0] - 1)
            recs.append({"size_m": int(V / 1e6), "done": done, "cost": cost,
                         "f100": shares <= 0.10 * first, "f90": shares <= 0.09 * first, "f70": shares <= 0.07 * first})
    g = pd.DataFrame(recs).groupby("size_m")
    out = pd.DataFrame({"events": g.size(), "paced_done_by_0929": g.done.mean(), "paced_cost_vs_open_bp": g.cost.mean() * 1e4,
                        "whole_fit_auction_is_bar": g.f100.mean(), "whole_fit_auction_90pct": g.f90.mean(),
                        "whole_fit_auction_70pct": g.f70.mean()})
    out.to_csv(bt.OUT / "fill_small_posthoc.csv", float_format="%.4f")
    print(out.to_string())


if __name__ == "__main__":
    main()
