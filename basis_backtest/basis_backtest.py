#!/usr/bin/env python3
"""Does the VN30F basis predict next week's VN30F return? Pre-registered rules of 2026-12-29.

Run from the repo root:  python3 basis_backtest/basis_backtest.py
Downloads raw JSON once into basis_backtest/raw/ (delete the folder to re-download).

RULES (fixed before any run)
- Data after 2026-12-26 dropped. Front close 2020-05-21 missing. Second-month close missing if
  >3% from front, or its daily return differs from front's by >3 points.
- Sample s = last day of each ISO week with VN30 and front closes, from week of 2017-08-25.
  s on expiry: no signal. Hold close(s) -> close(next s).
- carry = (F1/VN30-1)*100*365/max(days to expiry,5). z = (carry-mean)/sd of previous 52
  sampling weeks (current excluded, >=26 obs). Position -sign(z). Expected slope < 0.
- Return compounds daily within one contract; roll day = new front close / previous day's
  second-month close. Missing if any link missing.
- Cost 3.3bp * (|dpos|/2 + 1[expiry in holding period with position on]). Also 0, 2.3, 5.3.
- NW t (4 lags). KILL if slope not negative in both halves, or t_net(3.3bp) < 1.5. Else PASS.

CHOICES where the rules are silent (each has a row in results/sensitivity.csv)
- A week with no signal or no return is flat; exit/entry costs are still booked.
- An expiry-day carry does not enter later trailing windows.
- "Expiry inside holding period" means s_t < expiry <= s_next.
- HAC without small-sample correction; sd with ddof=1.
"""
import hashlib, json, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW, OUT, FIG = HERE / "raw", HERE / "results", HERE / "charts"
CUT = pd.Timestamp("2026-12-26")
BAD_F1 = pd.Timestamp("2020-05-21")
FIRST_WEEK = pd.Timestamp("2017-08-25")
BASE_BP = 3.3
URL = "https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={}&from={}&to={}"


