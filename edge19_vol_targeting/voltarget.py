#!/usr/bin/env python3
"""Edge 19: volatility targeting on VN30F1M. Rules: RULES.md (commit abc41d8).
Run from the repo root: python3 edge19_vol_targeting/voltarget.py
Vendor file goes to the git-ignored raw/ folder (downloaded if missing)."""
import json, urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW, OUT = HERE / "raw", HERE / "results"
CAP, BAD = pd.Timestamp("2026-11-17"), pd.Timestamp("2020-05-21")
SIDE, FEE, MULT, IM = 1.6e-4, 100_000, 100_000, 0.17


def load():
    """Same series and roll handling as edge 1."""
    cols = ["date", "open", "close"]
    d = pd.concat([pd.read_csv(ROOT / "results" / f, parse_dates=["date"], usecols=cols)
                   for f in ("level_c_equity_curves.csv", "futures_roll_gap_inserted_rows.csv")])
    d = d.set_index("date").sort_index()
    d = d[d.index <= CAP]
    assert not d.index.duplicated().any()
    d.loc[d.index == BAD, "close"] = np.nan
    p = RAW / "VN30F2M.json"
    if not p.exists():
        url = ("https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol=VN30F2M"
               "&from=1483228800&to=1794960000")
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            RAW.mkdir(exist_ok=True)
            p.write_bytes(r.read())
    j = json.loads(p.read_bytes())
    f2 = pd.Series(j["c"], index=(pd.to_datetime(j["t"], unit="s") + pd.Timedelta(hours=7)).normalize(), dtype=float)
    f2 = f2[f2.index <= CAP].reindex(d.index)
    bad = ((f2 / d.close - 1).abs() > .03) | ((f2.pct_change(fill_method=None) - d.close.pct_change(fill_method=None)).abs() > .03)
    f2 = f2.mask(bad)
    cal, exp = d.index, []
    for m in pd.period_range(cal[0], cal[-1], freq="M"):
        first = m.to_timestamp()
        third = first + pd.Timedelta(days=(3 - first.weekday()) % 7 + 14)
        if cal[0] <= third <= cal[-1]:
            exp.append(cal[cal <= third][-1])
    d["expiry"] = d.index.isin(exp)
    roll = d.expiry.shift(fill_value=False).astype(bool)
    base = d.close.shift().where(~roll, f2.shift())
    d["prev"], d["night"], d["session"], d["cc"] = base, d.open / base - 1, d.close / d.open - 1, d.close / base - 1
    return d


