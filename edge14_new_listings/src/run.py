"""The test in RULES.md. Writes results/."""
import json
import numpy as np
import pandas as pd
from common import ROOT
from engine import FLOOR, month_ends
from panel import load

OUT, FD = ROOT / "results", ROOT / "data" / "first_days"
MAIN, STRESS = (0.00027, 0.00127), (0.002, 0.002)


def universes(P):
    """{month-end row: members} by the standard liquid rules, using rows <= s only."""
    cal, codes, meta, C, V = P["cal"], P["codes"], P["meta"], P["c"], P["v"]
    U = {}
    for s in month_ends(cal):
        if s < 252:
            continue
        day, el = cal[s], []
        c60, v60 = C[s - 59:s + 1], V[s - 59:s + 1]
        traded = (v60 > 0).sum(0)
        for j, c in enumerate(codes):
            m = meta[c]
            if not (m["first"] <= day <= m["last"]) or traded[j] < 40 or m["first_price"] > cal[s - 251]:
                continue
            k = None
            for d, val in m["k"]:
                if d > day:
                    break
                k = val
            if k is not None and np.median(np.nan_to_num(c60[:, j]) * v60[:, j]) * k >= FLOOR:
                el.append(j)
        if len(el) >= 20:
            U[s] = el
    return U


class Market:
    def __init__(self, P):
        self.P = P
        self.cal, self.C, self.H, self.L, self.V, self.O = P["cal"], P["c"], P["h"], P["l"], P["v"], P["o"]
        self.T = len(self.cal)
        self.px = pd.DataFrame(self.C).ffill().to_numpy()
        with np.errstate(all="ignore"):
            self.ret = np.vstack([np.full(self.C.shape[1], np.nan), self.C[1:] / self.px[:-1] - 1])
        self.lim = np.where(self.cal < pd.Timestamp("2013-01-15"), 0.045, 0.065)
        self.lasthose = [self.cal.searchsorted(P["meta"][c]["last"], side="right") - 1 for c in P["codes"]]

    def locked(self, t, j, up):
        if up:
            return self.ret[t, j] >= self.lim[t] and self.C[t, j] >= self.H[t, j] * 0.999
        return self.ret[t, j] <= -self.lim[t] and self.C[t, j] <= self.L[t, j] * 1.001

    def entry(self, f, j):
        for t in range(f + 4, min(f + 10, self.T)):
            if self.V[t, j] > 0 and not self.locked(t, j, True):
                return t
        return None

    def exit(self, e, j, hold):
        """(row, price or 0 if written off); None if the planned exit is beyond the data."""
        x0 = e + hold
        if x0 > self.T - 1:
            return None
        for t in range(x0, self.T):
            if self.V[t, j] > 0 and (t > self.lasthose[j] or not self.locked(t, j, False)):
                return t, self.C[t, j]
        last = np.flatnonzero(self.V[:, j] > 0).max()
        return self.T - 1, (0.0 if self.T - 1 - last >= 60 else self.px[-1, j])


def net(p1, p0, sides):
    return p1 * (1 - sides[1]) / (p0 * (1 + sides[0])) - 1


def trades(M, U, listings, hold):
    rows, ends = [], sorted(U)
    for L in listings:
        j, f = L["j"], L["f"]
        e = M.entry(f, j)
        prior = [s for s in ends if e is not None and s < e]
        if e is None or not prior:
            continue
        out = M.exit(e, j, hold)
        if out is None:
            continue
        x, price = out
        el = [k for k in U[prior[-1]] if np.isfinite(M.px[e, k])]
        gross_b = float(np.mean(M.px[x, el] / M.px[e, el]))
        r = {"code": L["code"], "mover": L["mover"], "entry": M.cal[e], "exit": M.cal[x], "written_off": price == 0}
        for name, sides in (("", MAIN), ("_40", STRESS)):
            r["stock" + name] = net(price, M.C[e, j], sides) if price else -1.0
            r["bench" + name] = net(gross_b, 1.0, sides)
            r["excess" + name] = r["stock" + name] - r["bench" + name]
        rows.append(r)
    return pd.DataFrame(rows).sort_values(["entry", "code"]).reset_index(drop=True)


def clustered(x, groups):
    x = np.asarray(x, float)
    e = pd.Series(x - x.mean()).groupby(np.asarray(groups)).sum()
    G, n = len(e), len(x)
    se = float(np.sqrt((e ** 2).sum()) / n * np.sqrt(G / (G - 1)))
    return float(x.mean()), se, float(x.mean() / se), G


