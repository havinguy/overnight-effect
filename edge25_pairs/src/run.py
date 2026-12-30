"""The test in RULES.md. Writes results/."""
import json
import numpy as np
import pandas as pd
from common import ROOT
from engine import FLOOR, month_ends, nw_t, block_ci, sharpe, max_drawdown
from panel import load

OUT = ROOT / "results"
MAIN, STRESS = (0.00027, 0.00127), (0.002, 0.002)


class Market:
    def __init__(self, P):
        self.P, self.cal = P, P["cal"]
        self.C, self.H, self.L, self.V = P["c"], P["h"], P["l"], P["v"]
        self.T = len(self.cal)
        self.px = pd.DataFrame(self.C).ffill().to_numpy()
        with np.errstate(all="ignore"):
            ret = np.vstack([np.full(self.C.shape[1], np.nan), self.C[1:] / self.px[:-1] - 1])
        lim = np.where(self.cal < pd.Timestamp("2013-01-15"), 0.045, 0.065)[:, None]
        self.can_buy = (self.V > 0) & ~((ret >= lim) & (self.C >= self.H * 0.999))
        self.can_sell = (self.V > 0) & ~((ret <= -lim) & (self.C <= self.L * 1.001))
        codes = P["codes"]
        self.lasthose = np.array([self.cal.searchsorted(P["meta"][c]["last"], side="right") - 1 for c in codes])
        self.lasttrade = np.array([np.flatnonzero(self.V[:, j] > 0).max(initial=-1) for j in range(len(codes))])

    def eligible(self, s):
        P, cal = self.P, self.cal
        day, el = cal[s], []
        c60, v60 = self.C[s - 59:s + 1], self.V[s - 59:s + 1]
        traded = (v60 > 0).sum(0)
        for j, c in enumerate(P["codes"]):
            m = P["meta"][c]
            if not (m["first"] <= day <= m["last"]) or traded[j] < 40 or m["first_price"] > cal[s - 251]:
                continue
            k = None
            for d, val in m["k"]:
                if d > day:
                    break
                k = val
            if k is not None and np.median(np.nan_to_num(c60[:, j]) * v60[:, j]) * k >= FLOOR:
                el.append(j)
        return el

    def pairs(self, s, n):
        """n closest pairs by sum of squared differences of log prices started at zero, each stock once."""
        el = self.eligible(s)
        X = np.log(self.px[s - 251:s + 1][:, el])
        el = [j for j, ok in zip(el, np.isfinite(X).all(0)) if ok]
        X = np.log(self.px[s - 251:s + 1][:, el])
        base = X[0]
        X = X - base
        G = X.T @ X
        d = np.diag(G)[:, None] + np.diag(G)[None, :] - 2 * G
        iu = np.triu_indices(len(el), 1)
        order = np.argsort(d[iu], kind="stable")
        used, out = set(), []
        for k in order:
            a, b = int(iu[0][k]), int(iu[1][k])
            if a in used or b in used:
                continue
            used |= {a, b}
            out.append({"a": el[a], "b": el[b], "za": float(base[a]), "zb": float(base[b]),
                        "sigma": float(np.std(X[:, a] - X[:, b], ddof=1))})
            if len(out) == n:
                break
        return out


