"""Run RULES.md. Writes results/{summary.json, variants.csv, events.csv, monthly.csv}.

Pre-registered pass rule (all on the monthly excess series, 15.4 bp): mean > 0 with Newey-West(6) t >= 2;
mean > 0 in both halves; mean > 0 at 30 and 40 bp; mean > 0 without the best 5% of months.
Under 100 trades: no verdict. Usage: python3 backtest.py"""
import glob, json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA, RES = HERE / "data", HERE / "results"
sys.path.insert(0, str(HERE.parent / "insider_purchases"))
from common import hose_rows, hose_time, ticker_of  # noqa: E402

CUT, START = pd.Timestamp("2026-11-17"), pd.Timestamp("2008-01-01")

def load():
    """Panels (session x ticker) on the VN-Index calendar, plus eligibility and benchmark."""
    ix = pd.read_csv(DATA / "prices" / "VNINDEX.csv", parse_dates=["date"]).set_index("date")
    cal = ix.index[ix.index <= CUT]
    span = {}
    for r in hose_rows():
        s, ts = ticker_of(r), r.get("postedDate") or r.get("publishFrom")
        if s and ts:
            d = pd.Timestamp(hose_time(ts if ts < 1e11 else ts / 1000)).normalize()
            a, b = span.get(s, (d, d))
            span[s] = (min(a, d), max(b, d))
    cols = {k: {} for k in ("close", "volume", "value")}
    for s in span:
        f = DATA / "prices" / f"{s}.csv"
        if not f.exists():
            continue
        p = pd.read_csv(f, parse_dates=["date"])
        p = p[(p.date <= CUT) & (p.volume > 0) & (p.close > 0)].set_index("date")
        if len(p):
            # amendments 1-2: VCI traded value is empty before 2022-09-15 and far too small to 2024-07-19;
            # up to then use adjusted close x volume (VND million)
            p["value"] = p.value.where((p.value > 0) & (p.index >= "2024-07-22"), p.close * p.volume / 1e6)
            for k in cols:
                cols[k][s] = p[k].reindex(cal)
    close, volume, value = (pd.DataFrame(cols[k], index=cal) for k in ("close", "volume", "value"))
    on = pd.DataFrame({s: (cal >= span[s][0]) & (cal <= span[s][1] + pd.Timedelta(days=180)) for s in close}, index=cal)
    med = value.fillna(0).rolling(60).median().shift(1)
    elig = on & (med >= 1000)                                  # VND million
    ret = close / close.shift(1) - 1
    bench = ret.where(elig & (ret.abs() <= 0.16)).mean(axis=1)
    vni = (ix.close / ix.close.shift(1) - 1).reindex(cal)
    return cal, close, volume, value, elig, bench.fillna(0), vni.fillna(0)

def events(kind):
    e = pd.DataFrame(json.load(open(DATA / "events.json")))
    if kind == "cash":
        e = e[e.eventCode == "DIV"]
    else:
        e = e[(e.eventCode == "ISS") & e.eventTitleVi.fillna("").str.contains("Cổ tức bằng Cổ phiếu|Cổ phiếu thưởng", case=False)]
    e = e.assign(pub=pd.to_datetime(e.publicDate.str[:10], errors="coerce"),
                 ex=pd.to_datetime(e.exrightDate.str[:10], errors="coerce"),
                 dps=pd.to_numeric(e.get("valuePerShare"), errors="coerce").fillna(0))
    e = e.dropna(subset=["pub", "ex"])
    e = e.groupby(["ticker", "ex"], as_index=False).agg(pub=("pub", "min"), dps=("dps", "sum"))
    e = e[(e.pub < e.ex) & (e.ex <= e.pub + pd.Timedelta(days=90)) & (e.ex >= START)]
    return e.sort_values(["ex", "ticker"]).reset_index(drop=True)

def limit(d):
    return 0.045 if d < pd.Timestamp("2013-01-15") else 0.065

def trades(d, ev, through=False):
    cal, close, volume, value, elig = d[:5]
    out, drops = [], {}
    def drop(k):
        drops[k] = drops.get(k, 0) + 1
    for r in ev.itertuples():
        s = r.ticker
        if s not in close:
            drop("not in HOSE price set"); continue
        x = cal.searchsorted(r.ex)
        if x >= len(cal) or x < 1:
            drop("ex-date after cut-off"); continue
        a = max(cal.searchsorted(r.pub, side="right"), x - 15, 1)
        b = x if through else x - 1
        need = 3 if cal[min(a, len(cal) - 1)] < pd.Timestamp("2022-08-29") else 2
        if (x - 1) - a < need:
            drop("too little time before ex-date"); continue
        c = close[s].to_numpy()
        if not elig[s].iat[a]:
            drop("not eligible (liquidity or listing)"); continue
        if not np.isfinite(c[a]):
            drop("no trade on entry day"); continue
        prev = close[s].iloc[:a].dropna()
        if not len(prev):
            drop("no prior price"); continue
        if c[a] / prev.iat[-1] - 1 >= limit(cal[a]):
            drop("entry close at ceiling"); continue
        j, delayed = b, False
        while j < len(cal):
            if np.isfinite(c[j]):
                last = close[s].iloc[:j].dropna().iat[-1]
                if c[j] / last - 1 > -limit(cal[j]):
                    break
            j, delayed = j + 1, True
        if j == len(cal):
            j = int(np.flatnonzero(np.isfinite(c))[-1])
        px = value[s].iat[a] * 1e6 / volume[s].iat[a]
        y = r.dps / px if px > 0 else np.nan
        gross = c[j] / c[a] - 1 - (0.05 * y if through else 0)
        out.append(dict(ticker=s, published=r.pub, ex_date=r.ex, a=a, b=j, entry=cal[a], exit=cal[j],
                        dps=r.dps, div_yield=y, gross=gross, sessions=j - a, delayed=delayed))
    return pd.DataFrame(out), drops

