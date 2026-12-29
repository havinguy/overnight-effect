"""POST HOC (written after the verdict was known; explains it, cannot change it). Basket vs equal weight by market direction."""
import json
import numpy as np
import pandas as pd
from common import ROOT
from engine import nw_t, simulate, select, eligible, sharpe, max_drawdown
from panel import load
from study import build

def no_writeoff():
    """Sensitivity: the -100% rule also hits share-for-share mergers (mostly in equal weight). Rerun without any write-off."""
    P = load()
    F, signals, _ = build(P)
    el = {s: eligible(F[s]) for s in signals}
    basket = {s: select(F[s], P["codes"], el[s]) for s in signals}
    ew = {s: [int(j) for j in el[s]] for s in signals}
    held_w, stats = simulate(P, ew)
    dead = stats["writeoffs"]
    a, _ = simulate(P, basket, writeoff=False)
    b, _ = simulate(P, ew, writeoff=False)
    x = (a["ret"] - b["ret"]).to_numpy()
    half = len(x) // 2
    return {"ew_writeoff_share_of_final_nav_under_rules": dead, "excess_pm": float(x.mean()), "nw_t": float(nw_t(x)[2]),
            "first_half": float(x[:half].mean()), "second_half": float(x[half:].mean()),
            "without_best12": float(np.sort(x)[:-12].mean()), "sharpe_ew": float(sharpe(b["ret"])),
            "maxdd_ew_under_rules": max_drawdown(held_w["ret"])}


if __name__ == "__main__":
    m = pd.read_csv(ROOT / "results" / "monthly_returns.csv", parse_dates=["trade"])
    beta = float(np.cov(m["basket"], m["ew"])[0, 1] / m["ew"].var())
    up, dn = m[m["ew"] > 0], m[m["ew"] <= 0]
    half = len(m) // 2
    out = {"beta_to_equal_weight": beta, "up_months": len(up), "excess_up_months": float(up["excess"].mean()),
           "down_months": len(dn), "excess_down_months": float(dn["excess"].mean()),
           "second_half_starts": str(m["trade"].iloc[half].date()),
           "first_half_t": float(nw_t(m["excess"][:half])[2]), "second_half_t": float(nw_t(m["excess"][half:])[2]),
           "excess_2022_sum": float(m.loc[m["trade"].dt.year == 2022, "excess"].sum()), "excess_all_sum": float(m["excess"].sum())}
    # paired 6-month block bootstrap of the Sharpe difference, basket minus VN-Index
    rng, T = np.random.default_rng(1), len(m)
    idx = (rng.integers(0, T, size=(10000, T // 6 + 1))[:, :, None] + np.arange(6)) % T
    idx = idx.reshape(10000, -1)[:, :T]
    sr = lambda r: r[idx].mean(1) / r[idx].std(1, ddof=1) * np.sqrt(12)
    basket, index = m["basket"].to_numpy(), m["index"].to_numpy()
    out["sharpe_minus_vnindex_boot_ci95"] = np.percentile(sr(basket) - sr(index), [2.5, 97.5]).tolist()
    out["sharpe_minus_vnindex_plus_2pct_boot_ci95"] = np.percentile(sr(basket) - sr(index + 0.02 / 12), [2.5, 97.5]).tolist()
    e, b = m["ew"].to_numpy()[idx], basket[idx]
    e, b = e - e.mean(1, keepdims=True), b - b.mean(1, keepdims=True)
    out["beta_boot_ci95"] = np.percentile((e * b).sum(1) / (e * e).sum(1), [2.5, 97.5]).tolist()
    for name, x in (("first_half", m["excess"][:half]), ("second_half", m["excess"][half:])):
        mean, se, _ = nw_t(x)
        out[name] = {"months": len(x), "mean": float(mean), "nw_ci95": [float(mean - 1.96 * se), float(mean + 1.96 * se)],
                     "from": str(m["trade"].iloc[x.index[0]].date()), "to": str(m["end"].iloc[x.index[-1]][:10])}
    for name, part in (("first_half", m.iloc[:half]), ("second_half", m.iloc[half:])):
        out[name]["compound_a_year"] = {k: float(np.prod(1 + part[k]) ** (12 / len(part)) - 1) for k in ("basket", "ew", "index")}
    # difference between the halves: regression of the monthly excess on a second-half dummy, Newey-West lag 4
    y = m["excess"].to_numpy()
    X = np.c_[np.ones(len(y)), (np.arange(len(y)) >= half).astype(float)]
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    g = X * (y - X @ b)[:, None]
    S = g.T @ g
    for L in range(1, 5):
        G = g[L:].T @ g[:-L]
        S += (1 - L / 5) * (G + G.T)
    bread = np.linalg.inv(X.T @ X)
    se = float(np.sqrt((bread @ S @ bread)[1, 1]))
    out["second_minus_first"] = {"mean": float(b[1]), "nw_t": float(b[1] / se), "nw_ci95": [float(b[1] - 1.96 * se), float(b[1] + 1.96 * se)]}
    out["basket_vol_over_ew_vol"] = float(m["basket"].std() / m["ew"].std())
    out["no_writeoff"] = no_writeoff()
    (ROOT / "results" / "posthoc.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
