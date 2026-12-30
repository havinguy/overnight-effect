"""Fill test at VND 40m and 50m, whole and split. Plan: limitup/FILL_SMALL_PLAN.md (committed first).

Usage: python3 src/limitup_fill_small.py   (needs the snapshot and minute files). Writes aggregates only to
limitup/fill_small.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import limitup_backtest as bt  # noqa: E402

SIZES = (40e6, 50e6)
PIECES = (None, 10e6, 5e6)          # None = whole order at the open


def minute_times(n: int) -> list[str]:
    return [f"09:{15 + (15 * i) // n:02d}" for i in range(n)]


def main() -> None:
    stocks, _, _ = bt.load()
    e = pd.read_csv(bt.SNAP / "events.csv")
    e = e[(e.status == "ok") & (e.exit >= "2023-09-11")]
    recs = []
    for r in e.itertuples():
        x = pd.read_csv(bt.SNAP / "minute" / f"{r.sym}_{r.exit}.csv.gz")
        x = x[(x.date == r.exit) & (x.v > 0)].sort_values("time").reset_index(drop=True)
        d = stocks[r.sym]
        day, t = d[d.date == r.exit].iloc[0], d[d.date == r.date].iloc[0]
        vol = dict(zip(x.time, x.v))
        base = x.o.iloc[0]
        for V in SIZES:
            lots = int(V // (100 * t.close))
            for piece in PIECES:
                rec = {"size": V, "piece": piece or 0, "date": r.date, "H": r.H, "m": r.m, "lots": lots,
                       "value": lots * 100 * t.close, "ceil_open": day.open >= day.ceiling - 0.5,
                       "liquid10": t.liq >= 1e10, "under_lot": (piece or V) < 100 * t.close}
                if lots:
                    n = 1 if piece is None else min(int(round(V / piece)), lots)
                    shares = [100 * (lots // n + (i < lots % n)) for i in range(n)]
                    times = minute_times(n)
                    traded = [vol.get(tm, 0) for tm in times]
                    rec["fit10"] = all(q <= 0.10 * v for q, v in zip(shares, traded))
                    rec["fit100"] = all(q <= v for q, v in zip(shares, traded))
                    rec["pieces_fit10"] = np.mean([q <= 0.10 * v for q, v in zip(shares, traded)])
                    rec["median_share"] = np.median([q / v if v else np.inf for q, v in zip(shares, traded)])
                    rec["n_pieces"] = n
                    for col, field in (("ratio", "c"), ("ratio_low", "l")):
                        px = []
                        for i, tm in enumerate(times):
                            w = x[x.time >= tm]
                            row = w.iloc[0] if len(w) else x.iloc[-1]
                            px.append(row.o if i == 0 else row[field])
                        rec[col] = np.dot(px, shares) / sum(shares) / base
                recs.append(rec)
    k = pd.DataFrame(recs)

    out = []
    for (V, piece), g in k.groupby(["size", "piece"]):
        label = {"size_m": int(V / 1e6), "order": "whole at open" if piece == 0 else f"{int(piece / 1e6)}m pieces"}
        ok = g[g.lots > 0]
        for group, s in {"all": ok, "median value >= 10bn": ok[ok.liquid10], "opens at ceiling": ok[ok.ceil_open],
                         "opens below ceiling": ok[~ok.ceil_open]}.items():
            row = {**label, "group": group, "events": len(s), "fit_10pct": s.fit10.mean(),
                   "fit_100pct": s.fit100.mean(), "mean_piece_fit_10pct": s.pieces_fit10.mean(),
                   "median_of_median_piece_share": s.median_share.median()}
            if group in ("all", "median value >= 10bn"):
                for col, name in (("ratio", "gain"), ("ratio_low", "gain_low")):
                    ratio = s[col] if piece else 1.0
                    x = (1 - bt.FEE) * ((1 + s.H) * ratio - 1) - s.m
                    st = bt.stat(x, s.date)
                    row.update({f"{name}_bp": st["mean_bp"], f"{name}_t": st["t"]})
                    if piece:
                        row[f"{name}_vs_open_bp"] = ((1 - bt.FEE) * (1 + s.H) * (ratio - 1)).mean() * 1e4
            if group == "all":
                row.update({"zero_lot_events": int((g.lots == 0).sum()), "piece_under_one_lot": g.under_lot.mean(),
                            "median_position_vnd_m": ok.value.median() / 1e6,
                            "p10_position_vnd_m": ok.value.quantile(0.1) / 1e6, "median_pieces": ok.n_pieces.median()})
            out.append(row)
    res = pd.DataFrame(out)
    res.to_csv(bt.OUT / "fill_small.csv", index=False, float_format="%.4f")
    with pd.option_context("display.width", 300, "display.max_columns", 30):
        print(res.to_string(index=False, float_format="%.3f", na_rep=""))


if __name__ == "__main__":
    main()