def simulate(M, books, sides, trigger=2.0, tilt=True):
    """books: {formation row: pairs}. tilt=False is the benchmark (50/50, reset monthly). Returns daily NAV."""
    buy_c, sell_c = sides
    px, T = M.px, M.T
    forms = sorted(books)
    start = forms[0] + 1
    month_trade = {s + 1 for s in month_ends(M.cal) if s + 1 < T}
    nav = np.full(T, np.nan)
    traded = [0.0, 0.0]
    sleeves, old, cash_free, switches, closed = [], [], 1.0, 0, 0
    for t in range(start, T):
        # new book: queue the old sleeves for sale; open the new ones with the money as it settles
        if t - 1 in books:
            for sl in sleeves:
                sl["want"], sl["dead"], sl["need"] = (0.0, 0.0), True, True
            old += sleeves
            value = cash_free + sum(sl["cash"] + sum(sl["u"][i] * (px[t, j] if sl["u"][i] else 0) for i, j in enumerate(sl["j"])) for sl in old)
            sleeves = [{"j": (p["a"], p["b"]), "p": p, "u": [0.0, 0.0], "cash": 0.0, "pending": [], "want": (0.5, 0.5), "state": 0,
                        "dead": False, "need": True, "quota": value / len(books[t - 1])} for p in books[t - 1]]
        # settle sale money two sessions after the sale
        for sl in sleeves + old:
            ready = sum(v for d, v in sl["pending"] if t >= d)
            sl["pending"] = [(d, v) for d, v in sl["pending"] if t < d]
            sl["cash"] += ready
        for sl in old:                                            # retiring sleeves hand their cash to the pool
            cash_free += sl["cash"]; sl["cash"] = 0.0
        for sl in sleeves:
            if sl["quota"] > 0 and cash_free > 0:
                give = min(sl["quota"], cash_free)
                sl["cash"] += give; cash_free -= give; sl["quota"] -= give; sl["need"] = True
        for sl in sleeves + old:
            a, b = sl["j"]
            # a leg that has left HOSE closes the pair
            if not sl["dead"] and (t > M.lasthose[a] or t > M.lasthose[b]):
                sl["dead"], sl["want"], sl["need"] = True, (0.0, 0.0), True
                closed += 1
            total = sl["cash"] + sum(v for _, v in sl["pending"]) + sum(sl["u"][i] * px[t, j] for i, j in enumerate(sl["j"]) if sl["u"][i])
            if not sl["need"] and not (not tilt and t in month_trade):
                continue
            done = True
            for i, j in enumerate(sl["j"]):                       # sells first
                have = sl["u"][i] * px[t, j] if sl["u"][i] else 0.0
                extra = have - sl["want"][i] * total
                gone = t > M.lasthose[j]
                if gone and t > M.lasttrade[j]:                   # never trades again: written off
                    sl["u"][i] = 0.0
                    continue
                if extra > 1e-12:
                    if (M.V[t, j] > 0 if gone else M.can_sell[t, j]) and t - sl.get("bought", [-9, -9])[i] >= 2:
                        sl["u"][i] -= extra / px[t, j]
                        if sl["u"][i] < 1e-15:
                            sl["u"][i] = 0.0
                        sl["pending"].append((t + 2, extra * (1 - sell_c)))
                        traded[0] += extra / max(nav[t - 1] if np.isfinite(nav[t - 1]) else 1.0, 1e-9)
                    else:
                        done = False
            short = [(i, j, sl["want"][i] * total - (sl["u"][i] * px[t, j] if sl["u"][i] else 0.0)) for i, j in enumerate(sl["j"])]
            short = [(i, j, s) for i, j, s in short if s > 1e-12]
            need = sum(s for _, _, s in short) * (1 + buy_c)
            scale = min(1.0, sl["cash"] / need) if need > 0 else 0.0
            for i, j, s in short:
                amt = s * scale
                if M.can_buy[t, j] and t <= M.lasthose[j] and amt > 1e-12:
                    sl["u"][i] += amt / M.C[t, j]; sl["cash"] -= amt * (1 + buy_c)
                    traded[1] += amt / max(nav[t - 1] if np.isfinite(nav[t - 1]) else 1.0, 1e-9)
                    sl.setdefault("bought", [-9, -9])[i] = t
                else:
                    done = False
            if sl["pending"] and any(w > 0 for w in sl["want"]):
                done = False
            sl["need"] = not done
        old = [sl for sl in old if any(sl["u"]) or sl["pending"] or sl["cash"] > 0]
        for sl in sleeves + old:                                  # value at the close
            pass
        v = cash_free
        for sl in sleeves + old:
            v += sl["cash"] + sum(x for _, x in sl["pending"])
            v += sum(sl["u"][i] * px[t, j] for i, j in enumerate(sl["j"]) if sl["u"][i])
        nav[t] = v
        # signal at this close, traded from the next session
        if tilt:
            for sl in sleeves:
                if sl["dead"]:
                    continue
                p, (a, b) = sl["p"], sl["j"]
                d = (np.log(px[t, a]) - p["za"]) - (np.log(px[t, b]) - p["zb"])
                state = sl["state"]
                if (state == 1 and d <= 0) or (state == -1 and d >= 0):
                    state = 0
                if d > trigger * p["sigma"]:
                    state = 1                                     # a is dear: hold b
                elif d < -trigger * p["sigma"]:
                    state = -1
                if state != sl["state"]:
                    sl["state"] = state
                    sl["want"] = {0: (0.5, 0.5), 1: (0.0, 1.0), -1: (1.0, 0.0)}[state]
                    sl["need"] = True
                    switches += 1
    return nav, {"switches": switches, "closed_by_delisting": closed, "sold_x_nav": traded[0], "bought_x_nav": traded[1]}


