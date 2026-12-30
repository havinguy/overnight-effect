"""POST HOC (after the verdict). No engine, no costs: plain month-end closes. Mean return of the 10 losers and 10 winners of
month F in month F+h, minus the eligible average. A check on the engine's sign and on the paper's loser-minus-winner table."""
import json
import numpy as np
import pandas as pd
from common import ROOT
from engine import nw_t
from panel import load
from study import Study

if __name__ == "__main__":
    P = load()
    S = Study(P)
    px, ends = S.filled, S.ends
    first = ends.index(S.first_signal()) - 1
    rows = []
    for i in range(first, len(ends) - 6):
        f = ends[i]
        el = S.E[f][0]
        a, b = ends[i - 1], ends[i]
        traded = (P["v"][a + 1:b + 1] > 0).sum(0)
        el = [j for j in el if traded[j] >= 10 and np.isfinite(px[a, j])]
        order = sorted(el, key=lambda j: px[b, j] / px[a, j])
        lose, win = order[:10], order[-10:]
        for h in range(1, 7):
            r = px[ends[i + h]] / px[ends[i + h - 1]] - 1
            base = np.nanmean(r[el])
            rows.append((h, np.nanmean(r[lose]) - base, np.nanmean(r[win]) - base))
    d = pd.DataFrame(rows, columns=["h", "losers", "winners"])
    out = {}
    for h, g in d.groupby("h"):
        out[f"month_{h}"] = {"months": len(g), "losers_minus_eligible": float(g["losers"].mean()), "losers_t": float(nw_t(g["losers"])[2]),
                             "winners_minus_eligible": float(g["winners"].mean()),
                             "losers_minus_winners": float((g["losers"] - g["winners"]).mean()),
                             "losers_minus_winners_t": float(nw_t(g["losers"] - g["winners"])[2])}
    (ROOT / "results" / "posthoc_by_month.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, {a: round(b, 4) for a, b in v.items()})

    # 2. price errors: HOSE moves are capped at +/-7%, so a one-day adjusted move beyond 12% is a new listing day or bad data
    daily = np.vstack([np.full(px.shape[1], np.nan), px[1:] / px[:-1] - 1])
    n = bad_form = bad_hold = 0
    clean = {2: [], 3: []}
    for i in range(first, len(ends) - 6):
        f, a = ends[i], ends[i - 1]
        el = [j for j in S.E[f][0] if (P["v"][a + 1:f + 1, j] > 0).sum() >= 10 and np.isfinite(px[a, j])]
        lose = sorted(el, key=lambda j: px[f, j] / px[a, j])[:10]
        for j in lose:
            n += 1
            bad_form += bool((np.abs(daily[a + 1:f + 1, j]) > 0.12).any())
            bad_hold += bool((np.abs(daily[ends[i + 1] + 1:ends[i + 3] + 1, j]) > 0.12).any())
        for h in (2, 3):
            x, y = ends[i + h - 1], ends[i + h]
            r = px[y] / px[x] - 1
            ok = [j for j in lose if not (np.abs(daily[a + 1:y + 1, j]) > 0.12).any()]
            clean[h].append(np.nanmean(r[ok]) - np.nanmean(r[el]))
    extra = {"loser_picks": n, "with_move_beyond_12pct_in_ranking_month": bad_form, "in_months_2_3": bad_hold,
             "losers_minus_eligible_without_them": {f"month_{h}": [float(np.mean(v)), float(nw_t(v)[2])] for h, v in clean.items()}}

    # 3. nearer the paper: every HOSE stock that traded 10+ days (no liquidity floor or history rule), data to 2021-06
    res = {h: [] for h in (1, 2, 3)}
    for i in range(1, len(ends) - 3):
        a, f = ends[i - 1], ends[i]
        if not (pd.Timestamp("2010-02-01") <= P["cal"][f] and P["cal"][ends[i + 3]] <= pd.Timestamp("2021-06-30")):
            continue
        day = P["cal"][f]
        el = [j for j, c in enumerate(P["codes"]) if P["meta"][c]["first"] <= day <= P["meta"][c]["last"]
              and (P["v"][a + 1:f + 1, j] > 0).sum() >= 10 and np.isfinite(px[a, j])]
        order = sorted(el, key=lambda j: px[f, j] / px[a, j])
        for h in res:
            r = px[ends[i + h]] / px[ends[i + h - 1]] - 1
            res[h].append(np.nanmean(r[order[:10]]) - np.nanmean(r[order[-10:]]))
    extra["no_floor_2010_to_2021_losers_minus_winners"] = {f"month_{h}": [len(v), float(np.mean(v)), float(nw_t(v)[2])] for h, v in res.items()}
    (ROOT / "results" / "posthoc_checks.json").write_text(json.dumps(extra, indent=1))
    print(json.dumps(extra, indent=1))
