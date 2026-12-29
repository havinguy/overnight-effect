"""Descriptive only (not part of the verdict): path risk inside the trade, ordinary-window tail, second source."""
import numpy as np
import pandas as pd

import run

mk = run.Market()


def bars(sym):
    return pd.read_csv(run.DATA / f"{sym}.csv", parse_dates=["date"]).set_index("date")


f1, f2 = bars("VN30F1M"), bars("VN30F2M")
t = pd.read_csv(run.DATA / "local" / "main_trades_with_prices.csv", parse_dates=["entry", "exit"])
rows = []
for r in t.itertuples():
    i, j = mk.cal.get_loc(r.entry), mk.cal.get_loc(r.exit)
    m = pd.Period(f"20{str(r.contract)[:2]}-{str(r.contract)[2:]}", "M")
    days = mk.cal[i + 1:j + 1]
    src = [f1 if mk.front(d) == m else f2 for d in days]
    low = min(s.low[d] for s, d in zip(src, days))
    close = min(s.close[d] for s, d in zip(src, days))
    rows.append(dict(year=r.year, worst_close_bp=(close / r.entry_px - 1) * 1e4,
                     worst_low_bp=(low / r.entry_px - 1) * 1e4, net_bp=r.net_bp))
path = pd.DataFrame(rows)
path.to_csv(run.OUT / "trade_path.csv", index=False, float_format="%.1f")
print(path.round(1).to_string(index=False))

allw = np.concatenate([run.pool(mk, mk.futures_window, y, 5) for y in range(2018, 2027)]) * 1e4 - 3.3
tail = dict(n=len(allw), mean=allw.mean(), q01=np.quantile(allw, .01), q05=np.quantile(allw, .05),
            worst=allw.min(), hit=(allw > 0).mean())
pd.DataFrame([tail]).to_csv(run.OUT / "ordinary_tail.csv", index=False, float_format="%.3f")
print({k: round(float(v), 3) for k, v in tail.items()})

# same main trade with VNDirect prices
v1, v2 = (run.load(f"vndirect_{s}") for s in ("VN30F1M", "VN30F2M"))
if v1 is not None:
    mk.f1, mk.f2 = v1, v2
    r = run.evaluate(mk, "MAIN futures 5d, VNDirect prices", mk.futures_window, range(2018, 2027))
    pd.DataFrame([r]).to_csv(run.OUT / "second_source.csv", index=False, float_format="%.4f")
    print({k: r[k] for k in ("n", "mean_net_bp", "placebo_p", "min_loo_bp")})

# Registered under "Robustness": smallest mean excess return detectable (one-sided 0.10, 80% power).
sd = pd.read_csv(run.OUT / "variants.csv").placebo_sd_bp.iloc[0]
mde = (1.2816 + 0.8416) * sd
pd.DataFrame([dict(n=9, placebo_sd_bp=sd, mde_excess_bp=mde)]).to_csv(run.OUT / "power.csv", index=False, float_format="%.1f")
print("power: mde_excess_bp", round(mde, 1))

# POST-HOC (added after the verdict, cannot change it): is it just a Jan-Feb effect?
# Same placebo, but ordinary windows restricted to January-March of the same year, outside the Tet period.
mk = run.Market()
orig_pool = run.pool


def janmar(m, fn, year, h, before=None):
    out = []
    for i in np.flatnonzero(m.cal.year == year):
        j = i + h
        if j >= len(m.cal) or m.cal[j].month > 3 or m.cal[j].year != year:
            continue
        if any(k in m.tet_days for k in range(i + 1, j + 1)):
            continue
        g, _ = fn(i, h)
        if g is not None:
            out.append(g)
    return np.array(out)


run.pool = janmar
rows = [run.evaluate(mk, "POSTHOC futures 5d vs Jan-Mar placebo", mk.futures_window, range(2018, 2027)),
        run.evaluate(mk, "POSTHOC VNINDEX 5d vs Jan-Mar placebo", mk.index_window(run.load("VNINDEX")), range(2003, 2027))]
run.pool = orig_pool
pd.DataFrame(rows).to_csv(run.OUT / "posthoc_janmar.csv", index=False, float_format="%.4f")
for r in rows:
    print({k: r[k] if isinstance(r[k], str) else round(float(r[k]), 3) for k in ("variant", "n", "mean_net_bp", "ordinary_mean_bp", "placebo_p")})

# POST-HOC data-quality sensitivity: drop bars the independent rebuild flagged as bad.
mk = run.Market()
idx = run.load("VNINDEX")
bad = pd.to_datetime(["2007-07-23", "2008-08-16"])
mk.cal = mk.cal.drop(bad)
mk.L = {y: mk.cal[mk.cal < d][-1] for y, d in run.LNY.items()}
tet = set()
for L in mk.L.values():
    i = mk.cal.get_loc(L)
    tet.update(range(i - 9, i + 11))
mk.tet_days = tet
clean = idx.drop(bad)
rows = []
for label, years in (("VNINDEX pre-launch 5d", range(2003, 2018)), ("VNINDEX full history 5d", range(2003, 2027))):
    rows.append(run.evaluate(mk, f"POSTHOC {label}, 2 bad bars removed", mk.index_window(clean), years))
rows.append(run.evaluate(mk, "POSTHOC futures 5d, 2 bad index bars removed", mk.futures_window, range(2018, 2027)))
mk.f1 = mk.f1.drop(pd.Timestamp("2020-05-21"))
rows.append(run.evaluate(mk, "POSTHOC futures 5d, also 2020-05-21 F1M bar removed", mk.futures_window, range(2018, 2027)))
pd.DataFrame(rows).to_csv(run.OUT / "posthoc_badbars.csv", index=False, float_format="%.4f")
for r in rows:
    print(r["variant"], r["n"], round(r["mean_net_bp"], 1), round(r["ordinary_mean_bp"], 1), round(r["placebo_p"], 4))
