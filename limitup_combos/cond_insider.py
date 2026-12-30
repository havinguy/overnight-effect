"""Condition 5: keep if a matched insider purchase notice is open at t, otherwise sell (RULES.md).

Notices come from the source project's own fetch_hose_news.py, fetch_cafef.py and match.py
(claude/epic-goldberg-rpezcb), run unchanged into the gitignored snapshot (insider/events_all.csv).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

HOLD = 19                                   # E .. E+19 sessions, the source's 20-day holding period


def condition(e: pd.DataFrame, snap: Path):
    n = pd.read_csv(snap / "insider" / "events_all.csv")
    n = n[n.matched.astype(bool)].copy()
    cal = pd.read_csv(snap / "VNINDEX.csv").date.astype(str).str[:10]
    cal = np.array(sorted(cal[cal <= "2026-11-17"]))
    t = pd.to_datetime(n.published)
    day = t.dt.strftime("%Y-%m-%d").to_numpy()
    known = n.time_known.astype(str).str.lower().eq("true").to_numpy()
    pre_open = known & (t.dt.hour.to_numpy() < 9)
    # E: that day if it trades and the notice was out before 09:00, else the next session after it
    n["E"] = [int(np.searchsorted(cal, d, side="left" if (p and d in set(cal)) else "right")) for d, p in zip(day, pre_open)]
    open_at = {}
    for r in n.itertuples():
        open_at.setdefault(r.sym, []).append(r.E)
    pos = {d: i for i, d in enumerate(cal)}
    keep = pd.Series([any(E <= pos[r.trig] <= E + HOLD for E in open_at.get(r.sym, [])) for r in e.itertuples()],
                     index=e.index)
    sample = pd.Series(True, index=e.index)
    return ~keep, sample, {"matched_notices": int(len(n)), "purchase_plans": int(len(pd.read_csv(snap / "insider" / "events_all.csv")))}
