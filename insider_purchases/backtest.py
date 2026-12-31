"""Run RULES.md (with amendments) on the matched events. Writes results/*.csv and results/summary.json.

Decision rule (RULES.md section 6, fixed before any return was computed): KILL unless
(1) mean net excess at 40 bp > 0 with month-clustered t >= 2, (2) mean > 0 in both halves,
(3) mean net > 0 and post-entry gross excess >= 1/3 of (gap + post-entry). Under 300 trades: no verdict.
Usage: python3 backtest.py
"""
import datetime as dt, json
from pathlib import Path
import numpy as np
import pandas as pd
from common import DATA, HERE

RES = HERE / "results"
BAND_CHANGE = pd.Timestamp("2013-01-15")
BASE = dict(hold=20, cost=0.004, floor=1.0, one_position=True, delisted_loss=False, div_drag=0.0, drop_jumps=False, bench_prev=False, market_only=False)

def band(d):
    return 0.045 if d < BAND_CHANGE else 0.065

class Market:
    def __init__(self):
        ix = pd.read_csv(DATA / "prices" / "VNINDEX.csv", parse_dates=["date"]).set_index("date")
        self.cal = ix.index
        self.io, self.ic = ix.open.to_numpy(float), ix.close.to_numpy(float)
        self.cache = {}

    def stock(self, sym):
        """Arrays on the index calendar: open, close (NaN = no trade), ratio to previous traded close,
        matched value (VND bn, NaN = no CafeF row), and the back-adjustment factor seen in CafeF rows."""
        if sym in self.cache:
            return self.cache[sym]
        p = pd.read_csv(DATA / "prices" / f"{sym}.csv", parse_dates=["date"])
        p = p[(p.volume > 0) & (p.open > 0) & (p.close > 0)].set_index("date")
        p["prev"] = p.close.shift()
        a = p.reindex(self.cal)
        vf = DATA / "value" / f"{sym}.json"
        rows = json.loads(vf.read_text()) if vf.exists() else []
        v = pd.DataFrame(rows, columns=["Ngay", "GiaTriKhopLenh", "GiaDongCua"])
        v.index = pd.to_datetime(v.Ngay, format="%d/%m/%Y")
        value = pd.to_numeric(v.GiaTriKhopLenh.astype(str).str.replace(",", ""), errors="coerce").reindex(self.cal)
        factor = (p.close / (pd.to_numeric(v.GiaDongCua, errors="coerce") * 1000).reindex(p.index)).dropna()
        s = dict(o=a.open.to_numpy(float), c=a.close.to_numpy(float), prev=a.prev.to_numpy(float),
                 vol=a.volume.fillna(0).to_numpy(float), value=value.to_numpy(float),
                 factor=factor.reindex(self.cal).interpolate(method="nearest", limit_area="inside").ffill().bfill().to_numpy(float)
                 if len(factor) > 1 else np.full(len(self.cal), np.nan))
        self.cache[sym] = s
        return s

    def entry_index(self, published, time_known):
        day = published.normalize()
        i = self.cal.searchsorted(day)
        if i < len(self.cal) and self.cal[i] == day and not (time_known and published.hour < 9):
            i += 1
        return i

def liquidity(s, i, proxy=False):
    """Median matched value (VND bn) and days traded over the 20 sessions before i; None if rows are missing."""
    if i < 20:
        return None
    vol = s["vol"][i - 20:i]
    if proxy:       # placebo only: raw value approximated from adjusted close, factor and raw volume
        val = s["c"][i - 20:i] / s["factor"][i - 20:i] * vol / 1e9
    else:
        val = s["value"][i - 20:i]
        if np.isfinite(val).sum() < 15 or not np.isfinite(s["value"][i]):
            return None
    return float(np.median(np.nan_to_num(val))), int((vol > 0).sum())

