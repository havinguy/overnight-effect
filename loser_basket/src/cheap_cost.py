"""ADDED 2026-12-30, after the verdict (not in RULES.md): the cheapest retail cost found, 2.7 bp a side plus 0.1% sales tax,
so 2.7 bp on buys and 12.7 bp on sales. Basket and equal weight both pay it. Cannot change the pre-registered 40 bp verdict."""
import json
import numpy as np
import pandas as pd
from common import ROOT
from panel import load
from engine import simulate, sharpe
from study import Study
from run import stats_of

SIDES = (0.00027, 0.00127)

if __name__ == "__main__":
    P = load()
    S = Study(P)
    sig = S.signals(S.first_signal())
    need = S.ends[S.ends.index(sig[0]) - 1:S.ends.index(sig[-1]) + 1]
    tg = S.targets(sig, {s: S.cohort(s) for s in need})
    out = {}
    for name, kw in (("15.4bp", {}), ("15.4bp, buys 2 sessions after sales (no cash advance)", {"buy_delay": 2})):
        a, _ = simulate(P, tg, sides=SIDES, **kw)
        b, _ = simulate(P, S.equal_weight(sig), sides=SIDES, **kw)
        x = (a["ret"] - b["ret"]).to_numpy()
        r = {**stats_of(x), "cagr": float(np.prod(1 + a["ret"]) ** (12 / len(a)) - 1),
             "cagr_ew": float(np.prod(1 + b["ret"]) ** (12 / len(b)) - 1), "sharpe": sharpe(a["ret"]),
             "sharpe_index": sharpe(a["index"])}
        r["gates"] = {"1_excess_t_ge_2": bool(r["excess_pm"] > 0 and r["nw_t"] >= 2),
                      "2_both_halves_positive": bool(r["first_half"] > 0 and r["second_half"] > 0),
                      "3_sharpe_above_vnindex": bool(r["sharpe"] > r["sharpe_index"]),
                      "4_positive_without_best12": bool(r["without_best12"] > 0)}
        out[name] = r
        print(name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    (ROOT / "results" / "cheap_cost.json").write_text(json.dumps(out, indent=1, default=float))
