"""His size without the account shrinking: at each rebalance, give a fresh VND 50m and count target stocks that get >= 1 lot."""
import json
import numpy as np
from common import ROOT
from panel import load
from study import Study

if __name__ == "__main__":
    P = load()
    S = Study(P)
    sig = S.signals(S.first_signal())
    coh = {s: S.cohort(s) for s in S.ends[S.ends.index(sig[0]) - 1:S.ends.index(sig[-1]) + 1]}
    n, t = [], []
    for s, w in S.targets(sig, coh).items():
        ok = 0
        for j, weight in w.items():
            k = [v for d, v in P["meta"][P["codes"][j]]["k"] if d <= P["cal"][s]]
            price = S.filled[s + 1, j] * k[-1]
            ok += weight * 50e6 >= price * 100
        n.append(ok); t.append(len(w))
    n, t = np.array(n), np.array(t)
    out = {"months": len(n), "targets_median": float(np.median(t)), "affordable_median": float(np.median(n)),
           "affordable_min": int(n.min()), "affordable_max": int(n.max()), "share_affordable": float(n.sum() / t.sum()),
           "affordable_median_last_36_months": float(np.median(n[-36:]))}
    (ROOT / "results" / "fresh_size.json").write_text(json.dumps(out, indent=1))
    print(out)