def trade(m, sym, i, p, proxy=False):
    """Try to buy at the open of calendar day i. Returns (status, record)."""
    n = len(m.cal)
    x = i + p["hold"] - 1
    if x >= n:
        return "window not complete", None
    s = m.stock(sym)
    liq = liquidity(s, i, proxy)
    if liq is None:
        return "missing value data", None
    if not np.isfinite(s["o"][i]):
        return "no trade on entry day", None
    if not np.isfinite(s["prev"][i]):
        return "no prior price", None
    if liq[1] < 15:
        return "traded under 15 of 20 days", None
    if liq[0] < p["floor"]:
        return "below liquidity floor", None
    if s["o"][i] / s["prev"][i] - 1 >= band(m.cal[i]):
        return "open at ceiling", None
    j = x
    while j < n and not (np.isfinite(s["c"][j]) and s["c"][j] / s["prev"][j] - 1 > -band(m.cal[j])):
        j += 1
    stuck = j == n
    if stuck:                                     # never sellable again: last traded close
        j = max(k for k in range(i, n) if np.isfinite(s["c"][k]))
    gross = s["c"][j] / s["o"][i] - 1
    if stuck and p["delisted_loss"]:
        gross = -1.0
    bench = m.ic[j] / (m.ic[i - 1] if p["bench_prev"] else m.io[i]) - 1
    k = i - 1
    while not np.isfinite(s["c"][k]):
        k -= 1
    gap = (s["o"][i] / s["c"][k] - 1) - (m.io[i] / m.ic[k] - 1)
    jumps = [s["c"][t] / s["prev"][t] - 1 for t in range(i, j + 1) if np.isfinite(s["c"][t])]
    return "filled", dict(entry_i=i, exit_i=j, sched_i=x, entry=m.cal[i], exit=m.cal[j], gross=gross, bench=bench,
                          excess=gross - bench, net=gross - bench - p["cost"] - p["div_drag"] * p["hold"] / 250,
                          gap=gap, stuck=stuck, late_exit=j > x, liq=liq[0],
                          jump=any(abs(r) > band(m.cal[i]) + 0.01 for r in jumps))

def run(m, events, **kw):
    p = dict(BASE, **kw)
    trades, drops, busy = [], {}, {}
    if p["market_only"]:                     # amendment 9: drop likely share subscriptions
        flagged = events.note.fillna("").str.lower().str.contains("esop|quyền mua|phát hành|ưu đãi")
        short = (pd.to_datetime(events.end) - pd.to_datetime(events.begin)).dt.days < 10
        events = events[~(flagged | short)]
    for e in events.itertuples():
        i = m.entry_index(e.published, e.time_known)
        if p["one_position"] and i <= busy.get(e.sym, -1):
            status, rec = "ticker already held", None
        elif not (DATA / "prices" / f"{e.sym}.csv").exists():
            status, rec = "no price file", None
        elif i >= len(m.cal):
            status, rec = "window not complete", None
        else:
            status, rec = trade(m, e.sym, i, p)
        if status == "filled" and p["drop_jumps"] and rec["jump"]:
            status, rec = "dropped: move beyond band", None
        if status != "filled":
            drops[status] = drops.get(status, 0) + 1
            continue
        busy[e.sym] = rec["sched_i"]
        trades.append(dict(rec, sym=e.sym, type=e.type, name=e.name_, notice_id=int(e.notice_id), published=e.published))
    return pd.DataFrame(trades), drops

def clustered(x, groups):
    """Mean and CR1 cluster-robust t."""
    x = np.asarray(x, float)
    u = pd.Series(x - x.mean()).groupby(np.asarray(groups)).sum()
    g = len(u)
    if g < 2:
        return x.mean(), np.nan
    return x.mean(), x.mean() / (np.sqrt(g / (g - 1) * (u ** 2).sum()) / len(x))

def stats(t):
    if not len(t):
        return dict(n=0)
    mean, tstat = clustered(t.net, t.entry.dt.strftime("%Y-%m"))
    half = len(t) // 2
    t = t.sort_values(["entry", "sym"])
    return dict(n=len(t), mean_net=mean, t=tstat, median_net=t.net.median(), hit=(t.net > 0).mean(),
                half1=t.net.iloc[:half].mean(), half2=t.net.iloc[half:].mean(), gap=t.gap.mean(), post=t.excess.mean())

def calendar_time(m, t, cost):
    """Equal-weight daily excess return of open positions; Newey-West (20 lags) mean and t."""
    day = {}
    for r in t.itertuples():
        s = m.stock(r.sym)
        last = s["o"][r.entry_i]
        for k in range(r.entry_i, r.exit_i + 1):
            c = s["c"][k] if np.isfinite(s["c"][k]) else last
            bench = m.ic[k] / (m.io[k] if k == r.entry_i else m.ic[k - 1]) - 1
            day.setdefault(k, []).append(c / last - 1 - bench - (cost if k == r.entry_i else 0))
            last = c
    x = np.array([np.mean(day[k]) for k in sorted(day)])
    u, n = x - x.mean(), len(x)
    v = u @ u / n + sum(2 * (1 - l / 21) * (u[l:] @ u[:-l]) / n for l in range(1, 21))
    return dict(days=n, daily_mean=x.mean(), t_nw=x.mean() / np.sqrt(v / n), per_20d=x.mean() * 20)

