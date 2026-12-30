"""ADDED AFTER RESULTS: the look-ahead review's findings as reruns. Information only; the registered numbers are unchanged."""
import json
import numpy as np
import pandas as pd
from common import ROOT, DATA as S_DATA
from panel import load
from engine import simulate, sharpe
from study import Study
from run import stats_of, MAIN

if __name__ == "__main__":
    P = load()
    codes = P["codes"]

    def run(S, uni=None):
        bench = S.E if uni is None else uni
        a, _ = simulate(P, S.targets(lambda s: S.basket(s, universe=uni)), **MAIN)
        b, _ = simulate(P, S.targets(lambda s: bench[s]), **MAIN)
        return a, b

    def row(a, b):
        x = (a["ret"] - b["ret"]).to_numpy()
        return {**stats_of(x), "sharpe": sharpe(a["ret"]), "sharpe_index": sharpe(a["index"])}

    out = {}
    S = Study(P)
    a, b = run(S)
    keep = ~((a.index >= "2016-06-01") & (a.index < "2017-06-01"))
    out["without holding year 2016-17 (2014 accounts used)"] = row(a[keep], b[keep])
    april = {codes.index(c) for c in ("CMG", "TCH", "ITD") if c in codes}
    out["CMG, TCH, ITD removed (possible April-March year-ends)"] = row(*run(S, {s: [j for j in S.E[s] if j not in april] for s in S.E}))
    # KBC's 2020 paid-in capital in CafeF's annual file is about 80 times too small; use the quarterly figure
    j = codes.index("KBC")
    quarterly = {(x["year"], x["q"]): x["cap"] for x in json.load(open(S_DATA / "cdkt" / "KBC.json"))}
    for acc in S.acc[j]:
        if acc["year"] == 2020:
            acc["shares"] = quarterly[(2020, 4)] / 10_000
    for s in S.E:
        if j in S.bm[s]:
            from value import book_to_market
            S.bm[s][j] = book_to_market(P, j, s, S.acc)[0]
    out["KBC 2020 share count corrected"] = row(*run(S))
    (ROOT / "results" / "sensitivity.json").write_text(json.dumps(out, indent=1, default=float))
    for k, v in out.items():
        print(k, {x: round(float(v[x]), 5) for x in ("excess_pm", "nw_t", "first_half", "second_half", "without_best12", "sharpe", "sharpe_index")})
