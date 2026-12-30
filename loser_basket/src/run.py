"""The pre-registered test and every variant in RULES.md. Writes results/. Nothing here is tuned to the output."""
import json
import numpy as np
import pandas as pd
from common import ROOT, DATA
from panel import load, capital_rows
from engine import simulate, nw_t, block_ci, sharpe, max_drawdown
from study import Study

OUT = ROOT / "results"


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
    first = S.first_signal()
    base_signals = S.signals(first)
    variants, series = [], {}

    def run(name, n=10, skip=1, months=1, hold=2, universe=None, ew_universe=None, **kw):
        start = max(first, S.first_signal(hold, n, skip, months, universe))
        sig = S.signals(start)
        need = S.ends[S.ends.index(sig[0]) - hold + 1:S.ends.index(sig[-1]) + 1]
        coh = {s: S.cohort(s, n, skip, months, universe) for s in need}
        tg = S.targets(sig, coh, hold)
        a, sa = simulate(P, tg, **kw)
        kw_b = {k: v for k, v in kw.items() if k != "lot_capital"}
        b, _ = simulate(P, S.equal_weight(sig, ew_universe), **kw_b)
        x = (a["ret"] - b["ret"]).to_numpy()
        row = {"variant": name, **stats_of(x),
               "cagr": float(np.prod(1 + a["ret"]) ** (12 / len(a)) - 1),
               "cagr_ew": float(np.prod(1 + b["ret"]) ** (12 / len(b)) - 1),
               "cagr_index": float(np.prod(1 + a["index"]) ** (12 / len(a)) - 1),
               "sharpe": sharpe(a["ret"]), "sharpe_ew": sharpe(b["ret"]), "sharpe_index": sharpe(a["index"]),
               "maxdd": max_drawdown(a["ret"]), "maxdd_ew": max_drawdown(b["ret"]), "maxdd_index": max_drawdown(a["index"]),
               "turnover_pm_oneway": float(a["turnover"].iloc[1:].mean() / 2), "buys_failed": sa["buys_failed"],
               "sell_delays": sa["sell_delays"], "forced_exits": sa["forced_exits"], "writeoffs": sa["writeoffs"]}
        variants.append(row)
        series[name] = (a, b, sa, tg)
        print(f"{name:26s} excess {row['excess_pm']*100:+.3f}%/m t {row['nw_t']:+.2f} h {row['first_half']*100:+.2f}/"
              f"{row['second_half']*100:+.2f} SR {row['sharpe']:.2f} (EW {row['sharpe_ew']:.2f} VNI {row['sharpe_index']:.2f})", flush=True)
        return row

    primary = run("PRIMARY 40bp")
    gates = {"1_excess_t_ge_2": bool(primary["excess_pm"] > 0 and primary["nw_t"] >= 2),
             "2_both_halves_positive": bool(primary["first_half"] > 0 and primary["second_half"] > 0),
             "3_sharpe_above_vnindex": bool(primary["sharpe"] > primary["sharpe_index"]),
             "4_positive_without_best12": bool(primary["without_best12"] > 0)}
    verdict = "PASS" if all(gates.values()) else "KILL"
    print("VERDICT", verdict, gates, flush=True)
    run("cost 20bp", cost_rt=0.002)
    run("cost 60bp", cost_rt=0.006)
    run("cohort 5", n=5)
    run("cohort 20", n=20)
    run("no skip", skip=0)
    run("3-month ranking", months=3)
    run("hold 1 month", hold=1)
    run("hold 3 months", hold=3)
    run("T+2 cash (buy 2 later)", buy_delay=2)
    run("trade at s+2", lag=2)
    run("no write-offs", writeoff=False)

    # size terciles (need share counts, known at s)
    caps = {c: capital_rows(c, DATA) for c in P["codes"]}
    terc = [{}, {}, {}]
    for s, (el, _, raw) in S.E.items():
        day = P["cal"][s]
        size = []
        for j in el:
            sh = None
            for end, pub, n in caps[P["codes"][j]]:
                if pub <= day and (day - end).days <= 450:
                    sh = n
            if sh:
                size.append((sh * raw[j], int(j)))
        parts = np.array_split([j for _, j in sorted(size)], 3)
        for i in range(3):
            terc[i][s] = np.sort(parts[i]).astype(int)
    for i, name in enumerate(("small", "mid", "large")):
        run(f"size tercile {name}", universe=terc[i], ew_universe=terc[i])

    # his size
    lot_row = run("VND 50m, 100-share lots", lot_capital=50e6)
    a_l, _, sa_l, tg_l = series["VND 50m, 100-share lots"]
    tu = np.array(sa_l["target_and_unaffordable"])
    lots = {"capital_vnd": 50e6, "target_names_median": float(np.median(tu[:, 0])),
            "names_held_median": float(np.median(sa_l["held"])), "names_held_min": int(min(sa_l["held"])),
            "names_held_max": int(max(sa_l["held"])), "targets_below_one_lot_share": float(tu[:, 1].sum() / tu[:, 0].sum()),
            "nav_end_multiple": float(np.prod(1 + a_l["ret"])), "cagr": lot_row["cagr"],
            "cagr_unlimited_size": primary["cagr"]}

    pd.DataFrame(variants).to_csv(OUT / "variants.csv", index=False, float_format="%.6f")
    a, b, _, main_tg = series["PRIMARY 40bp"]
    monthly = a.rename(columns={"ret": "basket"})
    monthly["ew"] = b["ret"]
    monthly["excess"] = monthly["basket"] - monthly["ew"]
    monthly.to_csv(OUT / "monthly_returns.csv", float_format="%.6f")
    g = (1 + monthly[["basket", "ew", "index"]]).groupby(monthly.index.year).prod() - 1
    g["months"] = monthly.groupby(monthly.index.year).size()
    g.to_csv(OUT / "by_year.csv", float_format="%.4f")

    # placebo: random cohorts of 10 from the month's eligible list, same two-cohort book
    sig = base_signals
    need = S.ends[S.ends.index(sig[0]) - 1:S.ends.index(sig[-1]) + 1]
    rng = np.random.default_rng(20261230)
    ew_ret = b["ret"].to_numpy()
    plac = []
    for i in range(1000):
        coh = {s: rng.choice(S.E[s][0], size=10, replace=False).tolist() for s in need}
        r, _ = simulate(P, S.targets(sig, coh))
        x = r["ret"].to_numpy() - ew_ret
        plac.append({"excess_pm": x.mean(), "nw_t": nw_t(x)[2], "sharpe": sharpe(r["ret"])})
        if i % 200 == 199:
            print("placebo", i + 1, flush=True)
    plac = pd.DataFrame(plac)
    plac.to_csv(OUT / "placebo.csv", index=False, float_format="%.6f")

    n_el = [len(S.E[s][0]) for s in sig]
    info = {"verdict": verdict, "gates": gates, "primary": primary, "first_signal": str(P["cal"][sig[0]].date()),
            "last_period_end": str(a["end"].iloc[-1].date()), "eligible_min": min(n_el), "eligible_median": float(np.median(n_el)),
            "eligible_max": max(n_el), "placebo_share_at_or_above": float((plac["excess_pm"] >= primary["excess_pm"]).mean()),
            "placebo_mean_excess": float(plac["excess_pm"].mean()), "placebo_p95_excess": float(plac["excess_pm"].quantile(0.95)),
            "sharpe_index_plus_2pct": sharpe(a["index"] + 0.02 / 12), "lots": lots,
            "worst_month": float(a["ret"].min()), "worst_month_date": str(a["ret"].idxmin().date())}
    (OUT / "verdict.json").write_text(json.dumps(info, indent=1, default=float))
    print(json.dumps({k: v for k, v in info.items() if k != "primary"}, indent=1, default=float))


if __name__ == "__main__":
    main()
