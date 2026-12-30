"""ADDED 2026-12-30 AFTER RESULTS. RULES.md requires CFO(t) to exist, but CafeF writes missing cash-flow statements as
zeros. Treating those zeros as missing: coverage by May, and the test forced onto the same eight years as the main run."""
import json
import numpy as np
from common import ROOT
from panel import load
from engine import simulate, sharpe
from study import Study
from run import stats_of, MAIN

if __name__ == "__main__":
    P = load()
    S = Study(P, blank_is_missing=True, rebal_years=range(2019, 2027))
    cov = {P["cal"][s].year: round(float(v), 3) for s, v in S.coverage.items() if S.n_liquid[s]}
    a, _ = simulate(P, S.targets(lambda s: S.basket(s)), **MAIN)
    b, _ = simulate(P, S.targets(lambda s: S.E[s]), **MAIN)
    x = (a["ret"] - b["ret"]).to_numpy()
    r = {"coverage_by_may": cov, "mays_at_or_above_90pct": [y for y, v in cov.items() if v >= 0.9], **stats_of(x),
         "sharpe": sharpe(a["ret"]), "sharpe_index": sharpe(a["index"])}
    (ROOT / "results" / "blank_cashflow.json").write_text(json.dumps(r, indent=1, default=float))
    print(json.dumps(r, default=float))