def vol_and_median(d, n):
    vol = d.cc.rolling(n, min_periods=max(2, n // 2)).std()
    vol[d.cc.notna().cumsum() < n] = np.nan
    med = vol.expanding(min_periods=250).median()
    return vol, med


def weights(d, n=20, binary=False):
    """Weight held after each close's decision (NaN before the first decision)."""
    vol, med = vol_and_median(d, n)
    if binary:
        return (vol <= med).astype(float).where(med.notna())
    want = (med / vol).clip(upper=1)
    out, held = [], np.nan
    for w in want:
        if not np.isnan(w) and (np.isnan(held) or abs(w - held) >= 0.1 - 1e-12):
            held = w
        out.append(held)
    return pd.Series(out, index=d.index)


def simulate(d, decided, start, mult=1.0):
    fee = (~pd.Series(d.index.to_period("M"), index=d.index).duplicated()) * FEE / (MULT * d.prev)
    sess = decided.shift(1).loc[start:].fillna(0.0)
    night = sess.shift(1).fillna(0.0)
    x = d.loc[start:]
    gross = (1 + night * x.night.fillna(0)) * (1 + sess * x.session.fillna(0)) - 1
    cost = mult * ((sess - sess.shift(fill_value=0.0)).abs() * SIDE + x.expiry * sess * 2 * SIDE
                   + fee.loc[start:].fillna(0))
    return pd.DataFrame(dict(night=night, sess=sess, net=gross - cost))


def alpha(y, x, lags=10):
    X = np.column_stack([np.ones(len(y)), x])
    xi = np.linalg.inv(X.T @ X)
    b = xi @ X.T @ y
    g = X * (y - X @ b)[:, None]
    S = g.T @ g
    for L in range(1, lags + 1):
        G = g[L:].T @ g[:-L]
        S += (1 - L / (lags + 1)) * (G + G.T)
    return b[0], b[0] / np.sqrt((xi @ S @ xi)[0, 0]), b[1]


def perf(r, bench):
    n, h = len(r), len(r) // 2
    sh = lambda x: x.mean() / x.std() * np.sqrt(252)
    eq = np.concatenate([[1.0], (1 + r.net).cumprod()])
    a, t, beta = (np.nan, np.nan, 1.0) if r.net.equals(bench.net) else alpha(r.net.values, bench.net.values)
    return dict(days=n, avg_weight=r.sess.mean(), mean_pct_year=r.net.mean() * 25200,
                vol_pct_year=r.net.std() * np.sqrt(252) * 100, sharpe=sh(r.net), sharpe_h1=sh(r.net[:h]),
                sharpe_h2=sh(r.net[h:]), total_pct=100 * (eq[-1] - 1),
                max_dd_pct=100 * (eq / np.maximum.accumulate(eq) - 1).min(), alpha_pct_year=a * 25200, t_alpha=t,
                beta=beta)


def run(d, n, start, mult=1.0):
    ones = pd.Series(1.0, index=d.index)
    long = simulate(d, ones, start, mult)
    rule = simulate(d, weights(d, n), start, mult)
    avg = simulate(d, ones * rule.sess.mean(), start, mult)
    return rule, long, avg


def one_contract(d, start):
    rows, years = [], {}
    for name, dec in (("low-vol only", weights(d, 20, binary=True)), ("always one contract", pd.Series(1.0, index=d.index))):
        r = simulate(d, dec, start)
        base = d.prev.loc[r.index].ffill()
        pnl = MULT * base * r.net
        # fee is charged even while flat, as in the return series
        years[name] = pnl.groupby(pnl.index.year).sum()
        for capital in (40e6, 50e6):
            eq = capital + pnl.cumsum()
            path = np.concatenate([[capital], eq])
            held = (r.sess != 0) | (r.night != 0)
            short = held & (eq.shift(fill_value=capital) < IM * MULT * base)
            rows.append(dict(rule=name, capital_million=capital / 1e6, profit_million=pnl.sum() / 1e6,
                             worst_fall_million=(path - np.maximum.accumulate(path)).min() / 1e6,
                             lowest_equity_million=path.min() / 1e6, days_below_margin=int(short.sum()),
                             time_held_pct=100 * (r.sess > 0).mean()))
    return pd.DataFrame(rows).round(1), (pd.DataFrame(years) / 1e6).round(1)


def main():
    OUT.mkdir(exist_ok=True)
    d = load()
    first = weights(d, 20).first_valid_index()
    start = d.index[d.index.get_loc(first) + 1]
    rule, long, avg = run(d, 20, start)
    table = {"vol target (20)": perf(rule, long), "constant average weight": perf(avg, long),
             "constant long": perf(long, long)}
    r2, l2, _ = run(d, 20, start, 2.0)
    table["vol target, double cost"] = perf(r2, l2)
    table["constant long, double cost"] = perf(l2, l2)
    for n in (10, 60):
        s = start if n == 10 else max(start, d.index[d.index.get_loc(weights(d, n).first_valid_index()) + 1])
        a, b, _ = run(d, n, s)
        table[f"vol target ({n})"] = perf(a, b)
        table[f"constant long, same days as ({n})"] = perf(b, b)
    t = pd.DataFrame(table).T
    base, lg, av = table["vol target (20)"], table["constant long"], table["constant average weight"]
    marks = {"1_alpha_t_ge_2": base["alpha_pct_year"] > 0 and base["t_alpha"] >= 2,
             "2_drawdown_25pct_smaller": abs(base["max_dd_pct"]) <= .75 * abs(av["max_dd_pct"]),
             "3_sharpe_higher_both_halves": base["sharpe_h1"] > lg["sharpe_h1"] and base["sharpe_h2"] > lg["sharpe_h2"],
             "4_sharpe_higher_double_cost": table["vol target, double cost"]["sharpe"] > table["constant long, double cost"]["sharpe"]}
    marks = {k: bool(v) for k, v in marks.items()}
    contract, years = one_contract(d, start)
    t.to_csv(OUT / "variants.csv", index_label="case")
    contract.to_csv(OUT / "one_contract.csv", index=False)
    years.to_csv(OUT / "one_contract_by_year.csv", index_label="year")
    yr = lambda r: (100 * r.net.groupby(r.index.year).apply(lambda x: (1 + x).prod() - 1)).round(1)
    pd.DataFrame(dict(vol_target=yr(rule), average_weight=yr(avg), constant_long=yr(long))).to_csv(
        OUT / "by_year.csv", index_label="year")
    info = dict(verdict="PASS" if all(marks.values()) else "KILL", marks=marks, first_day=str(start.date()),
                last_day=str(rule.index[-1].date()), weight_changes=int((rule.sess.diff().abs() > 0).sum()))
    (OUT / "summary.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=2))
    print(t.round(3).to_string())
    print(contract.to_string(index=False))
    print(years.to_string())


if __name__ == "__main__":
    main()
