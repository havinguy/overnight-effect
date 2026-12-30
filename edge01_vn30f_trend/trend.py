#!/usr/bin/env python3
"""Edge 1: VN30F1M short-term trend vs always long. Rules: RULES.md (commit 6a1f980).
Run from the repo root: python3 edge01_vn30f_trend/trend.py
Vendor files go to the git-ignored raw/ folder (downloaded if missing)."""
import json, sys, urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW, OUT = HERE / "raw", HERE / "results"
CAP, BAD = pd.Timestamp("2026-11-17"), pd.Timestamp("2020-05-21")
LOOKBACKS, SIDE, FEE, MULT, IM = (5, 10, 20, 40, 60), 1.6e-4, 100_000, 100_000, 0.17


def vendor_close(symbol):
    p = RAW / f"{symbol}.json"
    if not p.exists():
        url = ("https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol="
               f"{symbol}&from=1483228800&to=1794960000")
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            RAW.mkdir(exist_ok=True)
            p.write_bytes(r.read())
    j = json.loads(p.read_bytes())
    s = pd.Series(j["c"], index=(pd.to_datetime(j["t"], unit="s") + pd.Timedelta(hours=7)).normalize(), dtype=float)
    return s[s.index <= CAP]


def load():
    cols = ["date", "open", "close"]
    d = pd.concat([pd.read_csv(ROOT / "results" / f, parse_dates=["date"], usecols=cols)
                   for f in ("level_c_equity_curves.csv", "futures_roll_gap_inserted_rows.csv")])
    d = d.set_index("date").sort_index()
    d = d[d.index <= CAP]
    assert not d.index.duplicated().any()
    d.loc[d.index == BAD, "close"] = np.nan
    f2 = vendor_close("VN30F2M").reindex(d.index)
    bad = ((f2 / d.close - 1).abs() > .03) | ((f2.pct_change(fill_method=None) - d.close.pct_change(fill_method=None)).abs() > .03)
    d["f2"] = f2.mask(bad)

    cal, exp = d.index, []
    for m in pd.period_range(cal[0], cal[-1], freq="M"):
        first = m.to_timestamp()
        third = first + pd.Timedelta(days=(3 - first.weekday()) % 7 + 14)
        if third <= cal[-1] and third >= cal[0]:
            exp.append(cal[cal <= third][-1])
    d["expiry"] = d.index.isin(exp)
    d["roll"] = d.expiry.shift(fill_value=False).astype(bool)
    base = d.close.shift().where(~d.roll, d.f2.shift())
    d["prev"] = base
    d["night"] = d.open / base - 1
    d["session"] = d.close / d.open - 1
    d["cc"] = d.close / base - 1
    return d


def targets(d):
    """Position wanted at each close: long-only main, long-short, and single lookbacks."""
    ready = d.cc.notna().cumsum() >= 60
    votes = sum((d.cc.rolling(L, min_periods=1).mean() > 0).astype(int) for L in LOOKBACKS)
    out = {"main": (votes >= 3).astype(float), "long_short": np.where(votes >= 3, 1.0, -1.0),
           **{f"lookback_{L}": (d.cc.rolling(L, min_periods=1).mean() > 0).astype(float) for L in LOOKBACKS},
           "always_long": pd.Series(1.0, index=d.index)}
    return {k: pd.Series(v, index=d.index).where(ready) for k, v in out.items()}


def simulate(d, target, start, cost_mult=1.0, next_close=False):
    fee = (~pd.Series(d.index.to_period("M"), index=d.index).duplicated()) * FEE / (MULT * d.prev)
    if next_close:
        night = target.shift(2)          # held over the whole close-to-close day
        sess = night.copy()
        after_close = target.shift(1)    # held after today's close
    else:
        sess = target.shift(1)
        night = sess.shift(1)
        after_close = sess
    night, sess, after_close = (x.loc[start:].fillna(0.0) for x in (night, sess, after_close))
    x = d.loc[start:]
    night.iloc[0] = 0.0
    if next_close:
        sess = night.copy()
        gross = night * x.cc.fillna(0.0)
        prev_held = after_close.shift(fill_value=0.0)
        trade_cost = (after_close - prev_held).abs() * SIDE
    else:
        gross = (1 + night * x.night.fillna(0.0)) * (1 + sess * x.session.fillna(0.0)) - 1
        trade_cost = (sess - sess.shift(fill_value=0.0)).abs() * SIDE
    roll_cost = (x.expiry & (after_close != 0)) * 2 * SIDE
    cost = cost_mult * (trade_cost + roll_cost)
    fees = cost_mult * fee.loc[start:].fillna(0.0)
    return pd.DataFrame(dict(night=night, sess=sess, gross=gross, cost=cost, fee=fees, net=gross - cost - fees))


