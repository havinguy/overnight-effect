"""Edge 21: low volatility, as in ../RULES.md. Writes ../results/."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from engine import max_drawdown, month_ends, nw_t, sharpe, simulate
from panel import load, universe

OUT = Path(__file__).resolve().parent.parent / "results"
MAIN = dict(buy_delay=2, settle=True)
COSTS = {"15.4bp": (0.00027, 0.00127), "40bp": (0.002, 0.002)}


def alpha(y, x):
    """OLS y = a + b x with a Newey-West standard error for a."""
    y, x = np.asarray(y, float), np.asarray(x, float)
    T = len(y)
    X = np.column_stack([np.ones(T), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    g = X * (y - X @ b)[:, None]
    lag = int(np.floor(4 * (T / 100) ** (2 / 9)))
    S = g.T @ g
    for L in range(1, lag + 1):
        G = g[L:].T @ g[:-L]
        S += (1 - L / (lag + 1)) * (G + G.T)
    bread = np.linalg.inv(X.T @ X)
    se = np.sqrt((bread @ S @ bread)[0, 0])
    return b[0], se, b[0] / se, b[1]


def audit_row(P):
    """MAIN rule, main costs, on a given panel."""
    U = universe(P)
    cal, codes, V = P["cal"], P["codes"], P["v"]
    px = pd.DataFrame(P["c"]).ffill().to_numpy()
    with np.errstate(all="ignore"):
        ret = np.vstack([np.full(px.shape[1], np.nan), P["c"][1:] / px[:-1] - 1])
    ret = np.where(V > 0, ret, np.nan)
    basket = {}
    for s in U:
        if s < 252 or s + 1 >= len(cal):
            continue
        w = ret[s - 251:s + 1]
        vol = sorted((w[np.isfinite(w[:, j]), j].std(ddof=1), codes[j], j) for j in U[s] if np.isfinite(w[:, j]).sum() >= 200)
        if len(vol) >= 20:
            names = [j for _, _, j in vol[:int(round(len(vol) / 5))]]
            basket[s] = {int(j): 1.0 / len(names) for j in names}
    a, _ = simulate(P, basket, sides=COSTS["15.4bp"], **MAIN)
    f, _ = simulate(P, {s: {int(j): 1.0 / len(U[s]) for j in U[s]} for s in basket}, sides=COSTS["15.4bp"], **MAIN)
    y, x = a["ret"].to_numpy(), f["ret"].to_numpy()
    al, _, t, beta = alpha(y, x)
    half = len(y) // 2
    return {"alpha_pm": al, "t": t, "beta": beta, "first_half": alpha(y[:half], x[:half])[0],
            "second_half": alpha(y[half:], x[half:])[0]}


def main():
    OUT.mkdir(exist_ok=True)
    P = load()
    U = universe(P)
    codes, cal = P["codes"], P["cal"]
    C, V = P["c"], P["v"]
    px = pd.DataFrame(C).ffill().to_numpy()
    with np.errstate(all="ignore"):
        ret = np.vstack([np.full(C.shape[1], np.nan), C[1:] / px[:-1] - 1])
    ret = np.where(V > 0, ret, np.nan)                        # only sessions the stock traded
    mkt = np.concatenate([[np.nan], P["index"][1:] / P["index"][:-1] - 1])

    def measure(s, kind):
        w, m = ret[s - 251:s + 1], mkt[s - 251:s + 1]
        out = []
        for j in U[s]:
            ok = np.isfinite(w[:, j])
            if ok.sum() < 200:
                continue
            r = w[ok, j]
            v = r.std(ddof=1) if kind == "vol" else np.cov(r, m[ok])[0, 1] / np.var(m[ok], ddof=1)
            out.append((v, codes[j], j))
        return [j for _, _, j in sorted(out)]

    signals = [s for s in U if s >= 252 and s + 1 < len(cal)]
    ranked = {kind: {s: measure(s, kind) for s in signals} for kind in ("vol", "beta")}
    signals = [s for s in signals if len(ranked["vol"][s]) >= 20]
    eq = lambda names: {int(j): 1.0 / len(names) for j in names}
    rules = {"MAIN low volatility": "vol", "low beta": "beta"}
    rows, monthly = [], None
    for cost, sides in COSTS.items():
        full, _ = simulate(P, {s: eq(U[s]) for s in signals}, sides=sides, **MAIN)
        for name, kind in rules.items():
            a, _ = simulate(P, {s: eq(ranked[kind][s][:int(round(len(ranked[kind][s]) / 5))]) for s in signals},
                            sides=sides, **MAIN)
            y, x = a["ret"].to_numpy(), full["ret"].to_numpy()
            d = y - x
            al, se, t, beta = alpha(y, x)
            half, k = len(y) // 2, int(round(0.05 * len(y)))
            keep = np.sort(np.argsort(d, kind="stable")[:-k])
            rf = 0.04 / 12
            since = a.index >= "2023-01-01"
            rows.append({"rule": name, "cost": cost, "months": len(y), "alpha_pm": al, "nw_t": t, "beta": beta,
                         "alpha_first_half": alpha(y[:half], x[:half])[0], "alpha_second_half": alpha(y[half:], x[half:])[0],
                         "alpha_without_top5pct": alpha(y[keep], x[keep])[0], "alpha_rf4": alpha(y - rf, x - rf)[0],
                         "alpha_rf4_t": alpha(y - rf, x - rf)[2], "alpha_since_2023": alpha(y[since], x[since])[0],
                         "raw_excess_pm": d.mean(), "raw_excess_t": nw_t(d)[2],
                         "cagr": np.prod(1 + y) ** (12 / len(y)) - 1, "cagr_universe": np.prod(1 + x) ** (12 / len(x)) - 1,
                         "sharpe": sharpe(y), "sharpe_universe": sharpe(x),
                         "maxdd": max_drawdown(y), "maxdd_universe": max_drawdown(x),
                         "turnover_pm": a["turnover"].iloc[1:].mean() / 2})
            if name.startswith("MAIN") and cost == "15.4bp":
                monthly = a[["end"]].assign(basket=a["ret"], universe=full["ret"], excess=a["ret"] - full["ret"])
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "variants.csv", index=False, float_format="%.6f")
    monthly.to_csv(OUT / "monthly_returns.csv", float_format="%.6f", index_label="trade")
    beta_main = float(df.iloc[0].beta)
    yr = monthly.groupby(monthly.index.year).apply(lambda g: pd.Series(
        {"months": len(g), "basket": np.prod(1 + g.basket) - 1, "universe": np.prod(1 + g.universe) - 1,
         "alpha_pm_full_sample_beta": (g.basket - beta_main * g.universe).mean(), "excess_pm": g.excess.mean()}))
    yr.to_csv(OUT / "by_year.csv", float_format="%.6f", index_label="year")
    p, p40 = df.iloc[0], df[(df.cost == "40bp") & df.rule.str.startswith("MAIN")].iloc[0]
    gates = {"1_alpha_t_ge_2": bool(p.alpha_pm > 0 and p.nw_t >= 2),
             "2_both_halves_positive": bool(p.alpha_first_half > 0 and p.alpha_second_half > 0),
             "3_positive_at_40bp": bool(p40.alpha_pm > 0),
             "4_positive_without_top5pct": bool(p.alpha_without_top5pct > 0)}
    out = {"verdict": "PASS" if all(gates.values()) else "KILL", "gates": gates,
           "first_signal": str(cal[signals[0]].date()), "last_period_end": str(monthly["end"].iloc[-1].date()),
           "eligible_median": float(np.median([len(U[s]) for s in signals])), "codes": len(codes)}
    (OUT / "verdict.json").write_text(json.dumps(out, indent=1))
    print(df.T.to_string())
    print(yr.to_string())
    print(json.dumps(out))


if __name__ == "__main__":
    main()