def series(d, t, cost, bench):
    """Daily equal-weight excess of open positions, summed by month."""
    cal, close = d[0], d[1]
    tot, n = np.zeros(len(cal)), np.zeros(len(cal))
    for r in t.itertuples():
        c = close[r.ticker].iloc[r.a:r.b + 1].ffill().to_numpy()
        x = c[1:] / c[:-1] - 1 - bench.to_numpy()[r.a + 1:r.b + 1]
        x[0] -= 0.00027                                   # buy commission
        x[-1] -= cost - 0.00027                           # sell commission and tax
        tot[r.a + 1:r.b + 1] += x
        n[r.a + 1:r.b + 1] += 1
    day = pd.Series(np.divide(tot, n, out=np.zeros_like(tot), where=n > 0), index=cal)
    first = cal[t.a.min() + 1]
    m = day[day.index >= first].resample("MS").sum()
    openpos = pd.Series(n, index=cal)[cal >= first]
    return m, openpos

def nw_t(x, lags=6):
    x = np.asarray(x, float)
    u, n = x - x.mean(), len(x)
    v = u @ u / n + sum(2 * (1 - l / (lags + 1)) * (u[l:] @ u[:-l]) / n for l in range(1, lags + 1))
    return x.mean() / math.sqrt(v / n)

def stats(d, t, cost=0.00154, bench=None):
    if len(t) < 2:
        return dict(n=len(t))
    bench = d[5] if bench is None else bench
    m, openpos = series(d, t, cost, bench)
    h = len(m) // 2
    k = math.ceil(0.05 * len(m))
    cum = np.concatenate([[1], np.cumprod(1 + bench.to_numpy())])
    per = t.gross.to_numpy() - (cum[t.b.to_numpy() + 1] / cum[t.a.to_numpy() + 1] - 1) - cost
    return dict(n=len(t), months=len(m), mean_month=m.mean(), t_nw=nw_t(m), half1=m.iloc[:h].mean(), half2=m.iloc[h:].mean(),
                no_best5=np.sort(m.to_numpy())[:-k].mean(), mean_trade=per.mean(), median_trade=np.median(per),
                hit=(per > 0).mean(), sessions=t.sessions.mean(), open_median=openpos.median())

def main():
    RES.mkdir(exist_ok=True)
    d = load()
    t, drops = trades(d, events("cash"))
    main_, s30, s40 = stats(d, t), stats(d, t, 0.003), stats(d, t, 0.004)
    conds = dict(c1_mean_t=main_["mean_month"] > 0 and main_["t_nw"] >= 2,
                 c2_halves=main_["half1"] > 0 and main_["half2"] > 0,
                 c3_costs=s30["mean_month"] > 0 and s40["mean_month"] > 0,
                 c4_no_best=main_["no_best5"] > 0)
    verdict = "NO VERDICT" if len(t) < 100 else ("PASS" if all(conds.values()) else "KILL")
    rows = [("main 15.4bp", main_), ("30bp", s30), ("40bp", s40), ("info: vs VN-Index", stats(d, t, bench=d[6]))]
    hi = t[t.div_yield >= t.div_yield.quantile(2 / 3)]
    rows += [("info: top third by yield", stats(d, hi)),
             ("info: stock dividends and bonus shares", stats(d, trades(d, events("stock"))[0])),
             ("info: hold through ex-date, 5% tax", stats(d, trades(d, events("cash"), through=True)[0]))]
    v = pd.DataFrame([dict(variant=k, **x) for k, x in rows])
    v.to_csv(RES / "variants.csv", index=False, float_format="%.6f")
    m, _ = series(d, t, 0.00154, d[5])
    m.rename("excess").to_csv(RES / "monthly.csv", index_label="month", float_format="%.6f")
    cum = np.concatenate([[1], np.cumprod(1 + d[5].to_numpy())])
    out = t.assign(benchmark=cum[t.b + 1] / cum[t.a + 1] - 1)
    out["net_excess"] = out.gross - out.benchmark - 0.00154
    out.drop(columns=["a", "b", "gross", "dps", "div_yield"]).to_csv(RES / "events.csv", index=False, float_format="%.6f")   # no prices
    info = dict(verdict=verdict, conditions={k: bool(x) for k, x in conds.items()}, main=main_, drops=drops,
                tickers_with_prices=d[1].shape[1], delayed_exits=int(t.delayed.sum()))
    (RES / "summary.json").write_text(json.dumps(info, indent=1, default=float))
    print(json.dumps(info, indent=1, default=float))
    print(v.to_string(index=False, float_format=lambda x: f"{x:.5f}"))

if __name__ == "__main__":
    main()
