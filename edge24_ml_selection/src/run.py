"""The test in RULES.md. Writes results/."""
import json
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from common import ROOT
from engine import FLOOR, simulate, nw_t, block_ci, sharpe, max_drawdown
from panel import load

OUT = ROOT / "results"
MAIN, STRESS = (0.00027, 0.00127), (0.002, 0.002)
FEATURES = ["r1", "r5", "r21", "r63", "r126", "vol21", "value_5_60", "from_high", "value_med", "limit_ups"]


def build(P):
    """{week-end row: (members, feature ranks, target ranks or None)}. Features use rows <= s only."""
    cal, codes, meta, C, H, V = P["cal"], P["codes"], P["meta"], P["c"], P["h"], P["v"]
    px = pd.DataFrame(C).ffill().to_numpy()
    with np.errstate(all="ignore"):
        ret = np.vstack([np.full(C.shape[1], np.nan), C[1:] / px[:-1] - 1])
    lim = np.where(cal < pd.Timestamp("2013-01-15"), 0.045, 0.065)[:, None]
    up = (ret >= lim) & (C >= H * 0.999) & (V > 0)
    value = np.nan_to_num(C) * V
    ret0 = np.nan_to_num(ret)
    iso = cal.isocalendar()
    ends = pd.Series(np.arange(len(cal)), index=cal).groupby([iso.year.values, iso.week.values]).last().sort_values().to_numpy()
    out = {}
    for s in ends:
        if s < 252:
            continue
        day, el, ks = cal[s], [], []
        traded = (V[s - 59:s + 1] > 0).sum(0)
        med = np.median(value[s - 59:s + 1], axis=0)
        for j, c in enumerate(codes):
            m = meta[c]
            if not (m["first"] <= day <= m["last"]) or traded[j] < 40 or m["first_price"] > cal[s - 251]:
                continue
            k = None
            for d, val in m["k"]:
                if d > day:
                    break
                k = val
            if k is None or med[j] * k < FLOOR:
                continue
            el.append(j)
            ks.append(k)
        if len(el) < 20:
            continue
        el, ks = np.array(el), np.array(ks)
        X = pd.DataFrame({
            **{f"r{n}": px[s, el] / px[s - n, el] - 1 for n in (1, 5, 21, 63, 126)},
            "vol21": ret0[s - 20:s + 1][:, el].std(0, ddof=1),
            "value_5_60": value[s - 4:s + 1][:, el].mean(0) / value[s - 59:s + 1][:, el].mean(0),
            "from_high": px[s, el] / np.nanmax(C[s - 251:s + 1][:, el], axis=0),
            "value_med": med[el] * ks,
            "limit_ups": up[s - 20:s + 1][:, el].sum(0)})[FEATURES].rank(pct=True).to_numpy()
        y = None
        if s + 6 < len(cal):
            fwd = px[s + 6, el] / px[s + 1, el] - 1
            y = pd.Series(fwd).rank(pct=True).to_numpy()
        out[int(s)] = (el, X, y)
    return out


def predict(P, D, make):
    cal = P["cal"]
    preds = {}
    for year in range(2016, cal[-1].year + 1):
        first = int(np.flatnonzero(cal.year == year)[0])
        train = [s for s in D if D[s][2] is not None and s + 6 <= first - 10]
        X = np.vstack([D[s][1] for s in train])
        y = np.concatenate([D[s][2] for s in train])
        ok = np.isfinite(X).all(1) & np.isfinite(y)
        model = make().fit(X[ok], y[ok])
        for s in D:
            if cal[s].year == year and s + 1 < len(cal):
                preds[s] = model.predict(np.nan_to_num(D[s][1], nan=0.5))
    return preds


def top_fifth(P, D, preds):
    out = {}
    for s, p in preds.items():
        el = D[s][0]
        order = sorted(range(len(el)), key=lambda i: (-p[i], P["codes"][el[i]]))[:int(round(len(el) / 5))]
        out[s] = {int(el[i]): 1.0 / len(order) for i in order}
    return out


