"""Stress test of the fixed closing-auction rule. Questions and pass marks: VALIDATION_PLAN.md (committed first).

Run after analyze.py's data is in place: python3 closing_auction/validate.py -> results/validation.csv, validation.json
No rule is changed or selected here; every cut listed in the plan is printed.
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze as A

BP = 1e4
KRX = pd.Timestamp("2025-05-05")


def row(q, test, x, extra=None):
    """One result line from a daily series (natural units -> bp)."""
    x = x.dropna()
    lo, hi = A.block_ci(x)
    h = len(x) // 2
    return dict(q=q, test=test, days=len(x), bp=x.mean() * BP, ci_lo=lo * BP, ci_hi=hi * BP,
                t=A.nw_t(x), h1=x.iloc[:h].mean() * BP, h2=x.iloc[h:].mean() * BP, **(extra or {}))


def features(X, P, cal):
    """Add pre-14:30 sort variables and auction value. All use information available by the stated time."""
    P = P.copy()
    d = P.pivot(index="date", columns="sym", values="P1430").reindex(cal)
    a_all = np.log(P.pivot(index="date", columns="sym", values="C").reindex(cal) / d)
    past_a = a_all.shift(1).rolling(20, min_periods=10).mean()                # days t-20..t-1 only
    prev_last = P.pivot(index="date", columns="sym", values="last").reindex(cal).shift(1)
    idx = pd.MultiIndex.from_arrays([X.date, X.sym])
    X["past_a"] = past_a.stack().reindex(idx).values
    X["day_to_1430"] = np.log(X.P1430 / prev_last.stack().reindex(idx).values)
    X["c2c"] = np.log(X["last"] / prev_last.stack().reindex(idx).values)
    X.loc[X.c2c.abs() > 0.075, ["c2c", "day_to_1430"]] = np.nan                # ex-date / bad data
    extra = {}
    for s in X.sym.unique():
        m = pd.read_csv(A.DATA / "minute" / f"{s}.csv.gz", parse_dates=["time"])
        m["date"] = m.time.dt.normalize()
        tm = m.time.dt.hour * 60 + m.time.dt.minute
        last_val = m.groupby("date").accval.last()
        before = m[tm < 14 * 60 + 45].groupby("date").accval.last()
        au = m[tm == 14 * 60 + 45].groupby("date").v.sum()
        p1400 = m[(tm >= 13 * 60 + 30) & (tm < 14 * 60)].groupby("date").c.last()
        extra[s] = pd.DataFrame({"auction_vnd": (last_val - before) * 1e6, "auction_shares": au, "P1400": p1400})
    E = pd.concat(extra, names=["sym", "date"])
    E = E.reindex(pd.MultiIndex.from_arrays([X.sym, X.date]))
    for c in E.columns:
        X[c] = E[c].values
    X["m1400"] = np.log(X.P1430 / X.P1400)
    X["placebo"] = np.log(X.P1430 / X.P1415)
    return X


def joint_coef(X, others):
    """Daily cross-sectional OLS of next overnight move on a and another move; returns daily coefficients."""
    out = []
    for d, z in X.dropna(subset=["a", others, "on"]).groupby("date"):
        M = np.column_stack([np.ones(len(z)), z.a, z[others]])
        out.append((d, *np.linalg.lstsq(M, z.on, rcond=None)[0][1:]))
    return pd.DataFrame(out, columns=["date", "a", "other"]).set_index("date")


def top_bottom(X):
    """Stock-day rows chosen by the main rule, with weights and contribution to the daily gain."""
    parts = []
    for d, z in X.groupby("date"):
        n = int(round(0.1 * len(z)))
        r = z.on.values - z.on.mean()
        for top, sign, side in ((True, -1, "up"), (False, 1, "down")):
            w = A.weights(z.a.values, n, top)
            k = w > 0
            parts.append(z[k].assign(w=w[k], side=side, contrib=sign * w[k] * r[k] / 2))
    return pd.concat(parts)


def main():
    P, cal = A.load_panel()
    X, _ = A.build(P, cal, A.universe(P, cal))
    X = features(X, P, cal)
    G = A.daily_gains(X)
    m = X.groupby("date").on.mean().reindex(G.index)
    mkt = X.groupby("date").c2c.mean().reindex(cal)
    state = mkt.rolling(20, min_periods=15).sum().reindex(G.index)
    today = mkt.reindex(G.index)
    cuts = {"all": G.index == G.index, "before KRX": G.index < KRX, "after KRX": G.index >= KRX,
            "market falling (20d<0)": (state < 0).values, "market rising (20d>=0)": (state >= 0).values}
    rows = []

    # Q1: sorts available by 14:30 (trade still in the auction)
    for sig, lab in (("placebo", "(a) sort 14:15-14:30"), ("m1400", "(b) sort 14:00-14:30"),
                     ("day_to_1430", "(c) sort prev close-14:30"), ("past_a", "(d) sort mean auction move, prior 20d")):
        g = A.daily_gains(X, sig=sig)
        rows.append(row("Q1", lab, g.g, {"seller_bp": g.U.mean() * BP, "buyer_bp": g.D.mean() * BP}))

    # Q2: raw sides
    for side, x in (("raw seller", G.U - m), ("raw buyer", G.D + m)):
        for lab, k in cuts.items():
            rows.append(row("Q2", f"{side}: {lab}", x[k]))

    # Q3: auction-specific part
    gp = A.daily_gains(X, sig="placebo")
    rows.append(row("Q3", "main minus placebo (paired days)", (G.g - gp.g).dropna()))
    for other, lab in (("placebo", "14:15-14:30"), ("m1400", "14:00-14:30"), ("day_to_1430", "prev close-14:30")):
        c = joint_coef(X, other)
        for k, name in (("a", "auction move"), ("other", f"{lab} move")):
            x = c[k]
            rows.append(dict(q="Q3", test=f"joint with {lab}: coefficient on {name}", days=len(x),
                             coef=x.mean(), t=A.nw_t(x)))

    # Q5: stability
    for lab, k in cuts.items():
        rows.append(row("Q5", lab, G.g[k]))
    half = G.index.year.astype(str) + "H" + ((G.index.month > 6) + 1).astype(str)
    for h in sorted(set(half)):
        rows.append(row("Q5", h, G.g[half == h]))
    rows.append(row("Q5", "market that day < -1%", G.g[(today < -0.01).values]))
    T = top_bottom(X)
    top10 = list(T.groupby("sym").contrib.sum().nlargest(10).index)
    g_drop = A.daily_gains(X[~X.sym.isin(top10)])
    rows.append(row("Q5", "drop 10 top-contributing stocks", g_drop.g))
    rows.append(row("Q5", "drop top 5% days", G.g[G.g <= G.g.quantile(0.95)]))
    rows.append(row("Q5", "drop both", g_drop.g[g_drop.g <= g_drop.g.quantile(0.95)]))
    for lab, k in (("price < 10k VND", X.rawpx < 10000), ("price 10k-50k", (X.rawpx >= 10000) & (X.rawpx < 50000)),
                   ("price >= 50k", X.rawpx >= 50000)):
        sub = X[k]
        sub = sub[sub.groupby("date").sym.transform("size") >= 10]
        rows.append(row("Q5", f"sort within {lab}", A.daily_gains(sub).g))

    # Q4: order size on selected stock-days
    v = T.auction_vnd.where(T.auction_vnd > 0)
    size = {"selected_stock_days": len(T), "with_auction_value": int(v.notna().sum()),
            "auction_value_vnd_bn": {f"p{q}": v.quantile(q / 100) / 1e9 for q in (10, 25, 50, 75, 90)},
            "auction_shares_median": float(T.auction_shares.median()),
            "median_auction_value_all_names_vnd_bn": float(X.auction_vnd.median() / 1e9)}
    for order in (1e8, 5e8, 2e9):
        s = order / v.dropna()
        size[f"order_{int(order / 1e6)}m"] = {"median_share": s.median(), "frac_days_le_1pct": (s <= 0.01).mean(),
                                              "frac_days_le_5pct": (s <= 0.05).mean(),
                                              "frac_days_gt_10pct": (s > 0.10).mean()}

    R = pd.DataFrame(rows)
    R.round(4).to_csv(A.OUT / "validation.csv", index=False)
    info = {"order_size": size, "top10_contributors": top10,
            "top10_share_of_total": float(T[T.sym.isin(top10)].contrib.sum() / T.contrib.sum()),
            "main_check_bp": G.g.mean() * BP, "days_market_falling": int((state < 0).sum())}
    (A.OUT / "validation.json").write_text(json.dumps(info, indent=1, default=float))
    print(R.round(2).to_string(index=False))
    print(json.dumps(info, indent=1, default=float))


if __name__ == "__main__":
    main()
