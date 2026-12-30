"""POST HOC, after the PASS; cannot change the verdict. Is the alpha an artefact of bad price moves, stale
prices or thin names? Writes ../results/posthoc.csv."""
from pathlib import Path

import numpy as np
import pandas as pd

from engine import month_ends, simulate
from panel import load, universe
from run import COSTS, MAIN, alpha

OUT = Path(__file__).resolve().parent.parent / "results"


def lagged_alpha(y, x):
    """Intercept with the universe return and its one-month lag (catches stale pricing)."""
    y, x = np.asarray(y, float)[1:], np.asarray(x, float)
    X = np.column_stack([np.ones(len(y)), x[1:], x[:-1]])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    g = X * (y - X @ b)[:, None]
    lag = int(np.floor(4 * (len(y) / 100) ** (2 / 9)))
    S = g.T @ g
    for L in range(1, lag + 1):
        G = g[L:].T @ g[:-L]
        S += (1 - L / (lag + 1)) * (G + G.T)
    bread = np.linalg.inv(X.T @ X)
    return b[0], b[0] / np.sqrt((bread @ S @ bread)[0, 0]), b[1] + b[2]


def run(P, U, clip=False, min_value=None):
    cal, codes, V = P["cal"], P["codes"], P["v"]
    C = P["c"]
    if clip:                                        # rebuild prices with every traded-day move held within +/-7%
        px = pd.DataFrame(C).ffill().to_numpy()
        with np.errstate(all="ignore"):
            r = np.vstack([np.zeros(C.shape[1]), C[1:] / px[:-1] - 1])
        r = np.clip(np.nan_to_num(r), -0.07, 0.07)
        first = pd.DataFrame(C).bfill().to_numpy()[0]
        new = first * np.cumprod(1 + r, axis=0)
        k = np.where(np.isnan(C), np.nan, new / C)
        P = {**P, "c": np.where(np.isnan(C), np.nan, new), "h": P["h"] * k, "l": P["l"] * k, "o": P["o"] * k}
        C = P["c"]
    px = pd.DataFrame(C).ffill().to_numpy()
    with np.errstate(all="ignore"):
        ret = np.vstack([np.full(C.shape[1], np.nan), C[1:] / px[:-1] - 1])
    ret = np.where(V > 0, ret, np.nan)
    if min_value:                                   # keep names whose median traded value clears min_value
        U2 = {}
        for s, el in U.items():
            keep = []
            for j in el:
                k = [v for d, v in P["meta"][codes[j]]["k"] if d <= cal[s]][-1]
                if np.median(np.nan_to_num(P["c"][s - 59:s + 1, j]) * V[s - 59:s + 1, j]) * k >= min_value:
                    keep.append(j)
            if len(keep) >= 20:
                U2[s] = keep
        U = U2
    basket = {}
    for s in U:
        if s + 1 >= len(cal):
            continue
        w = ret[s - 251:s + 1]
        vol = sorted((w[np.isfinite(w[:, j]), j].std(ddof=1), codes[j], j) for j in U[s] if np.isfinite(w[:, j]).sum() >= 200)
        if len(vol) >= 20:
            names = [j for _, _, j in vol[:int(round(len(vol) / 5))]]
            basket[s] = {int(j): 1.0 / len(names) for j in names}
    a, _ = simulate(P, basket, sides=COSTS["15.4bp"], **MAIN)
    f, _ = simulate(P, {s: {int(j): 1.0 / len(U[s]) for j in U[s]} for s in basket}, sides=COSTS["15.4bp"], **MAIN)
    y, x = a["ret"].to_numpy(), f["ret"].to_numpy()
    al, se, t, beta = alpha(y, x)
    la, lt, lb = lagged_alpha(y, x)
    return {"months": len(y), "alpha_pm": al, "t": t, "beta": beta, "alpha_with_lag": la, "t_with_lag": lt, "beta_sum": lb,
            "cagr": np.prod(1 + y) ** (12 / len(y)) - 1, "cagr_universe": np.prod(1 + x) ** (12 / len(x)) - 1}


def main():
    P = load()
    U = universe(P)
    rows = [{"check": name, **run(P, U, **kw)} for name, kw in (
        ("as registered", {}), ("daily moves clipped to +/-7%", {"clip": True}),
        ("median value >= 10bn only", {"min_value": 1e10}))]
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "posthoc.csv", index=False, float_format="%.6f")
    print(df.T.to_string())


if __name__ == "__main__":
    main()
