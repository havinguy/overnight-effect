#!/usr/bin/env python3
"""Short VN30F open->close in the first session after a weekend. Rules: RULES.md (commit 9f59d12).

Run from the repo root:  python3 post_weekend_short/short.py
Uses only committed repo CSVs. The VNDirect price check downloads into the git-ignored raw/ folder
and is skipped if the host is unreachable.
"""
import json
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT, FIG, RAW = HERE / "results", HERE / "charts", HERE / "raw"
CAP, VERIFIED = pd.Timestamp("2026-11-17"), pd.Timestamp("2022-11-03")
MAIN_BP, MULT, IM, TICK = 3.2, 100_000, 0.17, 0.1
FEES_VND = 2700 + 2550
CAPITAL, MARGIN_FEE = 50_000_000, 100_000
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def load():
    cols = ["date", "open", "close"]
    a = pd.read_csv(ROOT / "results/level_c_equity_curves.csv", parse_dates=["date"], usecols=cols)
    b = pd.read_csv(ROOT / "results/futures_roll_gap_inserted_rows.csv", parse_dates=["date"], usecols=cols)
    d = pd.concat([a, b]).set_index("date").sort_index()
    assert not d.index.duplicated().any()
    d = d[d.index <= CAP]
    prev = d.index.to_series().shift()
    d["gap"] = (d.index.to_series() - prev).dt.days
    iso = d.index.isocalendar()
    week = pd.Series(list(zip(iso.year, iso.week)), index=d.index)
    first_of_week = week != week.shift()
    d["weekend"] = (d.index.weekday == 0) & (d.gap == 3) & (prev.dt.weekday == 4)
    d["long_gap"] = first_of_week & (d.gap >= 4)
    d["gross"] = (d.open - d.close) / d.open
    # formula cost: entry side priced at the open, exit side at the close
    d["formula_bp"] = 1e4 * sum(FEES_VND / (MULT * p) + 0.001 * IM / 2 + TICK / p for p in (d.open, d.close))
    return d.dropna(subset=["open", "close", "gap"])


def nw(y, x=None, lags=4):
    """OLS coefficient (last) and Newey-West t; x=None gives the mean."""
    y = np.asarray(y, float)
    X = np.ones((len(y), 1)) if x is None else np.column_stack([np.ones(len(y)), np.asarray(x, float)])
    xi = np.linalg.inv(X.T @ X)
    b = xi @ X.T @ y
    g = X * (y - X @ b)[:, None]
    S = g.T @ g
    for L in range(1, lags + 1):
        G = g[L:].T @ g[:-L]
        S += (1 - L / (lags + 1)) * (G + G.T)
    return b[-1], b[-1] / np.sqrt((xi @ S @ xi)[-1, -1])


def stats(t, cost_bp=MAIN_BP):
    """t: trades. cost_bp: flat number, or None for the per-trade price formula."""
    cost = t.formula_bp if cost_bp is None else cost_bp
    net = t.gross - cost / 1e4
    n, h = len(net), len(net) // 2
    years = (t.index[-1] - t.index[0]).days / 365.25
    mean, tstat = nw(net)
    eq = np.concatenate([[1.0], np.cumprod(1 + net.values)])
    return dict(n=n, gross_bp=t.gross.mean() * 1e4, gross_t=nw(t.gross)[1], cost_bp=float(np.mean(cost)),
                net_bp=mean * 1e4, t=tstat, h1_bp=net.iloc[:h].mean() * 1e4, h2_bp=net.iloc[h:].mean() * 1e4,
                win_pct=100 * (net > 0).mean(), total_pct=100 * (eq[-1] - 1),
                sharpe=net.mean() / net.std() * np.sqrt(n / years),
                max_dd_pct=100 * (eq / np.maximum.accumulate(eq) - 1).min())


def verdict(t):
    base, hi = stats(t), stats(t, 5.3)
    k = {"1_mean_positive_t_ge_2": base["net_bp"] > 0 and base["t"] >= 2,
         "2_both_halves_positive": base["h1_bp"] > 0 and base["h2_bp"] > 0,
         "3_positive_at_5.3bp": hi["net_bp"] > 0,
         "4_at_least_100_trades": base["n"] >= 100}
    k = {a: bool(b) for a, b in k.items()}
    return ("PASS" if all(k.values()) else "KILL"), k


