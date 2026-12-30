"""ADDED AFTER RESULTS, information only: how much of the shortfall is the wait for sale money (buys 2 sessions late)."""
import json
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from common import ROOT
from engine import simulate, nw_t
from panel import load
from run import build, predict, top_fifth, MAIN

if __name__ == "__main__":
    P = load()
    D = build(P)
    preds = predict(P, D, lambda: HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=15,
                                                              min_samples_leaf=200, random_state=0))
    tg = top_fifth(P, D, preds)
    ew = {s: {int(j): 1.0 / len(D[s][0]) for j in D[s][0]} for s in preds}
    out = {}
    for name, sides in (("same-day reuse, 15.4bp, advance not charged", MAIN), ("same-day reuse, no cost", (0.0, 0.0))):
        a = simulate(P, tg, sides=sides, buy_delay=0)[0]
        b = simulate(P, ew, sides=sides, buy_delay=0)[0]
        x = (a["ret"] - b["ret"]).to_numpy()
        out[name] = {"excess_pw": float(x.mean()), "nw_t": float(nw_t(x)[2]), "first_half": float(x[:len(x) // 2].mean()),
                     "second_half": float(x[len(x) // 2:].mean())}
    for name, sides in (("advance charged 12.5% a year, 15.4bp", MAIN), ("advance charged 12.5% a year, 40bp", (0.002, 0.002))):
        a = simulate(P, tg, sides=sides, buy_delay=0, advance_rate=0.125)[0]
        b = simulate(P, ew, sides=sides, buy_delay=0, advance_rate=0.125)[0]
        x = (a["ret"] - b["ret"]).to_numpy()
        per = len(x) / ((a["end"].iloc[-1] - a.index[0]).days / 365.25)
        out[name] = {"excess_pw": float(x.mean()), "nw_t": float(nw_t(x)[2]), "first_half": float(x[:len(x) // 2].mean()),
                     "second_half": float(x[len(x) // 2:].mean()),
                     "without_best5pct": float(np.sort(x)[:-int(np.ceil(0.05 * len(x)))].mean()),
                     "cagr": float(np.prod(1 + a["ret"]) ** (per / len(x)) - 1), "cagr_universe": float(np.prod(1 + b["ret"]) ** (per / len(x)) - 1)}
    (ROOT / "results" / "diagnostic.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