def nw(y, x=None, lags=10):
    """(intercept, t) of y on x with Newey-West; x=None gives the mean."""
    y = np.asarray(y, float)
    X = np.ones((len(y), 1)) if x is None else np.column_stack([np.ones(len(y)), x])
    xi = np.linalg.inv(X.T @ X)
    b = xi @ X.T @ y
    g = X * (y - X @ b)[:, None]
    S = g.T @ g
    for L in range(1, lags + 1):
        G = g[L:].T @ g[:-L]
        S += (1 - L / (lags + 1)) * (G + G.T)
    return b[0], b[0] / np.sqrt((xi @ S @ xi)[0, 0])


def stats(s, b):
    n, h = len(s), len(s) // 2
    a, t = nw(s.net, b.net.values)
    eq = np.concatenate([[1.0], (1 + s.net).cumprod()])
    return dict(days=n, alpha_bp_day=a * 1e4, alpha_pct_year=a * 25200, t_alpha=t,
                alpha_h1_bp=nw(s.net[:h], b.net.values[:h])[0] * 1e4, alpha_h2_bp=nw(s.net[h:], b.net.values[h:])[0] * 1e4,
                net_pct_year=s.net.mean() * 25200, bench_pct_year=b.net.mean() * 25200,
                sharpe=s.net.mean() / s.net.std() * np.sqrt(252), bench_sharpe=b.net.mean() / b.net.std() * np.sqrt(252),
                total_pct=100 * (eq[-1] - 1), max_dd_pct=100 * (eq / np.maximum.accumulate(eq) - 1).min(),
                time_long_pct=100 * (s.sess > 0).mean(), sides_per_year=(s.sess.diff().abs().sum()) / n * 252)


def trades(s):
    held = (s.sess > 0) | (s.night > 0)
    ids = ((s.sess > 0) & (s.sess.shift(fill_value=0) <= 0)).cumsum()
    g = (s.gross - s.cost)[held].groupby(ids[held])
    return pd.DataFrame(dict(entry=g.apply(lambda x: x.index[0].date()), last_day=g.apply(lambda x: x.index[-1].date()),
                             sessions=g.size(), net_pct=g.apply(lambda x: 100 * ((1 + x).prod() - 1))))


def one_contract(d, s, b):
    rows = []
    for name, r in (("strategy", s), ("always_long", b)):
        base = d.prev.loc[r.index].ffill()
        pnl = MULT * base * r.net
        margin = IM * MULT * base
        for capital in (40e6, 50e6):
            eq = capital + pnl.cumsum()
            path = np.concatenate([[capital], eq])
            held = (r.sess != 0) | (r.night != 0)
            short = held & (eq.shift(fill_value=capital) < margin)
            rows.append(dict(rule=name, capital_vnd=capital, end_vnd=eq.iloc[-1], min_vnd=path.min(),
                             worst_fall_vnd=(path - np.maximum.accumulate(path)).min(), worst_day_vnd=pnl.min(),
                             margin_need_first_vnd=margin.iloc[0], margin_need_max_vnd=margin.max(),
                             margin_need_last_vnd=margin.iloc[-1], days_below_margin=int(short.sum())))
    return pd.DataFrame(rows)