def placebo(m, t, draws=500, seed=20261229):
    rng = np.random.default_rng(seed)
    pools = []
    years = m.cal.year.to_numpy()
    cache = {}
    for r in t.itertuples():
        key = (r.sym, r.entry.year)
        if key not in cache:
            vals = [trade(m, r.sym, int(i), BASE, proxy=True) for i in np.flatnonzero(years == r.entry.year)]
            cache[key] = np.array([rec["net"] for st, rec in vals if st == "filled"])
        if len(cache[key]):
            pools.append(cache[key])
    means = np.array([np.mean([p[rng.integers(len(p))] for p in pools]) for _ in range(draws)])
    return dict(trades=len(pools), placebo_mean=means.mean(), p95=np.quantile(means, 0.95),
                actual=t.net.mean(), share_above_actual=(means >= t.net.mean()).mean())

def verdict(s):
    c1 = s["mean_net"] > 0 and s["t"] >= 2
    c2 = s["half1"] > 0 and s["half2"] > 0
    c3 = s["mean_net"] > 0 and s["post"] > 0 and (s["gap"] <= 0 or s["post"] / (s["gap"] + s["post"]) >= 1 / 3)
    out = "NO VERDICT (under 300 trades)" if s["n"] < 300 else ("PASS" if c1 and c2 and c3 else "KILL")
    return out, dict(c1_mean_and_t=c1, c2_both_halves=c2, c3_not_all_gap=c3)

def load_events():
    ev = pd.read_csv(DATA / "events_all.csv", parse_dates=["published"])
    ev = ev[ev.matched].rename(columns={"name": "name_"})
    ev["time_known"] = ev.time_known.astype(bool)
    return ev.sort_values(["published", "sym", "name_"]).reset_index(drop=True)

def main():
    RES.mkdir(exist_ok=True)
    m, ev = Market(), load_events()
    t, drops = run(m, ev)
    s = stats(t)
    out, conds = verdict(s)
    variants = [("main: 20 days, 40 bp", s)]
    for label, kw in [("10-day hold", dict(hold=10)), ("20 bp", dict(cost=0.002)), ("60 bp", dict(cost=0.006)),
                      ("dividend drag 2%/yr", dict(div_drag=0.02)), ("stuck exits at -100%", dict(delisted_loss=True)),
                      ("floor VND 0.5bn", dict(floor=0.5)), ("floor VND 5bn", dict(floor=5.0)),
                      ("no one-position rule", dict(one_position=False)), ("drop beyond-band moves", dict(drop_jumps=True)),
                      ("index from previous close", dict(bench_prev=True)),
                      ("likely market purchases only", dict(market_only=True))]:
        variants.append((label, stats(run(m, ev, **kw)[0])))
    t["size"] = pd.qcut(t.liq, 3, labels=["small", "mid", "large"])
    for label, col in [("size", t["size"]), ("type", t["type"]), ("year", t.entry.dt.year)]:
        for k, g in t.groupby(col, observed=True):
            variants.append((f"{label}: {k}", stats(g)))
    v = pd.DataFrame([dict(variant=k, **d) for k, d in variants])
    v.to_csv(RES / "variants.csv", index=False, float_format="%.5f")
    cal, pl = calendar_time(m, t, BASE["cost"]), placebo(m, t)
    t.drop(columns=["entry_i", "exit_i", "sched_i"]).to_csv(DATA / "trades.csv", index=False, float_format="%.6f")
    info = dict(verdict=out, conditions={k: bool(x) for k, x in conds.items()}, main=s, calendar_time=cal, placebo=pl,
                matched_events=len(ev), drops=drops, stuck=int(t.stuck.sum()), late_exit=int(t.late_exit.sum()),
                jumps=int(t.jump.sum()), first=str(t.entry.min().date()), last=str(t.entry.max().date()),
                half_split=str(t.sort_values(["entry", "sym"]).entry.iloc[len(t) // 2].date()))
    (RES / "summary.json").write_text(json.dumps(info, indent=1, default=float))
    print(json.dumps(info, indent=1, default=float))
    print(v.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

if __name__ == "__main__":
    main()
