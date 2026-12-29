"""Run the pre-registered test (RULES.md) and every robustness variant. Writes results/.
Gates, costs and variants are fixed in RULES.md; nothing here is tuned to the output."""
import json
import numpy as np
import pandas as pd
from common import ROOT
from panel import load
from engine import simulate, select, eligible, nw_t, block_ci, sharpe, max_drawdown
from study import build

OUT = ROOT / "results"


def excess_stats(x):
    m, se, t = nw_t(x)
    half = len(x) // 2
    lo, hi = block_ci(x)
    return {"months": len(x), "excess_pm": m, "nw_t": t, "nw_lo": m - 1.96 * se, "nw_hi": m + 1.96 * se,
            "boot_lo": lo, "boot_hi": hi, "first_half": float(np.mean(x[:half])), "second_half": float(np.mean(x[half:])),
            "without_best12": float(np.sort(x)[:-12].mean())}


def main():
    OUT.mkdir(exist_ok=True)
    P = load()
    F, signals, cov = build(P)
    codes, lag = P["codes"], lambda s: s
    el = {s: eligible(F[s]) for s in signals}
    cov.index = P["cal"][cov.index]
    cov.rename("share_coverage").to_csv(OUT / "share_coverage.csv")

    def targets(n=20, signal="both", quarterly=False, universe=None):
        out, held = {}, None
        for s in signals:
            u = el[s] if universe is None else universe[s]
            if quarterly and held is not None and P["cal"][s].month % 3:
                out[s] = None                      # keep the holdings; the month is still measured
                continue
            out[s] = held = select(F[s], codes, u, n, signal)
        return out

    def ew(universe=None, quarterly=False):
        return {s: [int(j) for j in (el[s] if universe is None else universe[s])]
                if not quarterly or P["cal"][s].month % 3 == 0 or s == signals[0] else None for s in signals}

    variants, series = [], {}

    def run(name, tg, bench_tg, **kw):
        a, sa = simulate(P, tg, **kw)
        b, sb = simulate(P, bench_tg, **kw)
        x = (a["ret"] - b["ret"]).to_numpy()
        idx = a["index"].to_numpy()
        row = {"variant": name, **excess_stats(x),
               "cagr": float(np.prod(1 + a["ret"]) ** (12 / len(a)) - 1),
               "cagr_ew": float(np.prod(1 + b["ret"]) ** (12 / len(b)) - 1),
               "cagr_index": float(np.prod(1 + a["index"]) ** (12 / len(a)) - 1),
               "sharpe": sharpe(a["ret"]), "sharpe_ew": sharpe(b["ret"]), "sharpe_index": sharpe(idx),
               "maxdd": max_drawdown(a["ret"]), "maxdd_index": max_drawdown(idx),
               "turnover_pm_oneway": float(a["turnover"].iloc[1:].mean() / 2),
               "buys_failed": sa["buys_failed"], "sell_delays": sa["sell_delays"],
               "forced_exits": sa["forced_exits"], "writeoffs": sa["writeoffs"]}
        variants.append(row)
        series[name] = (a, b)
        print(f"{name:28s} excess {row['excess_pm']*100:+.3f}%/m  t {row['nw_t']:+.2f}  SR {row['sharpe']:.2f} "
              f"(EW {row['sharpe_ew']:.2f}, VNI {row['sharpe_index']:.2f})", flush=True)
        return row

    main_tg, main_ew = targets(), ew()
    primary = run("PRIMARY 40bp", main_tg, main_ew)
    a, b = series["PRIMARY 40bp"]
    gates = {"1_excess_t_ge_2": bool(primary["excess_pm"] > 0 and primary["nw_t"] >= 2),
             "2_both_halves_positive": bool(primary["first_half"] > 0 and primary["second_half"] > 0),
             "3_sharpe_above_vnindex": bool(primary["sharpe"] > primary["sharpe_index"]),
             "4_positive_without_best12": bool(primary["without_best12"] > 0)}
    verdict = "PASS" if all(gates.values()) else "KILL"
    print("\nVERDICT", verdict, gates, "\n")

    for c in (0.002, 0.006):
        run(f"cost {int(c*1e4)}bp", main_tg, main_ew, cost_rt=c)
    run("turnover signal only", targets(signal="turnover"), main_ew)
    run("near-high signal only", targets(signal="high"), main_ew)
    run("10 stocks", targets(n=10), main_ew)
    run("30 stocks", targets(n=30), main_ew)
    run("quarterly", targets(quarterly=True), ew(quarterly=True))
    run("T+2 cash (buy 2 later)", main_tg, main_ew, buy_delay=2)
    run("trade at s+2", main_tg, main_ew, lag=2)
    for i, name in enumerate(("small", "mid", "large")):
        uni = {}
        for s in signals:
            cap = F[s]["raw"][el[s]] * F[s]["shares"][el[s]]
            order = el[s][np.argsort(cap, kind="stable")]
            uni[s] = np.sort(np.array_split(order, 3)[i])
        run(f"size tercile {name}", targets(universe=uni), ew(universe=uni))

    pd.DataFrame(variants).to_csv(OUT / "variants.csv", index=False, float_format="%.6f")
    monthly = a.rename(columns={"ret": "basket"})
    monthly["ew"] = b["ret"]
    monthly["excess"] = monthly["basket"] - monthly["ew"]
    monthly.to_csv(OUT / "monthly_returns.csv", float_format="%.6f")
    g = (1 + monthly[["basket", "ew", "index"]]).groupby(monthly.index.year).prod() - 1
    g["months"] = monthly.groupby(monthly.index.year).size()
    g.to_csv(OUT / "by_year.csv", float_format="%.4f")

    # placebo: random 20, each holding kept with the strategy's average retention
    keys = list(main_tg)
    keep = float(np.mean([len(set(main_tg[x]) & set(main_tg[y])) / 20 for x, y in zip(keys, keys[1:])]))
    rng = np.random.default_rng(20261229)
    ew_ret = b["ret"].to_numpy()
    plac = []
    for i in range(1000):
        held, tg = [], {}
        for s in signals:
            pool = set(el[s].tolist())
            held = [j for j in held if j in pool and rng.random() < keep]
            rest = sorted(pool - set(held))
            held = held + rng.choice(rest, size=20 - len(held), replace=False).tolist()
            tg[s] = [int(j) for j in held]
        r, _ = simulate(P, tg)
        x = r["ret"].to_numpy() - ew_ret
        plac.append({"excess_pm": x.mean(), "nw_t": nw_t(x)[2], "sharpe": sharpe(r["ret"])})
        if i % 100 == 99:
            print("placebo", i + 1, flush=True)
    plac = pd.DataFrame(plac)
    plac.to_csv(OUT / "placebo.csv", index=False, float_format="%.6f")

    n_el = pd.Series({P["cal"][s]: len(el[s]) for s in signals})
    info = {"verdict": verdict, "gates": gates, "primary": primary,
            "first_signal": str(P["cal"][signals[0]].date()), "last_period_end": str(a["end"].iloc[-1].date()),
            "eligible_min": int(n_el.min()), "eligible_median": int(n_el.median()), "eligible_max": int(n_el.max()),
            "codes_in_panel": len(codes), "codes_missing_prices": P["missing"],
            "placebo_retention": keep, "placebo_share_above_actual_excess": float((plac["excess_pm"] >= primary["excess_pm"]).mean()),
            "placebo_mean_excess": float(plac["excess_pm"].mean()), "placebo_p95_excess": float(plac["excess_pm"].quantile(0.95)),
            "sharpe_index_plus_2pct": sharpe(a["index"] + 0.02 / 12),
            "worst_month": float(a["ret"].min()), "worst_month_date": str(a["ret"].idxmin().date())}
    (OUT / "verdict.json").write_text(json.dumps(info, indent=1, default=float))
    print(json.dumps({k: v for k, v in info.items() if k not in ("primary", "codes_missing_prices")}, indent=1))
    print("missing:", len(P["missing"]))


if __name__ == "__main__":
    main()
