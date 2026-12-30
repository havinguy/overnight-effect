"""ADDED 2026-12-30 AFTER THE RESULTS (not in RULES.md). CafeF lacks financial year 2015 for most firms, so May 2017 and
May 2018 cannot be scored and the registered sample starts in 2019. Here the sample starts at the first May with 90%
coverage and the earlier basket is simply held through the unscorable Mays. Information only."""
import json
import numpy as np
from common import ROOT
from panel import load
from engine import simulate, sharpe
from study import Study
from run import stats_of, MAIN

if __name__ == "__main__":
    P = load()
    S = Study(P, bridge=True)
    a, _ = simulate(P, S.targets(lambda s: S.basket(s)), **MAIN)
    b, _ = simulate(P, S.targets(lambda s: S.E[s]), **MAIN)
    x = (a["ret"] - b["ret"]).to_numpy()
    r = {**stats_of(x), "first_signal": str(P["cal"][S.rebal[0]].date()), "rebalance_years": [P["cal"][s].year for s in S.rebal],
         "cagr": float(np.prod(1 + a["ret"]) ** (12 / len(a)) - 1), "cagr_ew": float(np.prod(1 + b["ret"]) ** (12 / len(b)) - 1),
         "sharpe": sharpe(a["ret"]), "sharpe_ew": sharpe(b["ret"]), "sharpe_index": sharpe(a["index"])}
    r["gates"] = {"1_excess_t_ge_2": bool(r["excess_pm"] > 0 and r["nw_t"] >= 2),
                  "2_both_halves_positive": bool(r["first_half"] > 0 and r["second_half"] > 0),
                  "3_sharpe_above_vnindex": bool(r["sharpe"] > r["sharpe_index"]),
                  "4_positive_without_best12": bool(r["without_best12"] > 0)}
    (ROOT / "results" / "longer_sample.json").write_text(json.dumps(r, indent=1, default=float))
    print(json.dumps(r, default=float))