def main():
    OUT.mkdir(exist_ok=True)
    P = load()
    D = build(P)
    models = {"PRIMARY (boosted trees)": lambda: HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=15,
                                                                             min_samples_leaf=200, random_state=0),
              "ridge": lambda: Ridge(alpha=1.0)}
    rows, info = [], {}
    bench, pr = {}, None
    for name, make in models.items():
        preds = predict(P, D, make)
        tg = top_fifth(P, D, preds)
        ew = {s: {int(j): 1.0 / len(D[s][0]) for j in D[s][0]} for s in preds}
        ic = [pd.Series(preds[s]).corr(pd.Series(D[s][2]), method="spearman") for s in preds if D[s][2] is not None]
        for cost, sides in (("15.4bp", MAIN), ("40bp", STRESS), ("0bp", (0.0, 0.0))):
            a, st = simulate(P, tg, sides=sides, buy_delay=2, settle=True)
            if cost not in bench:
                bench[cost] = simulate(P, ew, sides=sides, buy_delay=2, settle=True)[0]
            b = bench[cost]
            x = (a["ret"] - b["ret"]).to_numpy()
            mean, se, t = nw_t(x)
            half, cut = len(x) // 2, int(np.ceil(0.05 * len(x)))
            lo, hi = block_ci(x, block=8)
            per = len(x) / ((a["end"].iloc[-1] - a.index[0]).days / 365.25)
            rows.append({"model": name, "cost": cost, "weeks": len(x), "excess_pw": mean, "nw_t": t, "nw_lo": mean - 1.96 * se,
                         "nw_hi": mean + 1.96 * se, "boot_lo": lo, "boot_hi": hi, "first_half": x[:half].mean(),
                         "second_half": x[half:].mean(), "without_best5pct": np.sort(x)[:-cut].mean(),
                         "cagr": np.prod(1 + a["ret"]) ** (per / len(a)) - 1, "cagr_universe": np.prod(1 + b["ret"]) ** (per / len(b)) - 1,
                         "sharpe": a["ret"].mean() / a["ret"].std() * np.sqrt(per), "sharpe_universe": b["ret"].mean() / b["ret"].std() * np.sqrt(per),
                         "maxdd": max_drawdown(a["ret"]), "maxdd_universe": max_drawdown(b["ret"]),
                         "turnover_pw": a["turnover"].iloc[1:].mean() / 2, "turnover_universe_pw": b["turnover"].iloc[1:].mean() / 2})
            if name.startswith("PRIMARY") and cost == "15.4bp":
                pr = a[["end"]].assign(portfolio=a["ret"], universe=b["ret"], excess=a["ret"] - b["ret"])
        info[name] = {"mean_rank_correlation": float(np.mean(ic)), "rank_correlation_t": float(nw_t(np.array(ic))[2]),
                      "weeks": len(ic)}
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "variants.csv", index=False, float_format="%.6f")
    pr.to_csv(OUT / "weekly_returns.csv", float_format="%.6f")
    g = lambda m, c: df[(df.model.str.startswith(m)) & (df.cost == c)].iloc[0]
    for m in ("PRIMARY", "ridge"):
        z, c40 = g(m, "0bp"), g(m, "40bp")
        info["ridge" if m == "ridge" else "PRIMARY (boosted trees)"]["break_even_round_trip_bp"] = float(
            40 * z.excess_pw / (z.excess_pw - c40.excess_pw)) if z.excess_pw > c40.excess_pw else None
    p, p40 = g("PRIMARY", "15.4bp"), g("PRIMARY", "40bp")
    gates = {"1_excess_t_ge_2": bool(p.excess_pw > 0 and p.nw_t >= 2), "2_both_halves_positive": bool(p.first_half > 0 and p.second_half > 0),
             "3_positive_at_40bp": bool(p40.excess_pw > 0), "4_positive_without_best5pct": bool(p.without_best5pct > 0)}
    out = {"verdict": "PASS" if all(gates.values()) else "KILL", "gates": gates, "first_trade": str(pr.index[0].date()),
           "last_end": str(pr["end"].iloc[-1].date()), "eligible_median": float(np.median([len(D[s][0]) for s in pr.index.map(lambda d: 0) if False] or [len(v[0]) for v in D.values()])),
           "information": info, "primary": p.to_dict()}
    (OUT / "verdict.json").write_text(json.dumps(out, indent=1, default=float))
    print(df[["model", "cost", "weeks", "excess_pw", "nw_t", "first_half", "second_half", "without_best5pct", "cagr", "cagr_universe", "turnover_pw"]].to_string(index=False))
    print(json.dumps({k: v for k, v in out.items() if k != "primary"}, default=float))


if __name__ == "__main__":
    main()
