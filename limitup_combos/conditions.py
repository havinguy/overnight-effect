"""Conditions 1, 3, 4, 5 of limitup_combos/RULES.md: which ceiling closes to sell.

Usage: python3 limitup_combos/conditions.py {losers,regime,auction,insider}
Reads the (gitignored) snapshot and framework positions of the main checkout; writes aggregates only.
"""
from __future__ import annotations

import os
import subprocess
import sys
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SNAP = Path(os.environ.get("LIMITUP_SNAP", "/home/user/overnight-effect/data/snapshots/limitup_20261229"))
CUT = "2026-11-17"
OLD_BUY, OLD_SELL = 0.0015, 0.0025
COSTS = {"main 15.4bp": (0.00027, 0.00127), "30bp": (0.0010, 0.0020), "40bp": (0.0020, 0.0020)}


def positions() -> pd.DataFrame:
    """Triggered framework positions with the gross (before cost) growth of B and C."""
    e = pd.read_csv(SNAP / "framework_events.csv")
    for arm in ("B", "C"):
        e[f"g{arm}"] = (e[arm] / e.cost + 1 + OLD_BUY) / (1 - OLD_SELL)
    return e[["sym", "month", "trig", "gB", "gC"]].reset_index(drop=True)


def cluster(x: pd.Series, month: pd.Series) -> tuple[float, float]:
    n, mu = len(x), x.mean()
    g = (x - mu).groupby(month).sum()
    se = np.sqrt(len(g) / (len(g) - 1) * (g ** 2).sum()) / n
    return mu * 1e4, mu / se