def index_check():
    """VN30 index before futures: fill at next close, 25 bp a side."""
    p = RAW / "VN30_index_vci.csv"
    if not p.exists():
        sys.path.insert(0, str(ROOT / "src"))
        from fetch_vci_direct import fetch
        fetch("VN30", 4000).to_csv(p, index=False)
    c = pd.read_csv(p, parse_dates=["date"]).set_index("date").close
    c = c[c.index < "2017-08-10"]
    d = pd.DataFrame(dict(cc=c.pct_change()))
    tg = targets(d)
    start = tg["main"].first_valid_index()
    res = {}
    for k in ("main", "always_long"):
        pos = tg[k].shift(2).loc[start:].fillna(0.0)
        cost = pos.diff().fillna(pos.iloc[0]).abs() * 25e-4
        res[k] = pos * d.cc.loc[start:] - cost
    s, b = res["main"].iloc[2:], res["always_long"].iloc[2:]
    a, t = nw(s, b.values)
    return dict(first=str(s.index[0].date()), last=str(s.index[-1].date()), days=len(s), net_pct_year=s.mean() * 25200,
                hold_pct_year=b.mean() * 25200, sharpe=s.mean() / s.std() * np.sqrt(252),
                hold_sharpe=b.mean() / b.std() * np.sqrt(252), alpha_pct_year=a * 25200, t_alpha=t)


def main():
    OUT.mkdir(exist_ok=True)
    d = load()
    tg = targets(d)
    start = d.index[d.index.get_loc(tg["main"].first_valid_index()) + 1]
    run = lambda k, **kw: simulate(d, tg[k], kw.pop("start", start), **kw)
    s, b = run("main"), run("always_long")
    base = stats(s, b)
    dbl = stats(run("main", cost_mult=2), run("always_long", cost_mult=2))
    tr = trades(s)
    drop = int(np.ceil(.05 * len(tr)))
    rest = tr.net_pct.sort_values(ascending=False).iloc[drop:].sum()
    marks = {"1_alpha_t_ge_2": base["alpha_bp_day"] > 0 and base["t_alpha"] >= 2,
             "2_both_halves": base["alpha_h1_bp"] > 0 and base["alpha_h2_bp"] > 0,
             "3_sharpe_above_long": base["sharpe"] > base["bench_sharpe"],
             "4_alpha_positive_double_cost": dbl["alpha_bp_day"] > 0,
             "5_positive_without_best_5pct": rest > 0}
    marks = {k: bool(v) for k, v in marks.items()}

    rows = {"main": base, "double costs": dbl,
            "fill at next close": stats(run("main", next_close=True), run("always_long", next_close=True))}
    v = pd.Timestamp("2022-11-03")
    rows["from 2022-11-03"] = stats(run("main", start=v), run("always_long", start=v))
    for k in ["long_short"] + [f"lookback_{L}" for L in LOOKBACKS]:
        rows[k] = stats(run(k), b)
    pd.DataFrame(rows).T.to_csv(OUT / "variants.csv", index_label="case")
    tr.to_csv(OUT / "trades.csv", index=False)
    yr = lambda r: r.net.groupby(r.index.year).apply(lambda x: 100 * ((1 + x).prod() - 1))
    pd.DataFrame(dict(strategy_pct=yr(s), always_long_pct=yr(b))).to_csv(OUT / "by_year.csv", index_label="year")
    oc = one_contract(d, s, b)
    oc = oc.apply(lambda c: (c / 1e6).round(1) if c.name.endswith("_vnd") else c).rename(columns=lambda c: c.replace("_vnd", "_vnd_million"))
    oc.to_csv(OUT / "one_contract.csv", index=False)
    try:
        idx = index_check()
    except Exception as e:  # information only
        idx = dict(error=str(e)[:200])
    info = dict(verdict="PASS" if all(marks.values()) else "KILL", marks=marks, baseline=base, double=dbl,
                trades=len(tr), dropped_best=drop, rest_sum_pct=rest, all_sum_pct=tr.net_pct.sum(),
                win_pct=100 * (tr.net_pct > 0).mean(), first_day=str(start.date()), last_day=str(s.index[-1].date()),
                index_check=idx, expiries_without_second_month=[str(x.date()) for x in d.index[d.expiry & d.f2.isna()]],
                missing_night=[str(x.date()) for x in d.index[1:][d.night.iloc[1:].isna()]],
                missing_session=[str(x.date()) for x in d.index[d.session.isna()]])
    (OUT / "summary.json").write_text(json.dumps(info, indent=2, default=float))
    print(json.dumps(info, indent=2, default=float))
    print(pd.DataFrame(rows).T.round(2).to_string())
    print(pd.DataFrame(dict(strategy=yr(s), long=yr(b))).round(1).to_string())
    print(oc.round(0).to_string(index=False))


if __name__ == "__main__":
    main()
