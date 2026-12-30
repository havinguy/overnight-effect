"""Combination 2: the low-turnover / near-high basket with and without the limit-up selling rule (RULES.md).

Selection is the source project's own engine.py and panel.capital_rows, unchanged. `simulate` below is the source
engine's trading loop with three additions: separate buy and sale fees, the ceiling overlay, optional board lots.
Usage: python3 limitup_combos/basket.py SOURCE_SRC_DIR   (writes aggregates to limitup_combos/results/)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SNAP = Path(os.environ.get("LIMITUP_SNAP", "/home/user/overnight-effect/data/snapshots/limitup_20261229"))
CUT = "2026-11-17"
COSTS = {"main 15.4bp": (0.00027, 0.00127), "30bp": (0.0010, 0.0020), "40bp": (0.0020, 0.0020)}


def build_panel(src: Path):
    sys.path.insert(0, "/home/user/overnight-effect/src")
    sys.path.insert(0, str(src))
    from limitup_backtest import reference
    from panel import capital_rows
    ix = pd.read_csv(SNAP / "VNINDEX.csv")
    ix["date"] = ix.date.astype(str).str[:10]
    ix = ix[(ix.date >= "2010-10-01") & (ix.date <= CUT)]
    cal = pd.DatetimeIndex(ix.date)
    codes = json.loads((SNAP / "ltb" / "codes.json").read_text())
    cols = {k: [] for k in ("o", "h", "l", "c", "v", "ceil", "kday")}
    meta, keep = {}, []
    for code in codes:
        d = pd.read_csv(SNAP / "strategy_input" / "prices" / f"{code}.csv.gz")
        d = d[d.date <= CUT].sort_values("date").drop_duplicates("date").reset_index(drop=True)
        ref, hose, _ = reference(d)
        traded = (d.volume > 0) & (d.close > 0)
        d = d.assign(ref2=ref, hose=hose)[traded].reset_index(drop=True)
        if not d.hose.any():
            continue
        prev = d.close.shift().fillna(d.close)
        base = np.where(d.hose & (d.ref2 > 0), d.ref2, prev)          # exchange reference on HOSE, else last close
        adj = d.close.iat[0] * np.cumprod(np.where(np.arange(len(d)) == 0, 1.0, d.close / base))
        f = np.asarray(adj, float) / d.close.to_numpy(float)          # adjusted per raw
        idx = pd.DatetimeIndex(d.date)
        p = pd.DataFrame({"o": np.where(d.open > 0, d.open, d.close) * f, "h": d.high.to_numpy() * f,
                          "l": d.low.to_numpy() * f, "c": np.asarray(adj, float), "v": d.volume.to_numpy(float),
                          "ceil": (d.hose & (d.close >= d.ceiling - 0.5)).to_numpy(float), "kday": 1 / f}, index=idx)
        assert p.c.notna().all() and (p.v > 0).all()
        r = p.reindex(cal)
        r["v"], r["ceil"] = r.v.fillna(0.0), r.ceil.fillna(0.0)
        halves = p.groupby([p.index.year, (p.index.month > 6)]).tail(1)
        hose_days = idx[d.hose.to_numpy()]
        meta[code] = {"first": hose_days[0], "last": hose_days[-1], "first_price": idx[0],
                      "k": sorted((i, v) for i, v in halves.kday.items()), "cap": capital_rows(code, SNAP / "ltb")}
        keep.append(code)
        for k in cols:
            cols[k].append(r[k].to_numpy())
    P = {k: np.column_stack(v) for k, v in cols.items()}
    P.update(cal=cal, codes=keep, meta=meta, index=ix.close.to_numpy(float))
    return P


def simulate(P, targets, buy_fee, sell_fee, overlay=False, lot_capital=None):
    """Source engine loop (trade at close of s+1) with separate fees, the overlay and optional 100-share lots."""
    from engine import LIMIT_CHANGE
    cal, codes, meta = P["cal"], P["codes"], P["meta"]
    C, H, L, V, O = P["c"], P["h"], P["l"], P["v"], P["o"]
    T, n = C.shape
    px = pd.DataFrame(C).ffill().to_numpy()
    with np.errstate(invalid="ignore"):
        ret = np.vstack([np.full(n, np.nan), C[1:] / px[:-1] - 1])
    last_trade = np.array([np.flatnonzero(V[:, j] > 0).max(initial=-1) for j in range(n)])
    lasthose = np.array([cal.searchsorted(meta[c]["last"], side="right") - 1 for c in codes])
    trade_days = {s + 1: tg for s, tg in targets.items() if s + 1 < T}
    start = min(trade_days)
    units, cash, parked = np.zeros(n), 1.0, 0.0
    bought_at = np.full(n, -10)
    orders, pending, nav_pre = {}, set(), {}
    stats = {"ceiling_sales": 0, "buys": 0, "unaffordable_lot": 0}
    for t in range(start, T):
        for j in sorted(pending):                                   # overlay: sell at this open
            if units[j] <= 0:
                pending.discard(j)
            elif V[t, j] > 0 and not H[t, j] <= px[t - 1, j] * (1 - (0.045 if cal[t] < LIMIT_CHANGE else 0.065)):
                parked += units[j] * O[t, j] * (1 - sell_fee)
                units[j] = 0.0
                orders.pop(int(j), None)
                pending.discard(j)
                stats["ceiling_sales"] += 1
        value = np.where(units > 0, units * px[t], 0.0)
        nav = cash + parked + value.sum()
        if t in trade_days:
            nav_pre[t] = nav
            cash, parked = cash + parked, 0.0
            tg = trade_days[t]
            if tg is not None:
                w = nav / len(tg) if tg else 0.0
                orders = {j: [w if j in tg else 0.0, 0, t] for j in set(tg) | set(np.flatnonzero(units > 0).tolist())}
        for j in np.flatnonzero((units > 0) & (t > lasthose)):
            if V[t, j] > 0:
                cash += units[j] * px[t, j] * (1 - sell_fee)
                units[j] = 0.0
                orders.pop(int(j), None)
        limit = 0.045 if cal[t] < LIMIT_CHANGE else 0.065
        sells, buys = [], []
        for j, (target, age, buy_from) in list(orders.items()):
            delta = target - units[j] * (px[t, j] if units[j] > 0 else 0.0)
            (sells if delta < 0 else buys).append((j, delta, age, buy_from))
        for j, delta, age, _ in sells:
            locked = ret[t, j] <= -limit and C[t, j] <= L[t, j] * 1.001
            if V[t, j] > 0 and not locked and t - bought_at[j] >= 2 and t <= lasthose[j]:
                amt = min(-delta, units[j] * px[t, j])
                units[j] -= amt / px[t, j]
                cash += amt * (1 - sell_fee)
                del orders[j]
                if units[j] * px[t, j] < 1e-12:
                    units[j] = 0.0
        ready = []
        for j, delta, age, buy_from in buys:
            if delta <= 1e-12:
                del orders[j]
                continue
            if t < buy_from:
                continue
            locked = ret[t, j] >= limit and C[t, j] >= H[t, j] * 0.999
            if V[t, j] > 0 and not locked and t <= lasthose[j]:
                ready.append((j, delta))
            else:
                orders[j][1] += 1
                if orders[j][1] >= 6:
                    del orders[j]
        need = sum(d for _, d in ready) * (1 + buy_fee)
        scale = min(1.0, max(cash, 0.0) / need) if need > 0 else 0.0
        for j, delta in ready:
            amt = delta * scale
            if lot_capital:
                raw = C[t, j] * P["kday"][t, j]
                amt = np.floor(amt * lot_capital / (raw * 100)) * 100 * raw / lot_capital
                if amt <= 0:
                    stats["unaffordable_lot"] += 1
                    del orders[j]
                    continue
            if amt > 0:
                units[j] += amt / C[t, j]
                cash -= amt * (1 + buy_fee)
                bought_at[j] = t
                stats["buys"] += 1
            del orders[j]
        if overlay:                                                  # known at this close, acted on at the next open
            pending |= {int(j) for j in np.flatnonzero((units > 0) & (P["ceil"][t] > 0) & (t - bought_at >= 2))}
    dead = (units > 0) & (T - 1 - last_trade >= 60)
    days = sorted(nav_pre)
    navs = np.array([nav_pre[d] for d in days])
    for j in np.flatnonzero(dead):
        i = np.searchsorted(days, last_trade[j], side="right")
        navs[i:] -= units[j] * px[-1, j]
    series = pd.Series(navs[1:] / navs[:-1] - 1, index=cal[days[:-1]])
    return series, stats


def main() -> None:
    src = Path(sys.argv[1])
    P = build_panel(src)
    from engine import nw_t, select, eligible
    from study import build
    F, signals, cov = build(P)
    basket = {s: select(F[s], P["codes"], eligible(F[s])) for s in signals}
    every = {s: [int(j) for j in eligible(F[s])] for s in signals}
    rows, info = [], {"codes": len(P["codes"]), "signals": len(signals), "first_signal": str(P["cal"][signals[0]].date()),
                      "eligible_median": float(np.median([len(v) for v in every.values()]))}
    series = {}
    for cost, (b, s) in COSTS.items():
        with_rule, st = simulate(P, basket, b, s, overlay=True)
        without, _ = simulate(P, basket, b, s)
        ew, _ = simulate(P, every, b, s)
        series[cost] = (with_rule, without, ew)
        if cost == "main 15.4bp":
            info["ceiling_sales"], info["buys"] = st["ceiling_sales"], st["buys"]
        for versus, other in (("basket without the rule", without), ("equal weight", ew)):
            x = with_rule - other
            mid = len(x) // 2
            for cut, y in (("all", x), ("first half", x.iloc[:mid]), ("second half", x.iloc[mid:])):
                mean, _, t = nw_t(y.to_numpy())
                rows.append({"cost": cost, "versus": versus, "cut": cut, "months": len(y), "mean_pct_per_month": mean * 100, "t": t})
    r = pd.DataFrame(rows)
    k = r.set_index(["cost", "versus", "cut"])
    checks = {}
    for versus in ("basket without the rule", "equal weight"):
        a = k.loc[("main 15.4bp", versus, "all")]
        checks[f"{versus}: t>=2.7"] = bool(a.mean_pct_per_month > 0 and a.t >= 2.7)
        checks[f"{versus}: both halves >0"] = bool(k.loc[("main 15.4bp", versus, "first half")].mean_pct_per_month > 0
                                                 and k.loc[("main 15.4bp", versus, "second half")].mean_pct_per_month > 0)
        for c in ("30bp", "40bp"):
            checks[f"{versus}: positive at {c}"] = bool(k.loc[(c, versus, "all")].mean_pct_per_month > 0)
    word = "KEEP" if all(checks.values()) else "DROP"
    b, s = COSTS["main 15.4bp"]
    for name, tg, ov in (("lots 50m, with rule", basket, True), ("lots 50m, without", basket, False)):
        x, st = simulate(P, tg, b, s, overlay=ov, lot_capital=50e6)
        info[f"{name}: CAGR %"] = round((np.prod(1 + x) ** (12 / len(x)) - 1) * 100, 2)
        info[f"{name}: unaffordable buys"] = st["unaffordable_lot"]
    for name, x in zip(("with rule", "without rule", "equal weight"), series["main 15.4bp"]):
        info[f"{name}: CAGR %"] = round((np.prod(1 + x) ** (12 / len(x)) - 1) * 100, 2)
    out = HERE / "results"
    r.to_csv(out / "basket_lowturn.csv", index=False, float_format="%.4f")
    pd.Series({"verdict": word, **checks, **info}).to_csv(out / "basket_lowturn_verdict.csv", header=False)
    pd.DataFrame(dict(zip(("with_rule", "without_rule", "equal_weight"), series["main 15.4bp"]))).to_csv(
        out / "basket_lowturn_monthly.csv", float_format="%.6f", index_label="trade_date")
    print(r.to_string(index=False, float_format="%.3f"))
    print(info, checks, "VERDICT:", word)


if __name__ == "__main__":
    main()
