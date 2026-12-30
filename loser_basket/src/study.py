"""Eligibility and cohorts exactly as in RULES.md. A signal at month-end s uses rows <= s only."""
import numpy as np
import pandas as pd
from engine import FLOOR, month_ends


def eligibility(P, s):
    """(eligible indices, median traded value, raw price) at month-end row s."""
    cal, codes, meta = P["cal"], P["codes"], P["meta"]
    day, el, value, raw = cal[s], [], {}, {}
    if s < 252:
        return np.array([], int), value, raw
    c60, v60 = P["c"][s - 59:s + 1], P["v"][s - 59:s + 1]
    traded = (v60 > 0).sum(0)
    for j, code in enumerate(codes):
        m = meta[code]
        if not (m["first"] <= day <= m["last"]) or traded[j] < 40 or m["first_price"] > cal[s - 251]:
            continue
        k = None
        for d, val in m["k"]:
            if d > day:
                break
            k = val
        if k is None:
            continue
        med = np.median(np.nan_to_num(c60[:, j]) * v60[:, j]) * k
        if med < FLOOR:
            continue
        col = P["c"][s - 59:s + 1, j]
        el.append(j)
        value[j], raw[j] = med, col[~np.isnan(col)][-1] * k
    return np.array(el, int), value, raw


class Study:
    def __init__(self, P):
        self.P = P
        self.ends = month_ends(P["cal"])
        self.filled = pd.DataFrame(P["c"]).ffill().to_numpy()
        self.E = {s: eligibility(P, s) for s in self.ends if P["cal"][s] >= pd.Timestamp("2012-01-01")}

    def cohort(self, s, n=10, skip=1, months=1, universe=None):
        """n worst eligible stocks over the `months` months ending `skip` months before s."""
        i = self.ends.index(s)
        a, b = self.ends[i - skip - months], self.ends[i - skip]
        el, value, _ = self.E[s]
        if universe is not None:
            el = universe[s]
        traded = (self.P["v"][a + 1:b + 1] > 0).sum(0)
        rows = [(self.filled[b, j] / self.filled[a, j] - 1, -value[j], self.P["codes"][j], int(j)) for j in el
                if traded[j] >= 10 * months and np.isfinite(self.filled[a, j])]
        return [r[3] for r in sorted(rows)[:n]]

    def signals(self, first):
        T = len(self.P["cal"])
        return [s for s in self.ends if s >= first and s + 1 < T]

    def first_signal(self, hold=2, n=10, skip=1, months=1, universe=None):
        for i, s in enumerate(self.ends):
            prior = self.ends[i - hold + 1:i + 1]
            if len(prior) == hold and all(p in self.E and len(self.cohort(p, n, skip, months, universe)) == n for p in prior):
                return s
        raise SystemExit("no month with enough eligible stocks")

    def targets(self, signals, cohorts, hold=2):
        """cohorts: {s: list}. Each live cohort gets 1/hold, equal weight inside."""
        out = {}
        for s in signals:
            i = self.ends.index(s)
            w = {}
            for p in self.ends[i - hold + 1:i + 1]:
                for j in cohorts[p]:
                    w[j] = w.get(j, 0.0) + 1.0 / hold / len(cohorts[p])
            out[s] = w
        return out

    def equal_weight(self, signals, universe=None):
        out = {}
        for s in signals:
            el = self.E[s][0] if universe is None else universe[s]
            out[s] = {int(j): 1.0 / len(el) for j in el}
        return out
