"""The test in RULES.md. Writes results/."""
import json
import numpy as np
import pandas as pd
from common import ROOT
from engine import FLOOR, month_ends, simulate, nw_t, block_ci, sharpe, max_drawdown
from panel import load

OUT = ROOT / "results"
MAIN = dict(sides=(0.00027, 0.00127), buy_delay=2, settle=True)


def build(P):
    """Per month-end s: eligible names, limit-up flag, low-price flag. Uses rows <= s only."""
    cal, codes, meta, C, H, V = P["cal"], P["codes"], P["meta"], P["c"], P["h"], P["v"]
    px = pd.DataFrame(C).ffill().to_numpy()
    with np.errstate(all="ignore"):
        ret = np.vstack([np.full(C.shape[1], np.nan), C[1:] / px[:-1] - 1])
    lim = np.where(cal < pd.Timestamp("2013-01-15"), 0.045, 0.065)[:, None]
    up = (ret >= lim) & (C >= H * 0.999) & (V > 0)
    U = {}
    for s in month_ends(cal):
        if s < 252:
            continue
        day, el, price = cal[s], [], {}
        c60, v60 = C[s - 59:s + 1], V[s - 59:s + 1]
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
            if k is None or np.median(np.nan_to_num(c60[:, j]) * v60[:, j]) * k < FLOOR:
                continue
            el.append(j)
            price[j] = px[s, j] * k
        if len(el) < 20:
            continue
        n_up = up[s - 20:s + 1].sum(0)
        cheap = set(sorted(el, key=lambda j: (price[j], codes[j]))[:int(round(len(el) / 5))])
        U[s] = {"el": el, "limit": {j for j in el if n_up[j] >= 3}, "cheap": cheap}
    return U, up, px


def main():
    OUT.mkdir(exist_ok=True)
    P = load()
    U, up, px = build(P)
    signals = [s for s in U if s + 1 < len(P["cal"])]
    tg = lambda pick: {s: {int(j): 1.0 / len(n) for j in n} for s in signals for n in [pick(U[s])]}
    rules = {"limit-up filter (MAIN)": lambda u: u["limit"], "price filter (reconstructed)": lambda u: u["cheap"],
             "both filters": lambda u: u["limit"] | u["cheap"]}
    rows, monthly, base = [], None, {}
    for cost, sides in (("15.4bp", MAIN["sides"]), ("40bp", (0.002, 0.002))):
        kw = {**MAIN, "sides": sides}
        full, _ = simulate(P, tg(lambda u: u["el"]), **kw)
        for name, drop in rules.items():
            a, st = simulate(P, tg(lambda u: [j for j in u["el"] if j not in drop(u)]), **kw)
            x = (a["ret"] - full["ret"]).to_numpy()
            m, se, t = nw_t(x)
            half = len(x) // 2
            lo, hi = block_ci(x)
            rows.append({"rule": name, "cost": cost, "months": len(x), "gain_pm": m, "nw_t": t, "nw_lo": m - 1.96 * se,
                         "nw_hi": m + 1.96 * se, "boot_lo": lo, "boot_hi": hi, "first_half": x[:half].mean(),
                         "second_half": x[half:].mean(), "without_best5": np.sort(x)[:-5].mean(),
                         "cagr_filtered": np.prod(1 + a["ret"]) ** (12 / len(a)) - 1,
                         "cagr_full": np.prod(1 + full["ret"]) ** (12 / len(full)) - 1,
                         "sharpe_filtered": sharpe(a["ret"]), "sharpe_full": sharpe(full["ret"]),
                         "maxdd_filtered": max_drawdown(a["ret"]), "maxdd_full": max_drawdown(full["ret"]),
                         "turnover_filtered": a["turnover"].iloc[1:].mean() / 2,
                         "turnover_full": full["turnover"].iloc[1:].mean() / 2})
            if name.startswith("limit") and cost == "15.4bp":
                monthly = a[["end"]].assign(filtered=a["ret"], full=full["ret"], gain=a["ret"] - full["ret"])
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "variants.csv", index=False, float_format="%.6f")
    monthly.to_csv(OUT / "monthly_returns.csv", float_format="%.6f")
    p, p40 = df.iloc[0], df[(df.cost == "40bp") & df.rule.str.startswith("limit")].iloc[0]
    gates = {"1_gain_t_ge_2": bool(p.gain_pm > 0 and p.nw_t >= 2), "2_both_halves_positive": bool(p.first_half > 0 and p.second_half > 0),
             "3_positive_at_40bp": bool(p40.gain_pm > 0), "4_positive_without_best5": bool(p.without_best5 > 0)}

    # information: what the dropped names did next (month-end close to next month-end close, no costs)
    info = {}
    keys = list(U)
    for name, key in (("limit-up", "limit"), ("low price", "cheap")):
        diff, n, share = [], 0, []
        for s, t in zip(keys, keys[1:]):
            el, d = U[s]["el"], U[s][key]
            r = px[t, el] / px[s, el] - 1
            share.append(len(d) / len(el))
            if d:
                diff.append(np.nanmean(r[[i for i, j in enumerate(el) if j in d]]) - np.nanmean(r))
                n += len(d)
        info[name] = {"stock_months_dropped": n, "mean_share_dropped": float(np.mean(share)), "months_with_a_drop": len(diff),
                      "dropped_minus_universe_pm": float(np.mean(diff)), "nw_t": float(nw_t(diff)[2])}
    names = {}
    for s in signals:
        for j in U[s]["limit"]:
            names[P["codes"][j]] = names.get(P["codes"][j], 0) + 1
    kept = hit = 0
    for s, t in zip(keys, keys[1:]):
        for j in U[s]["el"]:
            if j not in U[s]["limit"]:
                kept += 1
                hit += bool(up[s + 1:t + 1, j].any())
    info["overlap"] = {"kept_stock_months_with_a_limit_up_next_month": hit / kept, "stocks_ever_dropped_limit_up": len(names),
                       "most_dropped": sorted(names.items(), key=lambda x: -x[1])[:8]}
    out = {"verdict": "PASS" if all(gates.values()) else "KILL", "gates": gates, "first_signal": str(P["cal"][signals[0]].date()),
           "last_period_end": str(monthly["end"].iloc[-1].date()), "eligible_median": float(np.median([len(U[s]["el"]) for s in signals])),
           "information": info}
    (OUT / "verdict.json").write_text(json.dumps(out, indent=1, default=float))
    print(df[["rule", "cost", "months", "gain_pm", "nw_t", "first_half", "second_half", "without_best5", "cagr_filtered", "cagr_full", "sharpe_filtered", "sharpe_full"]].to_string(index=False))
    print(json.dumps(out, default=float))


if __name__ == "__main__":
    main()
