"""POST HOC, after the pre-registered result (NOT SHOWN). Cannot change the verdict.

(a) Positions capped at VND 10m (no compounding into sizes a ceiling queue could not supply).
(b) Which fill rate for unlocked ceiling closes the marks would need.
(c) Slower settlement before 2016 (first sale b+4).
(d) Harsh selection: the fills among unlocked ceiling closes are the ones that did worst afterwards.
Usage: python3 src/limitup_strategy_posthoc.py DATA_DIR
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import limitup_strategy as st  # noqa: E402

OUT = st.ROOT / "limitup" / "strategy"
DRAWS, CAP = 200, 10e6


def capped_sim(stocks, days, ceil, case, rng, plans):
    """Same as st.simulate, but each position is at most CAP and gains are not reinvested beyond it."""
    pos = {d: i for i, d in enumerate(days)}
    cash, held, n = 50e6, {}, 0
    equity = np.empty(len(days))
    for k, day in enumerate(days):
        for sym in [s for s, h in held.items() if h[0] == k]:
            cash += held.pop(sym)[2]
        cands = [c for c in ceil.get(day, []) if c[0] not in held and st.orderable(c[2], case)]
        free = st.SLOTS - len(held)
        if cands and free > 0:
            for j in rng.permutation(len(cands))[:free]:
                sym, b, kind = cands[j]
                price = stocks[sym].close.iat[b]
                lots = int(min(CAP, cash) // (price * 100 * (1 + st.BUY_FEE)))
                if lots <= 0 or not st.fills(kind, case, rng.random()):
                    continue
                if (sym, b) not in plans:
                    plans[sym, b] = st.exit_plan(stocks[sym], b, days, pos)
                plan, cost = plans[sym, b], lots * 100 * price * (1 + st.BUY_FEE)
                ret = st.net_return(plan, lots * 100, price)
                cash -= cost
                held[sym] = (plan[1] if plan[0] != "open" else len(days), cost, lots * 100 * price * (ret + 1 + st.BUY_FEE))
                n += 1
        equity[k] = cash + sum(h[1] for h in held.values())
    fall = (np.maximum.accumulate(equity) - equity).max()
    return cash + sum(h[2] for h in held.values()), n, fall


def main() -> None:
    stocks, index = st.CsvLoader(Path(sys.argv[1])).load()
    stocks, days = st.prepare(stocks, index)
    days = [d for d in days if d >= st.START]
    ceil, other = st.candidates(stocks, days)
    years, seed = len(days) / 250, 20261229
    plans: dict = {}

    rows = []
    for case in ("all-filled", "pessimistic", "pessimistic 0%", "pessimistic 100%"):
        rng = np.random.default_rng(seed)
        sims = np.array([capped_sim(stocks, days, ceil, case, rng, plans) for _ in range(DRAWS)])
        rows.append({"case": case, "median_gain_vnd_per_year": np.median(sims[:, 0] - 50e6) / years,
                     "p05_gain_vnd_per_year": np.quantile(sims[:, 0] - 50e6, 0.05) / years,
                     "p95_gain_vnd_per_year": np.quantile(sims[:, 0] - 50e6, 0.95) / years,
                     "share_draws_losing": (sims[:, 0] <= 50e6).mean(), "trades_per_year": sims[:, 1].mean() / years,
                     "median_worst_fall_vnd": np.median(sims[:, 2])})
    pd.DataFrame(rows).to_csv(OUT / "posthoc_capped.csv", index=False, float_format="%.3f")
    print(pd.DataFrame(rows).to_string(index=False))

    rows = []
    for p in (0.25, 0.4, 0.5, 0.55, 0.6, 0.7, 0.8, 0.9):
        st.CASES["p"] = p
        rng = np.random.default_rng(seed)
        t = st.per_trade(stocks, days, ceil, other, "p", rng, plans)
        final = np.array([st.simulate(stocks, days, ceil, "p", 50e6, rng, plans)["final"] for _ in range(DRAWS)])
        m = st.marks(t, final, 50e6)
        s = st.stat(t.net, t.date)
        rows.append({"fill_rate": p, "mean_bp": s["mean_bp"], "t": s["t"], "first_half_bp": t.net[t.date <= "2018-12-31"].mean() * 1e4,
                     "share_draws_up": (final > 50e6).mean(), "marks_passed": sum(map(bool, m.values()))})
    pd.DataFrame(rows).to_csv(OUT / "posthoc_fill_rate.csv", index=False, float_format="%.3f")
    print(pd.DataFrame(rows).to_string(index=False))
    del st.CASES["p"]

    # (c) b+4 before 2016
    original = st.exit_plan

    def slow(d, b, days_, pos):
        if d.date.iat[b] >= "2016-01-01":
            return original(d, b, days_, pos)
        later = dict(pos)
        later[d.date.iat[b]] = pos[d.date.iat[b]] + 1          # one more session before the first sale
        return original(d, b, days_, later)

    st.exit_plan = slow
    rows = []
    for case in ("all-filled", "pessimistic"):
        t = st.per_trade(stocks, days, ceil, other, case, np.random.default_rng(seed), {})
        s = st.stat(t.net, t.date)
        rows.append({"check": "b+4 before 2016", "case": case, "mean_bp": s["mean_bp"], "t": s["t"],
                     "first_half_bp": t.net[t.date <= "2018-12-31"].mean() * 1e4})
    st.exit_plan = original

    # (d) harsh selection among unlocked ceiling closes: fill only the worst quarter of each year
    t = st.per_trade(stocks, days, ceil, other, "pessimistic 100%", np.random.default_rng(seed), plans)
    closed = t[t.kind == "closed"]
    keep = closed.net <= closed.groupby(closed.date.str[:4]).net.transform(lambda x: x.quantile(0.25))
    harsh = pd.concat([t[t.kind == "failed"], closed[keep]])
    s = st.stat(harsh.net, harsh.date)
    rows.append({"check": "fills are the worst quarter", "case": "pessimistic", "mean_bp": s["mean_bp"], "t": s["t"],
                 "first_half_bp": harsh.net[harsh.date <= "2018-12-31"].mean() * 1e4})
    for kind, g in t.groupby("kind"):
        s = st.stat(g.net, g.date)
        rows.append({"check": "by kind", "case": kind, "mean_bp": s["mean_bp"], "t": s["t"],
                     "first_half_bp": g.net[g.date <= "2018-12-31"].mean() * 1e4})
    pd.DataFrame(rows).to_csv(OUT / "posthoc_checks.csv", index=False, float_format="%.3f")
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
