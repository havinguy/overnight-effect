"""Run RULES.md (with amendments 1-4). Writes results/{summary.json,variants.csv,trades.csv,monthly.csv}.

Pre-registered pass rule (monthly net excess over NAV, 15.4 bp): mean > 0 with Newey-West(6) t >= 2; mean > 0 in
both halves; mean > 0 at 40 bp; mean per trade > 0 without the best 5% of trades. Under 30 trades: NO VERDICT;
under 5 years of usable NAV: PARKED. Usage: python3 backtest.py"""
import json, math
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA, RES = HERE / "data", HERE / "results"
END = pd.Timestamp("2026-11-17")

def load():
    p = pd.read_csv(DATA / "price.csv", parse_dates=["date"])
    p = p[(p.date <= END) & (p.volume > 0) & (p.close > 0)].set_index("date").close
    cal = p.index
    q = pd.read_csv(DATA / "nav.csv", parse_dates=["nav_date", "posted"]).dropna(subset=["nav"])
    own = set(q.nav_date)
    rows = []
    for r in q.sort_values("nav_date").itertuples():
        i = cal.searchsorted(r.nav_date, side="right") - 1
        if i < 0 or (cal[i] != r.nav_date and (cal[i] in own or (r.nav_date - cal[i]).days > 3)):
            continue
        day = r.posted.normalize()
        if r.posted == day:                                   # no clock time: second session after posting date
            u = cal.searchsorted(day, side="right") + 1
        else:
            k = cal.searchsorted(day)
            u = k if k < len(cal) and cal[k] == day and r.posted.hour < 14 else cal.searchsorted(day, side="right")
        rows.append((i, int(u), r.nav))
    n = pd.DataFrame(rows, columns=["i", "u", "nav"]).drop_duplicates("i", keep="first")
    return cal, p.to_numpy(float), n

def latest_usable(n, size):
    """L(s): the NAV session index of the latest-dated NAV usable at each session's close (-1 = none)."""
    L = np.full(size, -1)
    for r in n.itertuples():
        if r.u < size:
            L[r.u] = max(L[r.u], r.i)
    return np.maximum.accumulate(L)

def trade_list(cal, c, n):
    nav = dict(zip(n.i, n.nav))
    L = latest_usable(n, len(cal))
    trades, open_ = [], None
    for s in range(1, len(cal)):
        k = L[s]
        gap = c[k] / nav[k] - 1 if k >= 0 else np.nan
        if open_ is None:
            ceiling = c[s] / c[s - 1] - 1 >= 0.065
            if k >= 0 and k > L[s - 1] and gap <= -0.005 and s - k <= 5 and not ceiling:
                lag = 3 if cal[s] < pd.Timestamp("2022-08-29") else 2
                open_ = (s, k, lag)
        else:
            a, sig, lag = open_
            if (s - a >= lag and k > sig and gap >= 0) or s - a >= 20:
                trades.append((a, s, sig))
                open_ = None
    return trades

def evaluate(cal, c, n, trades, cost):
    navs = pd.Series(np.nan, index=range(len(cal)))
    navs.loc[n.i.to_numpy()] = n.nav.to_numpy()
    navs = navs.ffill().to_numpy()
    day = np.zeros(len(cal))
    per = []
    for a, b, _ in trades:
        x = c[a + 1:b + 1] / c[a:b] - navs[a + 1:b + 1] / navs[a:b]
        x[0] -= 0.00027
        x[-1] -= cost - 0.00027
        day[a + 1:b + 1] += x
        per.append(x.sum())
    first = cal[int(n.u.min())]
    m = pd.Series(day, index=cal)[cal >= first.replace(day=1)].resample("MS").sum()
    return m, np.array(per)

def nw_t(x, lags=6):
    x = np.asarray(x, float)
    u, k = x - x.mean(), len(x)
    v = u @ u / k + sum(2 * (1 - l / (lags + 1)) * (u[l:] @ u[:-l]) / k for l in range(1, lags + 1))
    return float(x.mean() / math.sqrt(v / k))

def stats(cal, c, n, trades, cost):
    m, per = evaluate(cal, c, n, trades, cost)
    h, drop = len(m) // 2, math.ceil(0.05 * len(per))
    return dict(cost_bp=round(cost * 1e4, 1), trades=len(per), months=len(m), mean_month=m.mean(), t_nw=nw_t(m),
                half1=m.iloc[:h].mean(), half2=m.iloc[h:].mean(), mean_trade=per.mean(), median_trade=np.median(per),
                hit=(per > 0).mean(), mean_trade_no_best5=np.sort(per)[:-drop].mean(),
                sessions=np.mean([b - a for a, b, _ in trades]))

def main():
    RES.mkdir(exist_ok=True)
    cal, c, n = load()
    trades = trade_list(cal, c, n)
    main_, s30, s40 = (stats(cal, c, n, trades, x) for x in (0.00154, 0.003, 0.004))
    conds = dict(c1_mean_t=main_["mean_month"] > 0 and main_["t_nw"] >= 2,
                 c2_halves=main_["half1"] > 0 and main_["half2"] > 0,
                 c3_40bp=s40["mean_month"] > 0,
                 c4_no_best=main_["mean_trade_no_best5"] > 0)
    years = (cal[n.i.max()] - cal[n.i.min()]).days / 365.25
    verdict = ("PARKED" if years < 5 else "NO VERDICT" if len(trades) < 30 else "PASS" if all(conds.values()) else "KILL")
    m, per = evaluate(cal, c, n, trades, 0.00154)
    m.rename("excess").to_csv(RES / "monthly.csv", index_label="month", float_format="%.6f")
    t = pd.DataFrame([(cal[a].date(), cal[b].date(), cal[k].date(), b - a, x) for (a, b, k), x in zip(trades, per)],
                     columns=["entry", "exit", "signal_nav_date", "sessions", "net_excess"])
    t.to_csv(RES / "trades.csv", index=False, float_format="%.6f")
    pd.DataFrame([main_, s30, s40]).to_csv(RES / "variants.csv", index=False, float_format="%.6f")
    gap = c[n.i.to_numpy()] / n.nav.to_numpy() - 1
    share = {f"{side} {th:.2%}": float(np.mean(gap <= -th if side == "below" else gap >= th))
             for side in ("below", "above") for th in (0.0025, 0.005, 0.01)}
    by_year = t.groupby(pd.to_datetime(t.entry).dt.year).net_excess.agg(["size", "mean", "sum"])
    info = dict(verdict=verdict, conditions={k: bool(v) for k, v in conds.items()}, main=main_, at_40bp=s40,
                nav_sessions=len(n), sessions=len(cal), years=years, first=str(cal[n.i.min()].date()),
                gap_share=share, by_year={int(y): r.to_dict() for y, r in by_year.iterrows()},
                usable_lag_sessions=pd.Series(n.u - n.i).value_counts().sort_index().to_dict())
    (RES / "summary.json").write_text(json.dumps(info, indent=1, default=float))
    print(json.dumps(info, indent=1, default=float))
    print(pd.DataFrame([main_, s30, s40]).to_string(index=False, float_format=lambda x: f"{x:.5f}"))

if __name__ == "__main__":
    main()
