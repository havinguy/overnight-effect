"""Universe, sample start and baskets exactly as in RULES.md. A signal at row s uses nothing public after cal[s]."""
import numpy as np
import pandas as pd
from engine import FLOOR, month_ends
from fundamentals import score
from panel import capital_rows
from common import DATA


def liquid(P, s):
    """Rules 1-3: (indices, median traded value, raw price)."""
    cal, codes, meta = P["cal"], P["codes"], P["meta"]
    day, el, value, raw = cal[s], [], {}, {}
    if s < 252:
        return el, value, raw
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
        el.append(j)
        value[j], raw[j] = med, c60[:, j][~np.isnan(c60[:, j])][-1] * k
    return el, value, raw


class Study:
    def __init__(self, P, bridge=False, blank_is_missing=False, rebal_years=None):
        """bridge: ADDED AFTER RESULTS, not in RULES.md: keep earlier good years and hold through unscorable Mays."""
        self.P = P
        self.ends = month_ends(P["cal"])
        self.acc, self.offset = {}, {}
        for j, c in enumerate(P["codes"]):
            self.acc[j], self.offset[c] = score(c, blank_is_missing=blank_is_missing)
        mays = [s for s in self.ends if P["cal"][s].month == 5]
        L = {s: liquid(P, s) for s in mays}
        self.coverage = {s: (np.mean([self.account(j, s) is not None for j in L[s][0]]) if L[s][0] else 0.0) for s in mays}
        self.n_liquid = {s: len(L[s][0]) for s in mays}
        bad = [s for s in mays if self.coverage[s] < 0.90]
        T = len(P["cal"])
        if bridge:
            good = [s for s in mays if self.coverage[s] >= 0.90 and s + 3 < T]
            self.rebal = good
        else:
            self.rebal = [s for s in mays if (not bad or s > max(bad)) and s + 3 < T]
        if rebal_years:
            self.rebal = [s for s in mays if P["cal"][s].year in rebal_years]
        if not self.rebal:
            raise SystemExit("coverage never reaches 90%")
        self.E, self.value, self.raw = {}, {}, {}
        for s in self.rebal:
            el, value, raw = L[s]
            self.E[s] = [j for j in el if self.account(j, s) is not None]
            self.value[s], self.raw[s] = value, raw
        self.signals = [s for s in self.ends if s >= self.rebal[0] and s + 1 < T]

    def account(self, j, s):
        """Latest financial year public on or before cal[s], period end within 24 months; else None."""
        day, best = self.P["cal"][s], None
        for a in self.acc[j]:
            if a["public"] <= day and a["end"] > day - pd.DateOffset(months=24) and (best is None or a["end"] > best["end"]):
                best = a
        return best

    def basket(self, s, n=20, universe=None, keep=None):
        el = self.E[s] if universe is None else universe[s]
        rows = [(-self.account(j, s)["f"], -self.account(j, s)["cfo_ta"], self.P["codes"][j], j) for j in el
                if keep is None or keep(self.account(j, s)["f"])]
        rows = sorted(rows)
        return [r[3] for r in (rows if n is None else rows[:n])]

    def market_cap(self, j, s):
        day, sh = self.P["cal"][s], None
        for end, pub, n in capital_rows(self.P["codes"][j], DATA):
            if pub <= day and (day - end).days <= 450:
                sh = n
        return None if sh is None else sh * self.raw[s][j]

    def targets(self, pick):
        """{month-end: weights on the May rebalance, else None (hold)}."""
        out = {}
        for s in self.signals:
            if s in self.E:
                names = pick(s)
                out[s] = {int(j): 1.0 / len(names) for j in names} if names else {}
            else:
                out[s] = None
        return out
