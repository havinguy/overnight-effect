"""POST HOC (written after the verdict was known; explains it, cannot change it). Basket vs equal weight by market direction."""
import json
import numpy as np
import pandas as pd
from common import ROOT
from engine import nw_t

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
    out["sharpe_minus_vnindex_boot_ci95"] = np.percentile(sr(m["basket"].to_numpy()) - sr(m["index"].to_numpy()), [2.5, 97.5]).tolist()
    (ROOT / "results" / "posthoc.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
