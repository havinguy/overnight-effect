"""Run edge 11's RULES.md, reusing edge 5's data and code. Writes results/{summary.json,variants.csv,events.csv,monthly.csv}.
Pre-registered pass rule (monthly series, weight 1/max(open,5), 15.4 bp): mean > 0 with Newey-West(6) t >= 2;
mean > 0 in both halves; mean > 0 at 30 and 40 bp; mean > 0 without the best 5% of months.
Under 100 trades: NO VERDICT. Usage: python3 backtest.py"""
import json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "edge05_dividend_runup"))
import backtest as E5  # noqa: E402

RES = HERE / "results"

def trades(d, ev, hold=10, before=False):
    cal, close, volume, value, elig = d[:5]
    out, drops = [], {}
    def drop(k):
        drops[k] = drops.get(k, 0) + 1
    for r in ev.itertuples():
        s = r.ticker
        if s not in close:
            drop("not in HOSE price set"); continue
        x = cal.searchsorted(r.ex)
        if before:                       # ends at the last close before the notice date
            b = cal.searchsorted(r.pub, side="left") - 1
            a = b - hold
        else:
            a = cal.searchsorted(r.pub, side="right")
            b = a + hold
        if a < 1 or b >= len(cal):
            drop("window outside data"); continue
        if not before and x <= b:
            drop("ex-date inside holding window"); continue
        c = close[s].to_numpy()
        if not elig[s].iat[a]:
            drop("not eligible (liquidity or listing)"); continue
        if not np.isfinite(c[a]):
            drop("no trade on entry day"); continue
        prev = close[s].iloc[:a].dropna()
        if not len(prev):
            drop("no prior price"); continue
        if not before and c[a] / prev.iat[-1] - 1 >= E5.limit(cal[a]):
            drop("entry close at ceiling"); continue
        j, delayed = b, False
        while j < len(cal):
            if np.isfinite(c[j]) and c[j] / close[s].iloc[:j].dropna().iat[-1] - 1 > -E5.limit(cal[j]):
                break
            j, delayed = j + 1, True
        if j == len(cal):
            j = int(np.flatnonzero(np.isfinite(c))[-1])
        out.append(dict(ticker=s, published=r.pub, ex_date=r.ex, a=a, b=j, entry=cal[a], exit=cal[j],
                        gross=c[j] / c[a] - 1, sessions=j - a, delayed=delayed))
    return pd.DataFrame(out), drops

def series(d, t, cost, slots=5):
    cal, close, bench = d[0], d[1], d[5].to_numpy()
    tot, n = np.zeros(len(cal)), np.zeros(len(cal))
    for r in t.itertuples():
        c = close[r.ticker].iloc[r.a:r.b + 1].ffill().to_numpy()
        x = c[1:] / c[:-1] - 1 - bench[r.a + 1:r.b + 1]
        x[0] -= 0.00027
        x[-1] -= cost - 0.00027
        tot[r.a + 1:r.b + 1] += x
        n[r.a + 1:r.b + 1] += 1
    day = pd.Series(tot / np.maximum(n, slots), index=cal)
    return day[day.index >= cal[t.a.min() + 1]].resample("MS").sum()

def per_trade(d, t, cost):
    cum = np.concatenate([[1], np.cumprod(1 + d[5].to_numpy())])
    return t.gross.to_numpy() - (cum[t.b.to_numpy() + 1] / cum[t.a.to_numpy() + 1] - 1) - cost

def stats(d, t, cost=0.00154, slots=5):
    if len(t) < 2:
        return dict(n=len(t))
    m = series(d, t, cost, slots)
    h, k = len(m) // 2, math.ceil(0.05 * len(m))
    per = per_trade(d, t, cost)
    u = pd.Series(per - per.mean()).groupby(t.entry.dt.strftime("%Y-%m").to_numpy()).sum()
    tc = per.mean() / (math.sqrt(len(u) / (len(u) - 1) * (u ** 2).sum()) / len(per))
    return dict(n=len(t), months=len(m), mean_month=m.mean(), t_nw=E5.nw_t(m), half1=m.iloc[:h].mean(), half2=m.iloc[h:].mean(),
                no_best5=np.sort(m.to_numpy())[:-k].mean(), mean_trade=per.mean(), t_trade=tc,
                median_trade=np.median(per), hit=(per > 0).mean())

def main():
    RES.mkdir(exist_ok=True)
    d = E5.load()
    ev = E5.events("cash")
    t, drops = trades(d, ev)
    main_, s30, s40 = stats(d, t), stats(d, t, 0.003), stats(d, t, 0.004)
    conds = dict(c1_mean_t=main_["mean_month"] > 0 and main_["t_nw"] >= 2,
                 c2_halves=main_["half1"] > 0 and main_["half2"] > 0,
                 c3_costs=s30["mean_month"] > 0 and s40["mean_month"] > 0,
                 c4_no_best=main_["no_best5"] > 0)
    verdict = "NO VERDICT" if len(t) < 100 else ("PASS" if all(conds.values()) else "KILL")
    rows = [("main 15.4bp", main_), ("30bp", s30), ("40bp", s40),
            ("info: stock dividends and bonus shares", stats(d, trades(d, E5.events("stock"))[0])),
            ("info: 5 sessions", stats(d, trades(d, ev, 5)[0])),
            ("info: 20 sessions", stats(d, trades(d, ev, 20)[0])),
            ("info: 10 sessions before notice (not tradable)", stats(d, trades(d, ev, 10, before=True)[0])),
            ("info: equal-weight series", stats(d, t, slots=1))]
    v = pd.DataFrame([dict(variant=k, **x) for k, x in rows])
    v.to_csv(RES / "variants.csv", index=False, float_format="%.6f")
    series(d, t, 0.00154).rename("excess").to_csv(RES / "monthly.csv", index_label="month", float_format="%.6f")
    out = t.assign(net_excess=per_trade(d, t, 0.00154))
    out.drop(columns=["a", "b", "gross"]).to_csv(RES / "events.csv", index=False, float_format="%.6f")
    info = dict(verdict=verdict, conditions={k: bool(x) for k, x in conds.items()}, main=main_, drops=drops,
                delayed_exits=int(t.delayed.sum()))
    (RES / "summary.json").write_text(json.dumps(info, indent=1, default=float))
    print(json.dumps(info, indent=1, default=float))
    print(v.to_string(index=False, float_format=lambda x: f"{x:.5f}"))

if __name__ == "__main__":
    main()