def summary(t):
    m, se, tstat, G = clustered(t["excess"], t["entry"].dt.to_period("Q").astype(str))
    half = len(t) // 2
    cut = int(np.ceil(0.05 * len(t)))
    return {"trades": len(t), "quarters": G, "mean_excess": m, "t": tstat, "ci_lo": m - 1.96 * se, "ci_hi": m + 1.96 * se,
            "median_excess": float(t["excess"].median()), "first_half": float(t["excess"][:half].mean()),
            "second_half": float(t["excess"][half:].mean()), "mean_excess_40bp": float(t["excess_40"].mean()),
            "without_best5pct": float(np.sort(t["excess"])[:-cut].mean()), "mean_stock": float(t["stock"].mean()),
            "median_stock": float(t["stock"].median()), "mean_bench": float(t["bench"].mean()),
            "share_beating": float((t["excess"] > 0).mean()), "written_off": int(t["written_off"].sum())}


def main():
    OUT.mkdir(exist_ok=True)
    P = load()
    M, U = Market(P), universes(P)
    idx = {c: j for j, c in enumerate(P["codes"])}
    listings, skipped = [], {"no_price_data": [], "too_thin": 0}
    pops = []
    for f in sorted(FD.glob("*.json")):
        code, d = f.stem, json.loads(f.read_text())
        if code not in idx:
            skipped["no_price_data"].append(code)
            continue
        j = idx[code]
        row = int(M.cal.searchsorted(pd.Timestamp(d["first"])))
        if row + 4 >= M.T:
            continue
        by_day = {pd.Timestamp(r["date"]): r for r in d["rows"]}
        value = [(by_day.get(M.cal[row + i]) or {}).get("mainValue") or 0 for i in range(5)]
        if np.median(value) < FLOOR:
            skipped["too_thin"] += 1
            continue
        mover = P["meta"][code]["first_price"] < pd.Timestamp(d["first"]) - pd.Timedelta(days=30)
        listings.append({"code": code, "j": j, "f": row, "mover": bool(mover)})
        o, c5 = M.O[row, j], M.px[row + 4, j]
        if np.isfinite(o) and o > 0:
            pops.append({"mover": bool(mover), "r": c5 / o - 1})

    t = trades(M, U, listings, 120)
    t.to_csv(OUT / "trades.csv", index=False, float_format="%.6f")
    if len(t) < 30:
        verdict, gates, p = "NO VERDICT", {}, {"trades": len(t)}
    else:
        p = summary(t)
        gates = {"1_mean_positive_t_ge_2": bool(p["mean_excess"] > 0 and p["t"] >= 2),
                 "2_both_halves_positive": bool(p["first_half"] > 0 and p["second_half"] > 0),
                 "3_positive_at_40bp": bool(p["mean_excess_40bp"] > 0),
                 "4_positive_without_best5pct": bool(p["without_best5pct"] > 0)}
        verdict = "PASS" if all(gates.values()) else "KILL"

    info = {f"hold_{h}": summary(trades(M, U, listings, h)) for h in (20, 60, 250)}
    info["movers"] = summary(t[t["mover"]]) if t["mover"].sum() > 2 else None
    info["first_time"] = summary(t[~t["mover"]]) if (~t["mover"]).sum() > 2 else None
    info["open_to_5th_close"] = {k: {"n": len(v), "mean": float(np.mean([x["r"] for x in v])), "median": float(np.median([x["r"] for x in v]))}
                                 for k, v in (("all", pops), ("first_time", [x for x in pops if not x["mover"]]),
                                              ("movers", [x for x in pops if x["mover"]])) if v}
    by_year = t.groupby(t["entry"].dt.year).agg(trades=("excess", "size"), mean_excess=("excess", "mean"),
                                                median_excess=("excess", "median"), mean_stock=("stock", "mean"))
    by_year.to_csv(OUT / "by_year.csv", float_format="%.4f")
    out = {"verdict": verdict, "gates": gates, "primary": p, "listings_on_hose_since_2012": len(list(FD.glob('*.json'))),
           "liquid_listings": len(listings), "skipped": skipped, "information": info}
    (OUT / "verdict.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, default=float, indent=None))
    print(by_year.to_string())


if __name__ == "__main__":
    main()