def judge(e: pd.DataFrame, sell: pd.Series, name: str) -> pd.DataFrame:
    """e: positions in the sample; sell: True = sell next morning. Applies the keep rule."""
    out = []
    months = sorted(e.month.unique())
    mid = months[len(months) // 2]
    for cost, (buy, sale) in COSTS.items():
        net = {a: e[f"g{a}"] * (1 - sale) - (1 + buy) for a in ("B", "C")}
        follow = net["B"].where(sell, net["C"])
        for versus, diff in (("always keep", follow - net["C"]), ("always sell", follow - net["B"])):
            for cut, mask in (("all", e.month == e.month), ("first half", e.month < mid), ("second half", e.month >= mid)):
                mean, t = cluster(diff[mask], e.month[mask])
                out.append({"combination": name, "cost": cost, "versus": versus, "cut": cut, "positions": int(mask.sum()),
                            "sell_cases": int(sell[mask].sum()), "keep_cases": int((~sell[mask]).sum()),
                            "mean_bp": mean, "t": t})
    return pd.DataFrame(out)


def verdict(r: pd.DataFrame) -> tuple[str, dict]:
    k = r[r.versus == "always keep"].set_index(["cost", "cut"])
    a = k.loc[("main 15.4bp", "all")]
    if min(a.sell_cases, a.keep_cases) < 100:
        return "NOT ENOUGH CASES", {}
    checks = {"t>=2.7": bool(a.mean_bp > 0 and a.t >= 2.7),
              "both halves >0": bool(k.loc[("main 15.4bp", "first half")].mean_bp > 0
                                     and k.loc[("main 15.4bp", "second half")].mean_bp > 0),
              "positive at 30bp": bool(k.loc[("30bp", "all")].mean_bp > 0),
              "positive at 40bp": bool(k.loc[("40bp", "all")].mean_bp > 0)}
    return ("KEEP" if all(checks.values()) else "DROP"), checks


# ---------------------------------------------------------------- the conditions

def prices() -> dict:
    out = {}
    for f in sorted((SNAP / "strategy_input" / "prices").glob("*.csv.gz")):
        d = pd.read_csv(f)
        d = d[d.date <= CUT]
        if len(d):
            out[f.name.split(".")[0]] = d.sort_values("date").drop_duplicates("date").reset_index(drop=True)
    return out


def losers(e: pd.DataFrame):
    """Source: claude/loser-basket RULES.md. Sell if the stock is in a live 10-name loser cohort at t."""
    sys.path.insert(0, "/home/user/overnight-effect/src")
    from limitup_backtest import reference
    cal = pd.read_csv(SNAP / "VNINDEX.csv").date.astype(str).str[:10]
    cal = [d for d in cal if "2010-10-01" <= d <= CUT]
    month_end = pd.Series(cal).groupby(pd.Series(cal).str[:7]).last()
    months = list(month_end.index)
    frames = {}
    for sym, d in prices().items():
        ref, hose, _ = reference(d)
        traded = (d.volume > 0) & (d.close > 0) & (ref > 0)
        adj = np.cumprod(np.where(traded, d.close / np.where(ref > 0, ref, 1), 1.0))
        s = pd.DataFrame({"adj": adj, "traded": traded.to_numpy(), "value": d.value.fillna(0).to_numpy(), "hose": hose},
                         index=d.date)
        cs = s.reindex(cal)
        first = s.index[0]
        frames[sym] = (cs.adj.ffill(), cs.traded.fillna(False).astype(bool), cs.value.fillna(0),
                       s.hose[s.traded].reindex(cal).ffill().fillna(False).astype(bool), first)
    pos = {d: i for i, d in enumerate(cal)}
    cohorts = {}                                   # formation month -> the 10 losers
    for k in range(2, len(months)):
        s, a, b = month_end[months[k]], month_end[months[k - 2]], month_end[months[k - 1]]
        i = pos[s]
        cands = []
        for sym, (adj, traded, value, hose, first) in frames.items():
            if first > s or not hose.iat[i] or i - np.searchsorted(cal, first) + 1 < 252:
                continue
            if traded.iloc[i - 59:i + 1].sum() < 40:
                continue
            med = value.iloc[i - 59:i + 1].median()
            if med < 1e9 or traded.iloc[pos[a] + 1:pos[b] + 1].sum() < 10 or not np.isfinite(adj.iat[pos[a]]):
                continue
            cands.append((adj.iat[pos[b]] / adj.iat[pos[a]] - 1, -med, sym))
        if len(cands) >= 10:
            cohorts[months[k]] = {c[2] for c in sorted(cands)[:10]}
    flag, sample = [], []
    for r in e.itertuples():
        k = months.index(r.trig[:7])
        live = [months[k - 1], months[k - 2]] if k >= 2 else []
        have = len(live) == 2 and all(m in cohorts for m in live)
        sample.append(have)
        flag.append(have and any(r.sym in cohorts[m] for m in live))
    return pd.Series(flag, index=e.index), pd.Series(sample, index=e.index), {"cohorts_formed": len(cohorts)}


def regime(e: pd.DataFrame):
    csv = subprocess.check_output(["git", "-C", str(HERE.parent), "show",
                                   "origin/claude/vnindex-regime-filter:regime_filter/results/daily_signal.csv"], text=True)
    s = pd.read_csv(StringIO(csv)).set_index("date").signal_bull
    bull = e.trig.map(s)
    sample = bull.notna()
    return (bull == 0) & sample, sample, {"no_state_on_day": int((~sample & (e.trig >= "2018-08-01")).sum())}


def main() -> None:
    name = sys.argv[1]
    e = positions()
    local = {"losers": losers, "regime": regime}
    sys.path.insert(0, str(HERE))
    sell, sample, info = local[name](e) if name in local else __import__(f"cond_{name}").condition(e, SNAP)
    e, sell = e[sample].reset_index(drop=True), sell[sample].reset_index(drop=True)
    r = judge(e, sell, name)
    word, checks = verdict(r)
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    r.to_csv(out / f"{name}.csv", index=False, float_format="%.3f")
    pd.Series({"verdict": word, **checks, **info}).to_csv(out / f"{name}_verdict.csv", header=False)
    print(r[r.cost == "main 15.4bp"].to_string(index=False, float_format="%.2f"))
    print(r[(r.cut == "all") & (r.versus == "always keep")][["cost", "mean_bp", "t"]].to_string(index=False, float_format="%.2f"))
    print(info, checks, "VERDICT:", word)


if __name__ == "__main__":
    main()
