"""Edge 20: 12-month momentum, as in ../RULES.md. Writes ../results/."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from engine import block_ci, max_drawdown, month_ends, nw_t, sharpe, simulate
from panel import load, universe

OUT = Path(__file__).resolve().parent.parent / "results"
MAIN = dict(buy_delay=2, settle=True)
COSTS = {"15.4bp": (0.00027, 0.00127), "40bp": (0.002, 0.002)}


def audit_row(P):
    """MAIN rule, main costs, on a given panel."""
    U = universe(P)
    codes, cal = P["codes"], P["cal"]
    px = pd.DataFrame(P["c"]).ffill().to_numpy()
    ends = month_ends(cal)
    pos = {s: i for i, s in enumerate(ends)}
    sig = [s for s in U if pos[s] >= 12 and s + 1 < len(cal)]
    basket = {}
    for s in sig:
        a, b = ends[pos[s] - 12], ends[pos[s] - 1]
        r = sorted((j for j in U[s] if np.isfinite(px[a, j])), key=lambda j: (-(px[b, j] / px[a, j] - 1), codes[j]))
        top = r[:int(round(len(r) / 5))]
        basket[s] = {int(j): 1.0 / len(top) for j in top}
    a, _ = simulate(P, basket, sides=COSTS["15.4bp"], **MAIN)
    f, _ = simulate(P, {s: {int(j): 1.0 / len(U[s]) for j in U[s]} for s in sig}, sides=COSTS["15.4bp"], **MAIN)
    x = (a["ret"] - f["ret"]).to_numpy()
    half = len(x) // 2
    return {"excess_pm": x.mean(), "t": nw_t(x)[2], "first_half": x[:half].mean(), "second_half": x[half:].mean()}


def main():
    OUT.mkdir(exist_ok=True)
    P = load()
    U = universe(P)
    codes, cal = P["codes"], P["cal"]
    px = pd.DataFrame(P["c"]).ffill().to_numpy()
    ends = month_ends(cal)
    pos = {s: i for i, s in enumerate(ends)}

    def ranked(s, back, skip):
        i = pos[s]
        a, b = ends[i - back], ends[i - skip]
        names = [j for j in U[s] if np.isfinite(px[a, j])]
        return sorted(names, key=lambda j: (-(px[b, j] / px[a, j] - 1), codes[j]))

    signals = [s for s in U if pos[s] >= 12 and s + 1 < len(cal)]
    eq = lambda names: {int(j): 1.0 / len(names) for j in names}
    fifth = lambda r: r[:int(round(len(r) / 5))]
    rules = {"MAIN 12-1 top fifth": lambda s: fifth(ranked(s, 12, 1)),
             "6-1 top fifth": lambda s: fifth(ranked(s, 6, 1)),
             "12-0 top fifth": lambda s: fifth(ranked(s, 12, 0)),
             "12-1 top 10": lambda s: ranked(s, 12, 1)[:10],
             "12-1 bottom fifth": lambda s: ranked(s, 12, 1)[-int(round(len(ranked(s, 12, 1)) / 5)):]}
    rows, monthly = [], None
    for cost, sides in COSTS.items():
        full, _ = simulate(P, {s: eq(U[s]) for s in signals}, sides=sides, **MAIN)
        for name, pick in rules.items():
            a, _ = simulate(P, {s: eq(pick(s)) for s in signals}, sides=sides, **MAIN)
            x = (a["ret"] - full["ret"]).to_numpy()
            m, se, t = nw_t(x)
            half, k = len(x) // 2, int(round(0.05 * len(x)))
            lo, hi = block_ci(x)
            rows.append({"rule": name, "cost": cost, "months": len(x), "excess_pm": m, "nw_t": t, "nw_lo": m - 1.96 * se,
                         "nw_hi": m + 1.96 * se, "boot_lo": lo, "boot_hi": hi, "first_half": x[:half].mean(),
                         "second_half": x[half:].mean(), "without_best5pct": np.sort(x)[:-k].mean(),
                         "since_2023": x[a.index >= "2023-01-01"].mean(),
                         "cagr": np.prod(1 + a["ret"]) ** (12 / len(a)) - 1,
                         "cagr_universe": np.prod(1 + full["ret"]) ** (12 / len(full)) - 1,
                         "sharpe": sharpe(a["ret"]), "sharpe_universe": sharpe(full["ret"]),
                         "maxdd": max_drawdown(a["ret"]), "maxdd_universe": max_drawdown(full["ret"]),
                         "turnover_pm": a["turnover"].iloc[1:].mean() / 2})
            if name.startswith("MAIN") and cost == "15.4bp":
                monthly = a[["end"]].assign(basket=a["ret"], universe=full["ret"], excess=a["ret"] - full["ret"])
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "variants.csv", index=False, float_format="%.6f")
    monthly.to_csv(OUT / "monthly_returns.csv", float_format="%.6f", index_label="trade")
    yr = monthly.groupby(monthly.index.year).apply(lambda g: pd.Series(
        {"months": len(g), "basket": np.prod(1 + g.basket) - 1, "universe": np.prod(1 + g.universe) - 1,
         "excess_pm": g.excess.mean()}))
    yr.to_csv(OUT / "by_year.csv", float_format="%.6f", index_label="year")
    p, p40 = df.iloc[0], df[(df.cost == "40bp") & df.rule.str.startswith("MAIN")].iloc[0]
    gates = {"1_excess_t_ge_2": bool(p.excess_pm > 0 and p.nw_t >= 2),
             "2_both_halves_positive": bool(p.first_half > 0 and p.second_half > 0),
             "3_positive_at_40bp": bool(p40.excess_pm > 0), "4_positive_without_best5pct": bool(p.without_best5pct > 0)}
    out = {"verdict": "PASS" if all(gates.values()) else "KILL", "gates": gates,
           "first_signal": str(cal[signals[0]].date()), "last_period_end": str(monthly["end"].iloc[-1].date()),
           "eligible_median": float(np.median([len(U[s]) for s in signals])), "codes": len(codes)}
    (OUT / "verdict.json").write_text(json.dumps(out, indent=1))
    print(df[["rule", "cost", "months", "excess_pm", "nw_t", "first_half", "second_half", "without_best5pct",
              "since_2023", "cagr", "cagr_universe", "maxdd", "maxdd_universe"]].to_string(index=False))
    print(yr.to_string())
    print(json.dumps(out))


if __name__ == "__main__":
    main()