def monthly(M, nav):
    days = [s + 1 for s in month_ends(M.cal) if s + 1 < M.T and np.isfinite(nav[s + 1])]
    return pd.Series([nav[b] / nav[a] - 1 for a, b in zip(days, days[1:])], index=M.cal[days[:-1]])


def main():
    OUT.mkdir(exist_ok=True)
    P = load()
    M = Market(P)
    decs = [s for s in month_ends(M.cal) if M.cal[s].month == 12 and s >= 252 and M.cal[s] >= pd.Timestamp("2012-12-01") and s + 1 < M.T]
    rows, main_m = [], None
    cases = [("PRIMARY", 20, 2.0), ("10 pairs", 10, 2.0), ("40 pairs", 40, 2.0), ("trigger 1.5", 20, 1.5), ("trigger 2.5", 20, 2.5)]
    for name, n, trig in cases:
        books = {s: M.pairs(s, n) for s in decs}
        for cost, sides in (("15.4bp", MAIN), ("40bp", STRESS)):
            nav_a, st = simulate(M, books, sides, trig, True)
            nav_b, _ = simulate(M, books, sides, trig, False)
            a, b = monthly(M, nav_a), monthly(M, nav_b)
            x = (a - b).to_numpy()
            mean, se, t = nw_t(x)
            half, cut = len(x) // 2, int(np.ceil(0.05 * len(x)))
            lo, hi = block_ci(x)
            rows.append({"case": name, "cost": cost, "months": len(x), "excess_pm": mean, "nw_t": t, "nw_lo": mean - 1.96 * se,
                         "nw_hi": mean + 1.96 * se, "boot_lo": lo, "boot_hi": hi, "first_half": x[:half].mean(),
                         "second_half": x[half:].mean(), "without_best5pct": np.sort(x)[:-cut].mean(),
                         "cagr_pairs": np.prod(1 + a) ** (12 / len(a)) - 1, "cagr_bench": np.prod(1 + b) ** (12 / len(b)) - 1,
                         "sharpe_pairs": sharpe(a), "sharpe_bench": sharpe(b), "maxdd_pairs": max_drawdown(a),
                         "maxdd_bench": max_drawdown(b), **st})
            if name == "PRIMARY" and cost == "15.4bp":
                main_m = pd.DataFrame({"pairs": a, "bench": b, "excess": a - b})
                pd.DataFrame([{"formation": str(M.cal[s].date()), "a": P["codes"][p["a"]], "b": P["codes"][p["b"]],
                               "sigma": p["sigma"]} for s in books for p in books[s]]).to_csv(OUT / "pairs.csv", index=False, float_format="%.4f")
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "variants.csv", index=False, float_format="%.6f")
    main_m.to_csv(OUT / "monthly_returns.csv", float_format="%.6f")
    p, p40 = df.iloc[0], df.iloc[1]
    gates = {"1_excess_t_ge_2": bool(p.excess_pm > 0 and p.nw_t >= 2), "2_both_halves_positive": bool(p.first_half > 0 and p.second_half > 0),
             "3_positive_at_40bp": bool(p40.excess_pm > 0), "4_positive_without_best5pct": bool(p.without_best5pct > 0)}
    out = {"verdict": "PASS" if all(gates.values()) else "KILL", "gates": gates, "formations": len(decs),
           "first_month": str(main_m.index[0].date()), "primary": p.to_dict()}
    (OUT / "verdict.json").write_text(json.dumps(out, indent=1, default=float))
    print(df[["case", "cost", "months", "excess_pm", "nw_t", "first_half", "second_half", "without_best5pct", "cagr_pairs", "cagr_bench", "switches", "closed_by_delisting"]].to_string(index=False))
    print(json.dumps(out, default=float))


if __name__ == "__main__":
    main()
