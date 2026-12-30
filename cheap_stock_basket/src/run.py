"""The pre-registered test and every variant listed in RULES.md. Writes results/. Nothing here is tuned to the output."""
import json
import numpy as np
import pandas as pd
from common import ROOT
from panel import load
from engine import simulate, nw_t, block_ci, sharpe, max_drawdown
from study import Study
from value import FIN

OUT = ROOT / "results"
MAIN = dict(sides=(0.00027, 0.00127), buy_delay=2, settle=True)


def stats_of(x):
    m, se, t = nw_t(x)
    half = len(x) // 2
    lo, hi = block_ci(x)
    return {"months": len(x), "excess_pm": m, "nw_t": t, "nw_lo": m - 1.96 * se, "nw_hi": m + 1.96 * se, "boot_lo": lo,
            "boot_hi": hi, "first_half": float(np.mean(x[:half])), "second_half": float(np.mean(x[half:])),
            "without_best12": float(np.sort(x)[:-12].mean())}


def main():
    OUT.mkdir(exist_ok=True)
    P = load()
    S = Study(P)
    codes = P["codes"]
    variants, series = [], {}

    def run(name, pick=None, uni=None, **kw):
        kw = {**MAIN, **kw}
        pick = pick or (lambda s: S.basket(s, universe=uni))
        a, sa = simulate(P, S.targets(pick), **kw)
        bench = S.E if uni is None else uni
        b, _ = simulate(P, S.targets(lambda s: bench[s]), **{k: v for k, v in kw.items() if k != "lot_capital"})
        x = (a["ret"] - b["ret"]).to_numpy()
        row = {"variant": name, **stats_of(x),
               "cagr": float(np.prod(1 + a["ret"]) ** (12 / len(a)) - 1),
               "cagr_ew": float(np.prod(1 + b["ret"]) ** (12 / len(b)) - 1),
               "cagr_index": float(np.prod(1 + a["index"]) ** (12 / len(a)) - 1),
               "sharpe": sharpe(a["ret"]), "sharpe_ew": sharpe(b["ret"]), "sharpe_index": sharpe(a["index"]),
               "maxdd": max_drawdown(a["ret"]), "maxdd_ew": max_drawdown(b["ret"]), "maxdd_index": max_drawdown(a["index"]),
               "traded_a_year_oneway": float(a["turnover"].sum() / 2 / len(a) * 12), "buys_failed": sa["buys_failed"],
               "forced_exits": sa["forced_exits"], "writeoffs": sa["writeoffs"]}
        variants.append(row)
        series[name] = (a, b, sa)
        print(f"{name:36s} excess {row['excess_pm']*100:+.3f}%/m t {row['nw_t']:+.2f} h {row['first_half']*100:+.2f}/"
              f"{row['second_half']*100:+.2f} xb12 {row['without_best12']*100:+.2f} SR {row['sharpe']:.2f} "
              f"(EW {row['sharpe_ew']:.2f} VNI {row['sharpe_index']:.2f})", flush=True)
        return row

    p = run("PRIMARY 15.4bp")
    gates = {"1_excess_t_ge_2": bool(p["excess_pm"] > 0 and p["nw_t"] >= 2),
             "2_both_halves_positive": bool(p["first_half"] > 0 and p["second_half"] > 0),
             "3_sharpe_above_vnindex": bool(p["sharpe"] > p["sharpe_index"]),
             "4_positive_without_best12": bool(p["without_best12"] > 0)}
    verdict = "PASS" if all(gates.values()) else "KILL"
    a, b, _ = series["PRIMARY 15.4bp"]
    monthly = a.rename(columns={"ret": "basket"})
    monthly["ew"] = b["ret"]
    monthly["excess"] = monthly["basket"] - monthly["ew"]
    monthly.to_csv(OUT / "monthly_returns.csv", float_format="%.6f")
    print("VERDICT", verdict, gates, flush=True)

    run("cost 30bp (ACBS)", sides=(0.001, 0.002))
    run("cost 40bp", sides=(0.002, 0.002))
    run("same-day reuse, 12.5% advance", buy_delay=0, settle=False, advance_rate=0.125)
    run("no write-offs", writeoff=False)
    for n in (10, 20, 30):
        run(f"{n} cheapest", pick=lambda s, n=n: S.basket(s, n=n))
    run("cheapest 30%", pick=lambda s: S.basket(s, frac=0.3))
    nonfin = {s: [j for j in S.E[s] if codes[j] not in FIN] for s in S.E}
    run("banks, insurers, brokers left out", uni=nonfin)
    terc = [{}, {}, {}]
    for s in S.E:
        order = sorted(S.E[s], key=lambda j: S.market_cap(j, s))
        for i, part in enumerate(np.array_split(order, 3)):
            terc[i][s] = [int(j) for j in part]
    for i, name in enumerate(("small", "mid", "large")):
        run(f"size tercile {name}", uni=terc[i])
    lit = {s: S.literal_bm(s) for s in S.E}
    run("latest share count x latest factor", pick=lambda s: S.top(s, lit[s]))
    ep = {s: S.earnings_to_price(s) for s in S.E}
    run("highest earnings-to-price fifth", pick=lambda s: S.top(s, ep[s]))
    lot = run("VND 50m, 100-share lots", lot_capital=50e6)

    pd.DataFrame(variants).to_csv(OUT / "variants.csv", index=False, float_format="%.6f")
    for name, key in (("by_year.csv", monthly.index.year), ("by_holding_year.csv", (monthly.index - pd.DateOffset(months=5)).year)):
        g = (1 + monthly[["basket", "ew", "index"]]).groupby(key).prod() - 1
        g["months"] = monthly.groupby(key).size()
        g.to_csv(OUT / name, float_format="%.4f")
    sa = series["VND 50m, 100-share lots"][2]
    tu = np.array(sa["target_and_unaffordable"])
    lots = {"targets_median": float(np.median(tu[:, 0])), "bought_median": float(np.median(tu[:, 0] - tu[:, 1])),
            "bought_min": int((tu[:, 0] - tu[:, 1]).min()), "bought_max": int((tu[:, 0] - tu[:, 1]).max()),
            "end_multiple": float(np.prod(1 + series["VND 50m, 100-share lots"][0]["ret"])), "cagr": lot["cagr"]}
    rng = np.random.default_rng(20261230)
    ew_ret = b["ret"].to_numpy()
    plac = []
    for i in range(1000):
        r, _ = simulate(P, S.targets(lambda s: rng.choice(S.E[s], size=S.size_of(s), replace=False).tolist()), **MAIN)
        x = r["ret"].to_numpy() - ew_ret
        plac.append({"excess_pm": x.mean(), "nw_t": nw_t(x)[2], "sharpe": sharpe(r["ret"])})
    plac = pd.DataFrame(plac)
    plac.to_csv(OUT / "placebo.csv", index=False, float_format="%.6f")
    pd.DataFrame([{"signal": str(P["cal"][s].date()), "code": codes[j], "book_to_market": S.bm[s][j],
                   "financial": codes[j] in FIN} for s in S.E for j in S.basket(s)]).to_csv(OUT / "picks.csv", index=False, float_format="%.3f")
    n_el = [len(S.E[s]) for s in S.E]
    n_b = [S.size_of(s) for s in S.E]
    info = {"verdict": verdict, "gates": gates, "primary": p, "first_signal": str(P["cal"][min(S.E)].date()),
            "rebalances": len(S.E), "last_period_end": str(a["end"].iloc[-1].date()), "eligible_median": float(np.median(n_el)),
            "eligible_min": min(n_el), "eligible_max": max(n_el), "basket_min": min(n_b), "basket_max": max(n_b),
            "basket_share_financial": float(np.mean([codes[j] in FIN for s in S.E for j in S.basket(s)])),
            "placebo_share_at_or_above": float((plac["excess_pm"] >= p["excess_pm"]).mean()),
            "placebo_mean_excess": float(plac["excess_pm"].mean()), "placebo_p95_excess": float(plac["excess_pm"].quantile(0.95)),
            "sharpe_index_plus_2pct": sharpe(a["index"] + 0.02 / 12), "lots": lots}
    (OUT / "verdict.json").write_text(json.dumps(info, indent=1, default=float))
    print(json.dumps({k: v for k, v in info.items() if k != "primary"}, default=float))


if __name__ == "__main__":
    main()