# ---------------------------------------------------------------- data
def fetch(symbol):
    path = RAW / f"{symbol}.json"
    if not path.exists():
        a = int(datetime(2017, 1, 1, tzinfo=timezone.utc).timestamp())
        b = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp())
        req = urllib.request.Request(URL.format(symbol, a, b), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
        RAW.mkdir(exist_ok=True)
        path.write_bytes(body)
    body = path.read_bytes()
    j = json.loads(body)
    assert j.get("s") == "ok" and len(j["t"]) == len(j["c"]) > 100, f"bad payload for {symbol}"
    idx = (pd.to_datetime(j["t"], unit="s") + pd.Timedelta(hours=7)).normalize()
    s = pd.Series(j["c"], index=idx, dtype=float).sort_index()
    assert not s.index.duplicated().any(), f"duplicate dates in {symbol}"
    print(f"{symbol}: {len(s)} rows {s.index[0].date()}..{s.index[-1].date()} "
          f"sha256={hashlib.sha256(body).hexdigest()[:16]}")
    return s[s.index <= CUT]


def repo_close(name):
    d = pd.read_csv(ROOT / "results" / name, parse_dates=["date"]).set_index("date")["close"]
    return d[d.index <= CUT]


def load():
    api = {k: fetch(k) for k in ("VN30", "VN30F1M", "VN30F2M")}
    vn_repo = repo_close("VN30_decomposed.csv")
    f_main = repo_close("level_c_equity_curves.csv")
    f_ins = repo_close("futures_roll_gap_inserted_rows.csv")
    assert not f_main.index.intersection(f_ins.index).size
    f_repo = pd.concat([f_main, f_ins]).sort_index()

    checks, mism = [], []
    for name, repo, src in (("VN30", vn_repo, api["VN30"]), ("VN30F1M", f_repo, api["VN30F1M"])):
        both = repo.index.intersection(src.index)
        diff = (src[both] / repo[both] - 1).abs()
        lo, hi = repo.index[0], repo.index[-1]
        api_only = src[(src.index >= lo) & (src.index <= hi)].index.difference(repo.index)
        repo_only = repo.index.difference(src.index)
        checks.append(dict(series=name, overlap=len(both), differ_over_0p1pct=int((diff > .001).sum()),
                           differ_over_1pct=int((diff > .01).sum()), max_diff_pct=100 * diff.max(),
                           api_only_in_repo_span=len(api_only), repo_only=len(repo_only)))
        mism += [dict(series=name, date=d.date(), repo=repo[d], api=src[d]) for d in diff[diff > .001].index]
        mism += [dict(series=name, date=d.date(), repo=np.nan, api=src[d]) for d in api_only]
        mism += [dict(series=name, date=d.date(), repo=repo[d], api=np.nan) for d in repo_only]

    # Repo values first; the API only where the repo has no coverage (outside its date span).
    def splice(repo, src):
        outside = src[(src.index < repo.index[0]) | (src.index > repo.index[-1])]
        return pd.concat([repo, outside]).sort_index()

    vn = splice(vn_repo, api["VN30"])
    f1 = splice(f_repo, api["VN30F1M"])
    f1 = f1[f1.index >= f_repo.index[0]]
    cal = vn.index.union(f1.index).union(api["VN30F2M"].index)
    cal = cal[cal >= f_repo.index[0]]
    df = pd.DataFrame(index=cal)
    df["vn30"], df["f1"], df["f2_raw"] = vn, f1, api["VN30F2M"]
    df.loc[df.index == BAD_F1, "f1"] = np.nan
    return df, pd.DataFrame(checks), pd.DataFrame(mism, columns=["series", "date", "repo", "api"])


def screen_f2(df):
    r1 = df.f1 / df.f1.shift() - 1
    r2 = df.f2_raw / df.f2_raw.shift() - 1
    level = (df.f2_raw / df.f1 - 1).abs() > 0.03
    ret = (r2 - r1).abs() > 0.03
    bad = level | ret
    return df.f2_raw.mask(bad), level, ret


def expiries(cal):
    """Third Thursday, or the trading day before if it is not a trading day."""
    out = []
    for m in pd.period_range(cal[0], cal[-1] + pd.DateOffset(months=2), freq="M"):
        first = m.to_timestamp()
        third = first + pd.Timedelta(days=(3 - first.weekday()) % 7 + 14)
        e = third
        if third <= cal[-1]:
            e = cal[cal <= third][-1] if (cal <= third).any() else third
        if e >= cal[0]:
            out.append(e)
    return pd.DatetimeIndex(out)


def daily_returns(df, exp):
    """Same-contract daily return; NaN if either end of the link is missing."""
    prev = df.index.to_series().shift()
    roll = pd.Series([pd.notna(p) and ((exp >= p) & (exp < d)).any() for d, p in prev.items()], index=df.index)
    base = df.f1.shift().where(~roll, df.f2.shift())
    return df.f1 / base - 1, roll


# ---------------------------------------------------------------- weekly panel
def weekly_panel(df, exp, expiry_carry_in_window=False):
    both = df.dropna(subset=["vn30", "f1"])
    iso = both.index.isocalendar()
    s = pd.DatetimeIndex(both.index.to_series().groupby([iso.year.values, iso.week.values]).max().sort_values())
    first = FIRST_WEEK.isocalendar()
    s = s[[tuple(d.isocalendar())[:2] >= tuple(first)[:2] for d in s]]
    w = pd.DataFrame(index=s)
    w["f1"], w["vn30"] = df.f1.reindex(s), df.vn30.reindex(s)
    w["is_expiry"] = s.isin(exp)
    w["expiry"] = [exp[exp >= d][0] for d in s]
    w["days"] = (w.expiry - w.index.to_series()).dt.days
    w["basis"] = (w.f1 / w.vn30 - 1) * 100
    carry = w.basis * 365 / w.days.clip(lower=5)
    w["carry"] = carry.where(~w.is_expiry)

    def zscore(col, window_col):
        hist = window_col.shift().rolling(52, min_periods=26)
        return (col - hist.mean()) / hist.std(), hist.mean(), hist.std()

    win = carry if expiry_carry_in_window else w.carry
    w["z"], w["carry_mean"], w["carry_sd"] = zscore(w.carry, win)
    raw = w.basis.where(~w.is_expiry)
    w["z_raw"] = zscore(raw, w.basis if expiry_carry_in_window else raw)[0]

    ret, nxt, roll_wk = [], [], []
    for i, d in enumerate(s):
        if i + 1 == len(s):
            ret.append(np.nan); nxt.append(pd.NaT); roll_wk.append(False); continue
        e = s[i + 1]
        link = df.ret[(df.index > d) & (df.index <= e)]
        ret.append(np.prod(1 + link.values) - 1 if link.notna().all() else np.nan)
        nxt.append(e)
        roll_wk.append(bool(((exp > d) & (exp <= e)).any()))
    w["next_s"], w["ret"], w["expiry_in_hold"] = nxt, ret, roll_wk
    return w


# ---------------------------------------------------------------- statistics
def nw_ols(y, x=None, lags=4):
    """OLS with Newey-West (Bartlett) t. x=None gives the t of the mean. Returns (coef, t)."""
    y = np.asarray(y, float)
    X = np.ones((len(y), 1)) if x is None else np.column_stack([np.ones(len(y)), np.asarray(x, float)])
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    g = X * (y - X @ b)[:, None]
    S = g.T @ g
    for L in range(1, lags + 1):
        G = g[L:].T @ g[:-L]
        S += (1 - L / (lags + 1)) * (G + G.T)
    V = XtXi @ S @ XtXi
    return b[-1], b[-1] / np.sqrt(V[-1, -1])


def strategy(w, pos_raw, bp=BASE_BP, flat_cost=True):
    """Weekly gross, cost units and net on the path from the first to the last valid week."""
    valid = w.z.notna() & w.ret.notna()
    if flat_cost:
        a, b = np.flatnonzero(valid.values)[[0, -1]]
        path = w.iloc[a:b + 1]
    else:
        path = w[valid]
    ok = valid.reindex(path.index)
    pos = pos_raw.reindex(path.index).where(ok, 0.0).fillna(0.0)
    dpos = pos.diff()
    dpos.iloc[0] = pos.iloc[0]
    units = dpos.abs() / 2 + ((pos != 0) & path.expiry_in_hold).astype(float)
    gross = pos * path.ret.where(ok, 0.0)
    return pd.DataFrame(dict(pos=pos, gross=gross, units=units, net=gross - bp * 1e-4 * units, valid=ok))


def perf(st):
    n = len(st)
    out = dict(weeks=n)
    for k in ("gross", "net"):
        x = st[k]
        out[f"{k}_total_pct"] = 100 * ((1 + x).prod() - 1)
        out[f"{k}_ann_pct"] = 100 * x.mean() * 52
        out[f"{k}_sharpe"] = x.mean() / x.std() * np.sqrt(52)
    out["t_gross"] = nw_ols(st.gross)[1]
    out["t_net"] = nw_ols(st.net)[1]
    out["breakeven_bp"] = st.gross.mean() / st.units.mean() * 1e4 if st.units.mean() else np.nan
    return out


def evaluate(w, zcol="z", position="sign", keep=None, flat_cost=True, bp=BASE_BP):
    w = w.assign(z=w[zcol])
    pos = -np.sign(w.z) if position == "sign" else -w.z.clip(-2, 2) / 2
    st = strategy(w, pos, bp, flat_cost)
    v = w[w.z.notna() & w.ret.notna()]
    if keep is not None:
        v, st = v[keep.reindex(v.index)], st[keep.reindex(st.index)]
    half = len(v) // 2
    res = dict(n_valid=len(v))
    for name, part in (("full", v), ("h1", v.iloc[:half]), ("h2", v.iloc[half:])):
        res[f"slope_{name}_bp"], res[f"t_{name}"] = nw_ols(part.ret, part.z)
        res[f"slope_{name}_bp"] *= 1e4
    res.update(perf(st))
    res["verdict"] = "PASS" if res["slope_h1_bp"] < 0 and res["slope_h2_bp"] < 0 and res["t_net"] >= 1.5 else "KILL"
    return res, v, st


# ---------------------------------------------------------------- charts
BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e5e4e0"


def style():
    plt.rcParams.update({"figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "axes.edgecolor": GRID,
                         "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": .6, "text.color": INK,
                         "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                         "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
                         "savefig.dpi": 160, "legend.frameon": False, "figure.figsize": (9, 4.2)})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name)
    plt.close(fig)


