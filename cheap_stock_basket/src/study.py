"""Sample, eligibility and baskets exactly as in RULES.md."""
import numpy as np
import pandas as pd
from common import DATA
from engine import month_ends
from panel import capital_rows
from value import accounts, liquid, sample, book_to_market


class Study:
    def __init__(self, P):
        self.P = P
        self.ends = month_ends(P["cal"])
        self.acc = {j: accounts(c) for j, c in enumerate(P["codes"])}
        T = len(P["cal"])
        self.E, self.bm, self.coverage = {}, {}, {}
        for s in self.ends:
            if P["cal"][s].month != 5 or s + 3 >= T:
                continue
            el = liquid(P, s)
            bm = {j: v for j, v in ((j, book_to_market(P, j, s, self.acc)[0]) for j in el) if v}
            if not el or (not self.E and len(bm) < 0.8 * len(el)):
                continue
            self.coverage[s] = len(bm) / len(el)
            self.E[s], self.bm[s] = list(bm), bm
        first = min(self.E)
        self.signals = [s for s in self.ends if s >= first and s + 1 < T]

    def size_of(self, s, frac=0.2):
        return int(round(frac * len(self.E[s])))

    def top(self, s, value, n=None, universe=None, frac=0.2):
        el = self.E[s] if universe is None else universe[s]
        el = [j for j in el if value.get(j) is not None]
        n = int(round(frac * len(el))) if n is None else n
        return sorted(el, key=lambda j: (-value[j], self.P["codes"][j]))[:n]

    def basket(self, s, **kw):
        return self.top(s, self.bm[s], **kw)

    def market_cap(self, j, s):
        """Book equity / book-to-market, i.e. the market value used for the ratio."""
        best = max((a for a in self.acc[j] if a["public"] <= self.P["cal"][s]), key=lambda a: a["end"])
        return best["equity"] / self.bm[s][j]

    def literal_bm(self, s):
        """Latest public share count x latest half-year factor (information variant)."""
        P, day, out = self.P, self.P["cal"][s], {}
        for j in self.E[s]:
            sh = None
            for end, pub, n in capital_rows(P["codes"][j], DATA):
                if pub <= day and (day - end).days <= 450:
                    sh = n
            col = P["c"][s - 59:s + 1, j]
            col = col[~np.isnan(col)]
            best = max((a for a in self.acc[j] if a["public"] <= day), key=lambda a: a["end"])
            if sh:
                out[j] = best["equity"] / (sh * sample(P["meta"][P["codes"][j]], day) * col[-1])
        return out

    def earnings_to_price(self, s):
        import json
        from value import ST, layout
        out = {}
        for j in self.E[s]:
            d = json.load(open(ST / f"{self.P['codes'][j]}.json"))
            lay = layout(self.P["codes"][j], d)
            a = max((a for a in self.acc[j] if a["public"] <= self.P["cal"][s]), key=lambda a: a["end"])
            row = d["kqkd"].get(str(a["year"])) or {}
            ni = row.get({"ordinary": "61", "bank": "26", "broker": "201"}[lay]) or row.get({"ordinary": "60", "bank": "21", "broker": "200"}[lay])
            if ni:
                out[j] = ni / self.market_cap(j, s)
        return out

    def targets(self, pick):
        out = {}
        for s in self.signals:
            if s in self.E:
                names = pick(s)
                out[s] = {int(j): 1.0 / len(names) for j in names} if names else {}
            else:
                out[s] = None
        return out
