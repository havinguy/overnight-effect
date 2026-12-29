#!/usr/bin/env python3
"""VN30F basis test v2: trade only when |z| > 1. Rules: PREREG_V2.md (commit 328fd25).

Run from the repo root:  python3 basis_backtest/basis_v2.py
Everything but the position rule comes from basis_backtest.py (v1).
"""
import json

import numpy as np
import pandas as pd

import basis_backtest as v1
from basis_backtest import BASE_BP, BLUE, INK, MUTED, ORANGE, nw_ols, plt

OUT, FIG = v1.HERE / "results_v2", v1.HERE / "charts_v2"
THR, SEED = 1.0, 20261229


def build():
    df = v1.load()[0]
    df["f2"] = v1.screen_f2(df)[0]
    exp = v1.expiries(df.index)
    df["ret"], df["roll"] = v1.daily_returns(df, exp)
    return v1.weekly_panel(df, exp)


def positions(w, thr):
    return (-np.sign(w.z)).where(w.z.abs() > thr, 0.0)


def run(w, pos_raw, bp=BASE_BP, v1_path=False):
    """Weekly frame. Default: valid weeks only, costs from invalid weeks carried forward."""
    st = v1.strategy(w, pos_raw, bp)
    if v1_path:
        return st
    # cumulate cost units, sample at valid weeks, difference: nothing is lost
    units = st.units.cumsum()[st.valid].diff()
    units.iloc[0] = st.units.cumsum()[st.valid].iloc[0]
    out = st[st.valid].copy()
    out["units"] = units
    out["net"] = out.gross - bp * 1e-4 * units
    return out


def stats(w, st, keep=None):
    if keep is not None:
        st = st[keep.reindex(st.index)]
    valid = st[st.valid]
    half = len(valid) // 2
    act = valid[valid.pos != 0]
    cut = valid.index[half]
    a1, a2 = act[act.index < cut], act[act.index >= cut]
    eq = np.concatenate([[1.0], (1 + st.net).cumprod().values])
    res = dict(n_weeks=len(st), n_valid=len(valid), n_active=len(act), active_h1=len(a1), active_h2=len(a2),
               mean_active_gross_bp=act.gross.mean() * 1e4, mean_active_gross_h1_bp=a1.gross.mean() * 1e4,
               mean_active_gross_h2_bp=a2.gross.mean() * 1e4)
    res.update(v1.perf(st))
    res.pop("weeks")
    res["max_drawdown_pct"] = 100 * (eq / np.maximum.accumulate(eq) - 1).min()
    b, t = nw_ols(w.ret.reindex(act.index), w.z.reindex(act.index))
    res["slope_active_bp"], res["t_slope_active"] = b * 1e4, t
    res["K1_pass"] = bool(res["mean_active_gross_h1_bp"] > 0 and res["mean_active_gross_h2_bp"] > 0)
    res["K2_pass"] = bool(res["t_net"] >= 2.0)
    res["K3_pass"] = bool(res["n_active"] >= 60)
    res["verdict"] = "PASS" if res["K1_pass"] and res["K2_pass"] and res["K3_pass"] else "KILL"
    return res


def charts(w, st, comp, by_thr):
    v1.style()
    fig, ax = plt.subplots()
    for series, col, lab in ((st.net, BLUE, "v2, |z| > 1"), (comp["v1"].net, MUTED, "v1, always in"),
                             (comp["buy_and_hold"].net, ORANGE, "buy-and-hold")):
        c = 100 * ((1 + series).cumprod() - 1)
        ax.plot(c.index, c, color=col, lw=2 if col == BLUE else 1.3, label=lab)
    ax.axhline(0, color=INK, lw=.8)
    ax.set(title="Cumulative net return at 3.3 bp, same valid weeks", ylabel="%")
    ax.legend()
    v1.save(fig, "1_cumulative_net.png")

    fig, ax = plt.subplots()
    z = w.z.reindex(pd.date_range(w.index[0], w.index[-1], freq="W-FRI"), method="nearest")
    ax.plot(w.index, w.z, color=MUTED, lw=.9, label="z")
    act = st[st.pos != 0].index
    ax.scatter(act, w.z.reindex(act), s=12, color=BLUE, zorder=3, label=f"active week (n={len(act)})")
    for y in (-1, 1):
        ax.axhline(y, color=INK, lw=.9, ls="--")
    ax.set(title="z of annualised carry, with ±1 bands", ylabel="z")
    ax.set_ylim(min(z.min(), w.z.min()) - .3, 4.5)
    ax.legend(ncol=2, loc="upper right")
    v1.save(fig, "2_z_bands.png")

    fig, ax = plt.subplots(figsize=(6, 4))
    x = by_thr.threshold.astype(str)
    ax.bar(x, by_thr.t_net, color=BLUE, width=.55)
    ax.axhline(2.0, color=INK, lw=1, ls="--")
    ax.axhline(0, color=INK, lw=.8)
    ax.annotate("kill line 2.0", (0, 2.0), textcoords="offset points", xytext=(-15, 4), color=MUTED)
    for i, r in by_thr.iterrows():
        ax.annotate(f"{r.t_net:.2f}  (n={int(r.n_active)})", (i, r.t_net), textcoords="offset points",
                    xytext=(0, 4 if r.t_net >= 0 else -12), ha="center", color=MUTED)
    ax.set(title="t_net by threshold (only 1.0 decides)", xlabel="trade when |z| >", ylim=(min(0, by_thr.t_net.min() * 1.3), 2.4))
    v1.save(fig, "3_tnet_by_threshold.png")