def one_contract(t, cost_bp, fee):
    pnl = MULT * (t.open - t.close) - MULT * t.open * (t.formula_bp if cost_bp is None else cost_bp) / 1e4
    months = pd.period_range(t.index[0], CAP, freq="M")
    fees = pd.Series(-float(fee), index=months.to_timestamp(how="end").normalize().where(
        months.to_timestamp(how="end").normalize() <= CAP, CAP))
    flows = pd.concat([pnl, fees]).sort_index(kind="stable")
    eq = CAPITAL + flows.cumsum()
    path = np.concatenate([[CAPITAL], eq.values])
    peak = np.maximum.accumulate(path)
    before = (CAPITAL + flows.cumsum() - flows).loc[t.index]
    before = before[~before.index.duplicated()]
    short = before < IM * MULT * t.open
    return dict(cost="formula" if cost_bp is None else f"{cost_bp} bp", margin_fee_per_month=fee,
                pnl_vnd=flows.sum(), end_equity_vnd=eq.iloc[-1], min_equity_vnd=path.min(),
                max_dd_vnd=(path - peak).min(), max_dd_pct=100 * (path / peak - 1).min(),
                worst_trade_vnd=pnl.min(), best_trade_vnd=pnl.max(), months_charged=len(months) if fee else 0,
                trades_below_margin=int(short.sum())), eq


def vendor_check(d):
    path = RAW / "VN30F1M.json"
    try:
        if not path.exists():
            url = ("https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol=VN30F1M"
                   "&from=1483228800&to=1794960000")
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                                        timeout=60) as r:
                RAW.mkdir(exist_ok=True)
                path.write_bytes(r.read())
        j = json.loads(path.read_bytes())
    except OSError as e:
        print("vendor check skipped:", e)
        return None
    v = pd.DataFrame(dict(open=j["o"], close=j["c"]),
                     index=(pd.to_datetime(j["t"], unit="s") + pd.Timedelta(hours=7)).normalize())
    both = d.index.intersection(v.index)
    rows = []
    for lab, idx in (("deciding sample, weekend sessions", both[(both >= VERIFIED) & d.weekend.reindex(both).values]),
                     ("before 2022-11-03, weekend sessions", both[(both < VERIFIED) & d.weekend.reindex(both).values])):
        for c in ("open", "close"):
            diff = (v.loc[idx, c] - d.loc[idx, c]).abs()
            rows.append(dict(sample=lab, field=c, days=len(idx), differ_over_0p05=int((diff > .05).sum()),
                             max_abs_diff_points=diff.max()))
    t = d[d.weekend & (d.index >= VERIFIED)].copy()
    idx = t.index.intersection(v.index)
    alt = t.loc[idx].assign(open=v.loc[idx, "open"], close=v.loc[idx, "close"])
    alt["gross"] = (alt.open - alt.close) / alt.open
    return pd.DataFrame(rows), stats(alt)


