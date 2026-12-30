"""Condition 4: sell if the ceiling was reached only in the closing auction (RULES.md)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd


def condition(e: pd.DataFrame, snap: Path):
    """(sell, sample, info). Day-t bars sit in the exit-day minute file as its previous session."""
    ev = pd.read_csv(snap / "events.csv")
    exits = {(r.sym, r.date): r.exit for r in ev.itertuples()}
    sell, sample = [], []
    no_bars = no_1400 = no_atc = 0
    for r in e.itertuples():
        s, ok = False, False
        if r.trig >= "2023-09-11":
            f = snap / "minute" / f"{r.sym}_{exits.get((r.sym, r.trig))}.csv.gz"
            x = pd.read_csv(f, dtype={"time": str}) if f.exists() else pd.DataFrame(columns=["date", "time", "c", "v"])
            x = x[x.date == r.trig]
            atc, pre = x[x.time == "14:45"], x[(x.time >= "14:00") & (x.time <= "14:29") & (x.v > 0)]
            if not len(x):
                no_bars += 1
            elif not len(atc):
                no_atc += 1
            elif not len(pre):
                no_1400 += 1
            else:
                p1430 = pre.sort_values("time").c.iloc[-1]
                s, ok = bool(p1430 < atc.c.iloc[0] * (1 - 1e-6)), True
        sell.append(s)
        sample.append(ok)
    return (pd.Series(sell, index=e.index), pd.Series(sample, index=e.index),
            {"no_day_t_bars": no_bars, "no_1445_bar": no_atc, "no_bar_1400_1429": no_1400})