def charts(w, v, st, costs, by_year):
    style()
    fig, ax = plt.subplots()
    lo, hi = w.carry_mean - w.carry_sd, w.carry_mean + w.carry_sd
    ax.fill_between(w.index, lo, hi, color=BLUE, alpha=.15, lw=0, label="trailing 52w mean ± 1 sd")
    ax.plot(w.index, w.carry_mean, color=MUTED, lw=1, label="trailing mean")
    ax.plot(w.index, w.carry, color=BLUE, lw=1.2, label="carry")
    ax.set(title="Annualised carry of VN30F1M over VN30", ylabel="% a year")
    ax.legend(ncol=3, loc="upper right")
    ax.set_ylim(top=110)
    save(fig, "1_carry_band.png")

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.scatter(v.z, v.ret * 100, s=14, color=BLUE, alpha=.55, lw=0)
    b, a = np.polyfit(v.z, v.ret * 100, 1)
    xs = np.array([v.z.min(), v.z.max()])
    ax.plot(xs, a + b * xs, color=ORANGE, lw=2)
    ax.set(title=f"z of carry vs next-week return (slope {b*100:.1f} bp per 1 z, n={len(v)})",
           xlabel="z", ylabel="next-week return, %")
    save(fig, "2_z_vs_return.png")

    bh = strategy(w.assign(z=w.z), pd.Series(1.0, index=w.index))
    fig, ax = plt.subplots()
    for series, col, lab in ((st.net, BLUE, "strategy, net of 3.3 bp"), (bh.net, ORANGE, "buy-and-hold, net of 3.3 bp")):
        c = 100 * ((1 + series).cumprod() - 1)
        ax.plot(c.index, c, color=col, lw=2, label=lab)
    ax.axhline(0, color=MUTED, lw=.8)
    ax.set(title="Cumulative net return (compounded weekly)", ylabel="%")
    ax.legend()
    save(fig, "3_cumulative_net.png")

    fig, axes = plt.subplots(1, 2)
    for ax, col, title in ((axes[0], "net_ann_pct", "Net return, % a year"), (axes[1], "t_net", "t_net (HAC)")):
        ax.plot(costs.bp, costs[col], color=BLUE, lw=2, marker="o", ms=7)
        ax.axhline(0, color=MUTED, lw=.8)
        ax.set(title=title, xlabel="round-trip cost, bp", xticks=costs.bp)
        for x, y in zip(costs.bp, costs[col]):
            ax.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, 7), ha="center", color=MUTED)
        ax.margins(y=.25)
    axes[1].axhline(1.5, color=INK, lw=1, ls="--")
    axes[1].annotate("kill line 1.5", (0, 1.5), textcoords="offset points", xytext=(0, 4), color=MUTED)
    save(fig, "4_cost_sensitivity.png")

    fig, ax = plt.subplots()
    ax.bar(by_year.year.astype(str), by_year.slope_bp, color=BLUE, width=.65)
    ax.axhline(0, color=INK, lw=.8)
    ax.set(title="Slope of next-week return on z, by year of signal (negative = as expected)", ylabel="bp per 1 z")
    lim = by_year.slope_bp.abs().max() * 1.3
    ax.set_ylim(-lim, lim)
    for i, r in by_year.iterrows():
        ax.annotate(f"n={int(r.n)}", (i, r.slope_bp), textcoords="offset points", ha="center",
                    xytext=(0, 4 if r.slope_bp >= 0 else -11), color=MUTED, fontsize=8)
    save(fig, "5_slope_by_year.png")