def main():
    OUT.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
    d = load()
    dec = d[d.index >= VERIFIED]
    t = dec[dec.weekend]
    v, kills = verdict(t)

    costs = pd.DataFrame([dict(case=lab, **stats(t, c)) for lab, c in
                          (("0 bp", 0), ("3.2 bp (main)", 3.2), ("3.3 bp (DNSE)", 3.3), ("5.3 bp", 5.3),
                           ("priced per trade", None))])
    samples = pd.DataFrame([dict(sample=lab, **stats(x)) for lab, x in
                            (("deciding: 2022-11-03 on", t), ("before 2022-11-03 (unverified opens)",
                             d[d.weekend & (d.index < VERIFIED)]), ("full history", d[d.weekend]),
                             ("long gaps, deciding period", dec[dec.long_gap]),
                             ("long gaps, full history", d[d.long_gap]))])
    by_year = pd.DataFrame([dict(year=y, deciding_part=bool(g.index[-1] >= VERIFIED), **stats(g))
                            for y, g in d[d.weekend].groupby(d[d.weekend].index.year)])

    plain = dec[dec.gap == 1]
    wk = [dict(day="weekend Monday", **stats(t))]
    wk += [dict(day=n, **stats(plain[plain.index.weekday == i])) for i, n in enumerate(DAYS) if i > 0]
    other = plain[plain.index.weekday > 0]
    wk.append(dict(day="Tue-Fri pooled", **stats(other)))
    weekdays = pd.DataFrame(wk)
    both = pd.concat([t.assign(w=1.0), other.assign(w=0.0)]).sort_index()
    diff, diff_t = nw(both.gross, both.w)

    contract, curves = [], {}
    for c in (MAIN_BP, None):
        for fee in (0, MARGIN_FEE):
            row, eq = one_contract(t, c, fee)
            contract.append(row)
            curves[(c, fee)] = eq
    contract = pd.DataFrame(contract)

    for name, table in (("cost_sensitivity", costs), ("samples", samples), ("by_year", by_year),
                        ("weekdays", weekdays), ("one_contract", contract)):
        table.to_csv(OUT / f"{name}.csv", index=False)
    chk = vendor_check(d)
    if chk:
        chk[0].to_csv(OUT / "vendor_check.csv", index=False)
    info = dict(verdict=v, kill_tests=kills, baseline=stats(t), at_5p3=stats(t, 5.3),
                weekend_minus_tue_fri_bp=diff * 1e4, weekend_minus_tue_fri_t=diff_t,
                first_trade=str(t.index[0].date()), last_trade=str(t.index[-1].date()),
                expiry_day_trades=int(sum((x.weekday() == 3) for x in t.index)),
                vendor_prices_baseline=chk[1] if chk else None)
    (OUT / "summary.json").write_text(json.dumps(info, indent=2, default=float))

    plt.rcParams.update({"axes.grid": True, "grid.color": "#e5e4e0", "axes.axisbelow": True,
                         "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
                         "savefig.dpi": 160, "legend.frameon": False, "figure.figsize": (9, 4.2)})
    w = d[d.weekend]
    fig, ax = plt.subplots()
    for c, col, lab in ((0, "#52514e", "gross"), (3.2, "#2a78d6", "net 3.2 bp"), (5.3, "#eb6834", "net 5.3 bp")):
        ax.plot(w.index, 100 * ((1 + w.gross - c / 1e4).cumprod() - 1), color=col, lw=1.6, label=lab)
    ax.axvline(VERIFIED, color="#0b0b0b", ls="--", lw=1)
    ax.annotate("deciding sample starts", (VERIFIED, ax.get_ylim()[0]), xytext=(4, 6), textcoords="offset points")
    ax.set(title="Cumulative return of the weekend-session short, full history", ylabel="%")
    ax.legend()
    fig.tight_layout(); fig.savefig(FIG / "1_cumulative.png"); plt.close(fig)

    fig, ax = plt.subplots()
    colors = np.where(by_year.year >= 2023, "#2a78d6", "#b5b4ae")
    ax.bar(by_year.year.astype(str), by_year.net_bp, color=colors, width=.65)
    ax.axhline(0, color="#0b0b0b", lw=.8)
    ax.set(title="Mean net per trade by year, 3.2 bp cost (grey: not, or only partly, deciding)", ylabel="bp")
    fig.tight_layout(); fig.savefig(FIG / "2_by_year.png"); plt.close(fig)

    fig, ax = plt.subplots()
    for key, col, lab in (((3.2, 0), "#2a78d6", "3.2 bp"), ((3.2, MARGIN_FEE), "#eb6834", "3.2 bp + margin fee")):
        s = curves[key] / 1e6
        ax.plot(s.index, s, color=col, lw=1.6, label=lab)
    ax.axhline(CAPITAL / 1e6, color="#0b0b0b", lw=.8)
    ax.set(title="One contract on VND 50 million, deciding sample", ylabel="VND million")
    ax.legend()
    fig.tight_layout(); fig.savefig(FIG / "3_one_contract.png"); plt.close(fig)

    pd.set_option("display.width", 250, "display.max_columns", 30)
    for title, table in (("costs", costs), ("samples", samples), ("by year", by_year), ("weekdays", weekdays),
                         ("one contract", contract), ("vendor", chk[0] if chk else None)):
        if table is not None:
            print(f"\n== {title}\n{table.round(2).to_string(index=False)}")
    print("\n" + json.dumps(info, indent=2, default=float))


if __name__ == "__main__":
    main()
