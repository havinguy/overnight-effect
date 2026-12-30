"""POST HOC (not in VALIDATION_PLAN.md; cannot change any verdict): context for the failed Q1 fill test.

Usage: python3 src/limitup_posthoc.py  (after limitup_validate.py). Writes limitup/validation_posthoc.csv.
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
    out = []
    for r in e.itertuples():
        x = pd.read_csv(bt.SNAP / "minute" / f"{r.sym}_{r.exit}.csv.gz")
        x = x[(x.date == r.exit) & (x.v > 0)].sort_values("time")
        if x.empty:
            continue
        d = stocks[r.sym]
        day, t = d[d.date == r.exit].iloc[0], d[d.date == r.date].iloc[0]
        px = x.c * day.close / x.c.iloc[-1]            # undo back-adjustment
        val = px * x.v
        out.append({"first": val[x.time == "09:15"].sum(), "m5": val[x.time <= "09:19"].sum(),
                    "m15": val[x.time <= "09:29"].sum(), "ceil_open": day.open >= day.ceiling - 0.5,
                    "liquid10": t.liq >= 1e10})
    k = pd.DataFrame(out)
    res = []
    for group, g in {"all": k, "exit opens at ceiling": k[k.ceil_open], "exit opens below ceiling": k[~k.ceil_open],
                     "median value >= 10bn": k[k.liquid10]}.items():
        for window in ("first", "m5", "m15"):
            for size in (0.1, 0.5, 1.0):
                res.append({"group": group, "window": {"first": "09:15 bar", "m5": "09:15-09:19", "m15": "09:15-09:29"}[window],
                            "order_bn_vnd": size, "n": len(g), "share_le_10pct": (g[window] >= size * 1e10).mean()})
    r = pd.DataFrame(res)
    r.to_csv(bt.OUT / "validation_posthoc.csv", index=False, float_format="%.4f")
    print(r.to_string(index=False))


if __name__ == "__main__":
    main()
