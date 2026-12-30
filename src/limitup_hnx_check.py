"""Dated check (2026-12-30): HNX stocks that passed the HOSE test by price rounding. Changes no rule or verdict.

The limit-up work marked a day HOSE when its ceiling and floor fit HOSE's formula. Cheap HNX stocks can fit on
single days (100 VND ticks round 7% and 10% to the same price). Here every HOSE mark is also required to have most of
the stock's last 60 traded days fitting; the backtest, framework and buy-strategy numbers are recomputed both ways.
Usage: python3 src/limitup_hnx_check.py   -> limitup/hnx_check.csv  (aggregates only)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).parent))
import limitup_backtest as bt  # noqa: E402
import limitup_framework as fw  # noqa: E402
import limitup_strategy as st  # noqa: E402


def member_mask(d: pd.DataFrame) -> np.ndarray:
    traded = (d.volume > 0) & (d.close > 0)
    share = d.hose.astype(float).where(traded).dropna().rolling(60, min_periods=1).mean()
    return (share.reindex(d.index).ffill().fillna(0) > 0.5).to_numpy()


def main() -> None:
    rows = []

    def add(study, universe, name, x, dates):
        s = bt.stat(x, dates)
        rows.append({"study": study, "universe": universe, "measure": name, "n": s["n"], "mean_bp": s["mean_bp"], "t": s["t"]})

    stocks, vni, cal = bt.load()
    original = {k: d.hose.copy() for k, d in stocks.items()}
    session = requests.Session()
    for universe in ("as published", "HNX strays removed"):
        for k, d in stocks.items():
            d["hose"] = original[k] & member_mask(d.assign(hose=original[k])) if universe != "as published" else original[k]
        mkt = bt.basket(stocks)
        e = bt.build(stocks, vni, cal, mkt, "ceiling")
        e = e[e.status != "censored"].copy()
        e["x"] = bt.excess(e)
        e = e[e.x.notna()]
        add("exit backtest", universe, "extra from waiting (decides)", e.x, e.date)
        for name, mask in (("2011-2018", e.date <= "2018-12-31"), ("2019-2026", e.date >= "2019-01-01")):
            add("exit backtest", universe, name, e.x[mask], e.date[mask])

        days, firsts = fw.sessions_months(vni)
        pos, _ = fw.positions(stocks, firsts, 10e6, session)
        ev = fw.events(pos, vni)
        add("framework", universe, "B minus A (decides M1)", ev.BA, ev.month)
        add("framework", universe, "B minus C (M2)", ev.BC, ev.month)

    root = bt.SNAP / "strategy_input"
    s2, index = st.CsvLoader(root).load()
    s2, days = st.prepare(s2, index)
    days = [d for d in days if d >= st.START]
    original = {k: d.hose.copy() for k, d in s2.items()}
    for universe in ("as published", "HNX strays removed"):
        for k, d in s2.items():
            d["hose"] = original[k] & member_mask(d.assign(hose=original[k])) if universe != "as published" else original[k]
        ceil, other = st.candidates(s2, days)
        plans: dict = {}
        for case in ("all-filled", "pessimistic"):
            t = st.per_trade(s2, days, ceil, other, case, np.random.default_rng(20261229), plans)
            add("buy strategy", universe, f"net per trade, {case}", t.net, t.date)

    r = pd.DataFrame(rows)
    r.to_csv(bt.OUT / "hnx_check.csv", index=False, float_format="%.3f")
    print(r.pivot_table(index=["study", "measure"], columns="universe", values=["n", "mean_bp", "t"], sort=False).to_string(float_format="%.2f"))


if __name__ == "__main__":
    main()
