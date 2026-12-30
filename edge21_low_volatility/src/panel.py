"""Build the edge-15 engine's panel from the limit-up VCI snapshot (see RULES.md 'Data').

Universe code is edge15_lottery_filter/src/run.py's. Snapshot path: env SNAPSHOT (folder with strategy_input/prices
and VNINDEX.csv); it is vendor data and is not in git.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

from engine import FLOOR, month_ends

SNAP = Path(os.environ.get("SNAPSHOT", "/home/user/overnight-effect/data/snapshots/limitup_20261229"))
CUT = "2026-11-17"


def _tick(raw, date):
    old = np.select([raw < 50_000, raw < 100_000], [100, 500], 1000)
    new = np.select([raw < 10_000, raw < 50_000], [10, 50], 100)
    return np.where(date < "2016-09-12", old, new)


def _fits(r, date, ceil, floor):
    band = np.where(date < "2013-01-15", 0.05, 0.07)
    up, dn = r * (1 + band), r * (1 - band)
    tu, td = _tick(up, date), _tick(dn, date)
    return (r > 0) & (np.abs(np.floor(up / tu + 1e-6) * tu - ceil) < 0.5) & (np.abs(np.ceil(dn / td - 1e-6) * td - floor) < 0.5)


def reference(d: pd.DataFrame):
    """(exchange reference, is-HOSE) from ceiling and floor; the vendor `ref` is often unadjusted on ex-dates."""
    date = d.date.to_numpy(str)
    ref, ceil, floor = (d[c].to_numpy(float) for c in ("ref", "ceiling", "floor"))
    mid = (ceil + floor) / 2
    out, hose = ref.copy(), _fits(ref, date, ceil, floor)
    step = _tick(mid, date)
    base = np.round(mid / step) * step
    for k in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6):
        cand = base + k * step
        new = ~hose & _fits(cand, date, ceil, floor)
        out[new], hose[new] = cand[new], True
    with np.errstate(divide="ignore", invalid="ignore"):
        use_mid = ~hose & (mid > 0) & (np.abs(mid / ref - 1) > 0.005)
    out[use_mid] = mid[use_mid]
    px = d[["open", "close"]].to_numpy(float)
    bad = (d.volume.to_numpy() > 0) & (((px > 0) & ((px > ceil[:, None] + 0.5) | (px < floor[:, None] - 0.5))).any(axis=1))
    out[bad], hose[bad] = ref[bad], False
    return out, hose


def load() -> dict:
    ix = pd.read_csv(SNAP / "VNINDEX.csv")
    ix["date"] = ix.date.astype(str).str[:10]
    ix = ix[(ix.date >= "2010-10-01") & (ix.date <= CUT)]
    cal = pd.DatetimeIndex(ix.date)
    cols = {k: [] for k in "ohlcv"}
    meta, codes = {}, []
    for f in sorted((SNAP / "strategy_input" / "prices").glob("*.csv.gz")):
        d = pd.read_csv(f)
        d = d[d.date <= CUT].sort_values("date").drop_duplicates("date").reset_index(drop=True)
        if not len(d):
            continue
        ref, hose = reference(d)
        traded = (d.volume > 0) & (d.close > 0)
        d = d.assign(ref2=ref, hose=hose)[traded].reset_index(drop=True)
        # A HOSE member on a day = most of its last 60 traded days fit HOSE's limits. One fitting day is not enough:
        # cheap HNX stocks fit by rounding (RULES.md, dated note).
        member = d.hose.astype(float).rolling(60, min_periods=1).mean() > 0.5
        d["hose"] = d.hose & member
        d["member"] = member
        if not len(d) or not d.hose.any():
            continue
        prev = d.close.shift().fillna(d.close)
        basis = np.where(d.hose & (d.ref2 > 0), d.ref2, prev)
        adj = d.close.iat[0] * np.cumprod(np.where(np.arange(len(d)) == 0, 1.0, d.close / basis))
        adj = np.asarray(adj, float)
        scale = adj / d.close.to_numpy(float)
        idx = pd.DatetimeIndex(d.date)
        p = pd.DataFrame({"o": np.where(d.open > 0, d.open, d.close) * scale, "h": d.high.to_numpy() * scale,
                          "l": d.low.to_numpy() * scale, "c": adj, "v": d.volume.to_numpy(float)}, index=idx)
        r = p.reindex(cal)
        r["v"] = r.v.fillna(0.0)
        halves = pd.Series(1 / scale, index=idx).groupby([idx.year, idx.month > 6]).tail(1)
        hose_days = idx[d.hose.to_numpy()]
        flags = pd.Series(d.member.to_numpy(), index=idx).reindex(cal).ffill().fillna(False).astype(bool)
        code = f.name.split(".")[0]
        codes.append(code)
        meta[code] = {"first": hose_days[0], "last": hose_days[-1], "first_price": idx[0], "member": flags.to_numpy(),
                      "k": sorted(halves.items())}
        for k in cols:
            cols[k].append(r[k].to_numpy())
    P = {k: np.column_stack(v) for k, v in cols.items()}
    P.update(cal=cal, codes=codes, meta=meta, index=ix.close.to_numpy(float))
    return P


def universe(P: dict) -> dict:
    """month-end row -> eligible column numbers (edge-15 run.py rules; rows <= s only)."""
    cal, codes, meta, C, V = P["cal"], P["codes"], P["meta"], P["c"], P["v"]
    U = {}
    for s in month_ends(cal):
        if s < 252:
            continue
        day, el = cal[s], []
        c60, v60 = C[s - 59:s + 1], V[s - 59:s + 1]
        traded = (v60 > 0).sum(0)
        for j, code in enumerate(codes):
            m = meta[code]
            if not (m["first"] <= day <= m["last"]) or not m["member"][s] or traded[j] < 40 or m["first_price"] > cal[s - 251]:
                continue
            k = None
            for d, val in m["k"]:
                if d > day:
                    break
                k = val
            if k is None or np.median(np.nan_to_num(c60[:, j]) * v60[:, j]) * k < FLOOR:
                continue
            el.append(j)
        if len(el) >= 20:
            U[s] = el
    return U