# ---------------------------------------------------------------- main
def main():
    OUT.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
    df, checks, mism = load()
    df["f2"], level, retdiv = screen_f2(df)
    exp = expiries(df.index)
    df["ret"], df["roll"] = daily_returns(df, exp)
    w = weekly_panel(df, exp)
    base, v, st = evaluate(w)

    checks.to_csv(OUT / "data_crosscheck.csv", index=False)
    mism.to_csv(OUT / "data_mismatches.csv", index=False)
    df.to_csv(OUT / "daily_panel.csv", index_label="date")
    w.to_csv(OUT / "weekly_panel.csv", index_label="s")
    st.to_csv(OUT / "weekly_strategy.csv", index_label="s")

    costs = pd.DataFrame([dict(bp=c, **evaluate(w, bp=c)[0]) for c in (0, 2.3, 3.3, 5.3)])
    costs.to_csv(OUT / "cost_sensitivity.csv", index=False)

    covid = pd.Series(~((w.index >= "2020-03-01") & (w.index <= "2020-05-31")), index=w.index)
    rob = {"baseline": base,
           "raw basis": evaluate(w, "z_raw")[0],
           "continuous position": evaluate(w, position="cont")[0],
           "without Mar-May 2020": evaluate(w, keep=covid)[0],
           "without roll weeks": evaluate(w, keep=~w.expiry_in_hold)[0],
           "without weeks before 2018-11-21": evaluate(w, keep=pd.Series(w.index >= "2018-11-21", index=w.index))[0]}
    rob = pd.DataFrame(rob).T
    rob.to_csv(OUT / "robustness.csv", index_label="variant")

    bh = strategy(w, pd.Series(1.0, index=w.index))
    pd.DataFrame([perf(bh)]).to_csv(OUT / "buy_and_hold.csv", index=False)

    rng = np.random.default_rng(20261229)
    sims = []
    for _ in range(1000):
        z = v.z.values.copy(); rng.shuffle(z)
        ws = w.copy()
        ws.loc[v.index, "z"] = z
        s = strategy(ws, -np.sign(ws.z))
        sims.append((nw_ols(v.ret, z)[0] * 1e4, nw_ols(s.net)[1], 52 * 100 * s.net.mean()))
    sims = pd.DataFrame(sims, columns=["slope_bp", "t_net", "net_ann_pct"])
    sims.to_csv(OUT / "placebo.csv", index=False)
    placebo = dict(share_slope_le_actual=float((sims.slope_bp <= base["slope_full_bp"]).mean()),
                   share_tnet_ge_actual=float((sims.t_net >= base["t_net"]).mean()),
                   share_netret_ge_actual=float((sims.net_ann_pct >= base["net_ann_pct"]).mean()))

    by_year = pd.DataFrame([dict(year=y, n=len(g), slope_bp=nw_ols(g.ret, g.z)[0] * 1e4, t=nw_ols(g.ret, g.z)[1])
                            for y, g in v.groupby(v.index.year) if len(g) >= 8])
    by_year.to_csv(OUT / "slope_by_year.csv", index=False)

    # Sensitivity to choices the rules leave open (not part of the pre-registered robustness)
    sens = {"baseline": base,
            "dropped weeks not flat (valid weeks only)": evaluate(w, flat_cost=False)[0],
            "expiry carry kept in trailing window": evaluate(weekly_panel(df, exp, True))[0]}
    alt = w.copy()
    alt["expiry_in_hold"] = [pd.notna(n) and bool(((exp >= d) & (exp < n)).any()) for d, n in zip(w.index, w.next_s)]
    sens["expiry window [s, next s)"] = evaluate(alt)[0]
    d2 = df.copy(); d2["f2"] = d2.f2_raw
    d2["ret"] = daily_returns(d2, exp)[0]
    sens["no second-month screen"] = evaluate(weekly_panel(d2, exp))[0]
    d3 = df.copy(); d3["f2"] = d3.f2.mask((d3.f2_raw / d3.f1 - 1).abs().isna(), d3.f2_raw)
    d3["ret"] = daily_returns(d3, exp)[0]
    sens["second month kept when front missing"] = evaluate(weekly_panel(d3, exp))[0]
    d4 = df.copy()
    d4.loc[d4.index != BAD_F1, "f1"] = d4.f1.where(d4.f1.isna(), fetch("VN30F1M").reindex(d4.index))
    d4["vn30"] = d4.vn30.where(d4.vn30.isna(), fetch("VN30").reindex(d4.index))
    d4["f2"] = screen_f2(d4)[0]
    d4["ret"] = daily_returns(d4, exp)[0]
    sens["API prices instead of repo for VN30 and F1M"] = evaluate(weekly_panel(d4, exp))[0]
    # 2021-04-29 has no futures bar in either source; bridge it instead of dropping the week.
    d5 = df.drop(pd.Timestamp("2021-04-29"))
    d5["ret"] = daily_returns(d5, exp)[0]
    sens["bridge the 2021-04-29 gap"] = evaluate(weekly_panel(d5, exp))[0]
    pd.DataFrame(sens).T.to_csv(OUT / "sensitivity.csv", index_label="choice")

    charts(w, v, st, costs, by_year)

    on_exp = df.index.isin(exp)
    missing = w[w.z.notna() & w.ret.isna() & w.next_s.notna()]
    info = dict(baseline=base, placebo=placebo, buy_and_hold=perf(bh),
                first_valid=str(v.index[0].date()), last_valid=str(v.index[-1].date()),
                h1_end=str(v.index[len(v) // 2 - 1].date()), h2_start=str(v.index[len(v) // 2].date()),
                sampling_weeks=len(w), expiry_signal_drops=int(w.is_expiry.sum()),
                weeks_missing_return=[str(d.date()) for d in missing.index],
                f2_screened_level=int(level.sum()), f2_screened_ret=int((retdiv & ~level).sum()),
                expiry_days=int(on_exp.sum()),
                expiry_days_f2_missing=[str(d.date()) for d in df.index[on_exp & df.f2.isna()]],
                days_missing_vn30=int(df.vn30.isna().sum()), days_missing_f1=int(df.f1.isna().sum()),
                shifted_expiries=[str(e.date()) for e in exp if e.weekday() != 3],
                last_data=str(df.f1.dropna().index[-1].date()))
    (OUT / "summary.json").write_text(json.dumps(info, indent=2, default=float))

    pd.set_option("display.width", 250, "display.max_columns", 40)
    for title, t in (("crosscheck", checks), ("costs", costs.round(3)), ("robustness", rob),
                     ("by year", by_year.round(2)), ("sensitivity", pd.DataFrame(sens).T)):
        print(f"\n== {title}\n{t.to_string()}")
    print("\n" + json.dumps(info, indent=2, default=float))


if __name__ == "__main__":
    sys.exit(main())