def main():
    OUT.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
    v1.FIG = FIG
    w = build()
    pos = positions(w, THR)
    st = run(w, pos)
    base = stats(w, st)

    by_thr = pd.DataFrame([dict(threshold=t, **stats(w, run(w, positions(w, t)))) for t in (0.5, 1.0, 1.5)])
    by_thr.to_csv(OUT / "thresholds.csv", index=False)
    costs = pd.DataFrame([dict(bp=c, **stats(w, run(w, pos, c))) for c in (0, 2.3, 3.3, 5.3)])
    costs.to_csv(OUT / "cost_sensitivity.csv", index=False)

    covid = pd.Series(~((w.index >= "2020-03-01") & (w.index <= "2020-05-31")), index=w.index)
    rob = pd.DataFrame({"baseline": base,
                        "without Mar-May 2020": stats(w, st, covid),
                        "without roll weeks": stats(w, st, ~w.expiry_in_hold),
                        "v1 path (invalid weeks kept)": stats(w, run(w, pos, v1_path=True))}).T
    rob.to_csv(OUT / "robustness.csv", index_label="variant")

    valid = w.z.notna() & w.ret.notna()
    comp = {"v1": run(w, -np.sign(w.z)), "buy_and_hold": run(w, pd.Series(1.0, index=w.index))}
    cmp_t = pd.DataFrame({"v2": v1.perf(st), **{k: v1.perf(s) for k, s in comp.items()}}).T
    for k, s in (("v2", st), *comp.items()):
        eq = np.concatenate([[1.0], (1 + s.net).cumprod().values])
        cmp_t.loc[k, "max_drawdown_pct"] = 100 * (eq / np.maximum.accumulate(eq) - 1).min()
    cmp_t.to_csv(OUT / "comparison.csv", index_label="strategy")

    rng = np.random.default_rng(SEED)
    idx = w.index[valid]
    sims = []
    for _ in range(1000):
        z = w.z[valid].values.copy(); rng.shuffle(z)
        ws = w.copy(); ws.loc[idx, "z"] = z
        s = run(ws, positions(ws, THR))
        sims.append((nw_ols(s.net)[1], 5200 * s.net.mean()))
    sims = pd.DataFrame(sims, columns=["t_net", "net_ann_pct"])
    sims.to_csv(OUT / "placebo.csv", index=False)
    placebo = dict(share_tnet_ge_actual=float((sims.t_net >= base["t_net"]).mean()),
                   share_netret_ge_actual=float((sims.net_ann_pct >= base["net_ann_pct"]).mean()))

    years = []
    for y, g in st.groupby(st.index.year):
        a = g[g.pos != 0]
        years.append(dict(year=y, valid=len(g), active=len(a), long=int((a.pos > 0).sum()),
                          mean_active_gross_bp=a.gross.mean() * 1e4, net_pct=100 * ((1 + g.net).prod() - 1)))
    by_year = pd.DataFrame(years)
    by_year.to_csv(OUT / "by_year.csv", index=False)

    charts(w, st, comp, by_thr)
    act = st[st.pos != 0]
    info = dict(baseline=base, placebo=placebo, active_long=int((act.pos > 0).sum()),
                active_short=int((act.pos < 0).sum()), first_valid=str(st.index[0].date()),
                last_valid=str(st.index[-1].date()), h2_start=str(st.index[len(st) // 2].date()))
    (OUT / "summary.json").write_text(json.dumps(info, indent=2, default=float))

    pd.set_option("display.width", 250, "display.max_columns", 40)
    for title, t in (("thresholds", by_thr.T), ("costs", costs.T), ("robustness", rob.T), ("comparison", cmp_t.T),
                     ("by year", by_year.round(2))):
        print(f"\n== {title}\n{t.to_string()}")
    print("\n" + json.dumps(info, indent=2, default=float))


if __name__ == "__main__":
    main()
