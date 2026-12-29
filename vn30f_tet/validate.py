"""Stress tests registered in VALIDATION_PLAN.md. Fixed rule, every cut written out."""
import json

import numpy as np
import pandas as pd
import requests

import run

OUT = run.OUT / "validation"
REF = 1850.0          # round reference price for VND figures (not vendor data)
SEED, N = run.SEED, run.NSETS
MK_DIR = run.DATA / "markets"
MARKETS = {"Shanghai": "000001.SS", "Taiwan": "%5ETWII", "HongKong": "%5EHSI", "Korea": "%5EKS11", "Singapore": "%5ESTI"}
LNY_EARLY = pd.to_datetime("""1987-01-29 1988-02-17 1989-02-06 1990-01-27 1991-02-15 1992-02-04 1993-01-23
1994-02-10 1995-01-31 1996-02-19 1997-02-07 1998-01-28 1999-02-16 2000-02-05""".split())
LNY_ALL = list(LNY_EARLY) + [run.LNY[y] for y in sorted(run.LNY)]
HUNG = pd.to_datetime("""2007-04-26 2008-04-15 2009-04-05 2010-04-23 2011-04-12 2012-03-31 2013-04-19 2014-04-09
2015-04-28 2016-04-16 2017-04-06 2018-04-25 2019-04-14 2020-04-02 2021-04-21 2022-04-10 2023-04-29 2024-04-18
2025-04-07 2026-04-26""".split())
HOLIDAYS = {"Tet": [run.LNY[y] for y in sorted(run.LNY)],
            "Apr30": [pd.Timestamp(y, 4, 30) for y in range(2001, 2027)],
            "Sep2": [pd.Timestamp(y, 9, 2) for y in range(2001, 2027)],
            "NewYear": [pd.Timestamp(y, 1, 1) for y in range(2002, 2027)],
            "HungKings": list(HUNG)}


class Series:
    """A price series on its own calendar, with a window function fn(i, h) -> return or None."""
    def __init__(self, cal, fn):
        self.cal, self.fn = cal, fn
        self.cache = {}

    def last_before(self, d):
        k = self.cal.searchsorted(d) - 1
        if k < 0 or k + 1 >= len(self.cal) or (d - self.cal[k]).days > 14:
            return None
        return k

    def zone(self, dates):
        z = np.zeros(len(self.cal), bool)
        for d in dates:
            i = self.last_before(d)
            if i is not None:
                z[max(i - 9, 0):i + 11] = True
        return z

    def returns(self, h):
        if h not in self.cache:
            r = np.full(len(self.cal), np.nan)
            for i in range(len(self.cal) - h):
                g = self.fn(i, h)
                r[i] = np.nan if g is None else g
            self.cache[h] = r
        return self.cache[h]

    def pool(self, year, h, z):
        r, cal, cum = self.returns(h), self.cal, np.concatenate([[0], np.cumsum(z)])
        idx = np.flatnonzero(cal.year == year)
        out = [r[i] for i in idx if i + h < len(cal) and cal[i + h].year == year
               and cum[i + h + 1] - cum[i + 1] == 0 and np.isfinite(r[i])]
        return np.array(out)


def series_from_close(s):
    s = s.dropna().sort_index()
    v = s.to_numpy()
    return Series(s.index, lambda i, h: v[i + h] / v[i] - 1)


def futures_series(mk):
    return Series(mk.cal, lambda i, h: mk.futures_window(i, h)[0])


def cell(sr, holiday, h, side, years=None, lny=None):
    """Observed pre/post windows of one holiday, matched to same-year ordinary pools."""
    dates = lny or HOLIDAYS[holiday]
    z = sr.zone(dates) | sr.zone(lny or HOLIDAYS["Tet"])
    obs, pools, yrs = [], [], []
    for d in dates:
        L = sr.last_before(d)
        if L is None or (years is not None and d.year not in years):
            continue
        i = L - h if side == "pre" else L
        if i < 0 or i + h >= len(sr.cal):
            continue
        g = sr.returns(h)[i]
        p = sr.pool(sr.cal[L].year, h, z)
        if np.isfinite(g) and len(p) >= 20:
            obs.append(g)
            pools.append(p)
            yrs.append(d.year)
    return np.array(obs), pools, np.array(yrs)


def draws(pools, yrs, U):
    """U: {year: N uniforms}, shared across cells so that the max statistic keeps their dependence."""
    return np.mean([p[(U[y] * len(p)).astype(int)] for p, y in zip(pools, yrs)], axis=0)


def uniforms():
    rng = np.random.default_rng(SEED)
    return {y: rng.random(N) for y in range(1986, 2028)}


def stats(obs, pools, yrs, U):
    sets = draws(pools, yrs, U)
    ex = obs - np.array([p.mean() for p in pools])
    return dict(n=len(obs), mean_bp=obs.mean() * 1e4, excess_bp=ex.mean() * 1e4,
                p=(1 + (sets >= obs.mean()).sum()) / (N + 1), hit=(obs > 0).mean(),
                z=(obs.mean() - sets.mean()) / sets.std(), placebo_sd_bp=sets.std() * 1e4)


def fetch_markets():
    MK_DIR.mkdir(parents=True, exist_ok=True)
    for name, sym in MARKETS.items():
        f = MK_DIR / f"{name}.csv"
        if f.exists():
            continue
        r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1=0&period2=1794873600&interval=1d",
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=90)
        j = json.loads(r.text)["chart"]["result"][0]
        d = (pd.to_datetime(j["timestamp"], unit="s") + pd.Timedelta(seconds=j["meta"]["gmtoffset"])).normalize()
        s = pd.Series(j["indicators"]["quote"][0]["close"], index=d, name="close").dropna()
        s = s[~s.index.duplicated()]
        s[s.index <= run.CAP].rename_axis("date").to_csv(f)


def save(rows, name):
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f")
    print(f"\n== {name}\n" + df.round(3).to_string(index=False))
    return df


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fetch_markets()
    mk = run.Market()
    vni = series_from_close(run.load("VNINDEX"))
    fut = futures_series(mk)
    U = uniforms()

    # Q1
    rows = []
    for label, sr, years in (("VNINDEX 2001-2012", vni, range(2001, 2013)), ("VNINDEX 2025-26", vni, (2025, 2026)),
                             ("VN30F 2025-26", fut, (2025, 2026)), ("VNINDEX 2013-2024", vni, range(2013, 2025))):
        rows.append(dict(sample=label, **stats(*cell(sr, "Tet", 5, "pre", years), U)))
    save(rows, "q1_out_of_sample")

    # Q2
    rows, per_year = [], {}
    for name in MARKETS:
        s = pd.read_csv(MK_DIR / f"{name}.csv", parse_dates=["date"]).set_index("date")["close"]
        sr = series_from_close(s)
        obs, pools, yrs = cell(sr, "Tet", 5, "pre", lny=LNY_ALL)
        for label, m in (("all", yrs > 0), ("to 2012", yrs <= 2012), ("2013 on", yrs >= 2013)):
            rows.append(dict(market=name, sample=label, first=yrs[m].min(), last=yrs[m].max(),
                             **stats(obs[m], [p for p, k in zip(pools, m) if k], yrs[m], U)))
        per_year[name] = pd.Series([o - p.mean() for o, p in zip(obs, pools)], index=yrs)
    save(rows, "q2_markets")
    pooled = pd.DataFrame(per_year).sort_index()
    pooled.mul(1e4).rename_axis("year").to_csv(OUT / "q2_excess_by_year_bp.csv", float_format="%.1f")
    rng = np.random.default_rng(SEED)
    rows = []
    for label, t in (("all", pooled), ("to 2012", pooled[pooled.index <= 2012]), ("2013 on", pooled[pooled.index >= 2013])):
        x = t.mean(axis=1).to_numpy()
        b = rng.choice(x, size=(N, len(x))).mean(axis=1)
        rows.append(dict(sample=label, years=len(x), excess_bp=x.mean() * 1e4, lo95_bp=np.quantile(b, .025) * 1e4,
                         hi95_bp=np.quantile(b, .975) * 1e4, share_years_positive=(x > 0).mean()))
    save(rows, "q2_pooled")

    # Q3
    for label, sr, years in (("vnindex", vni, range(2001, 2027)), ("vn30f", fut, range(2018, 2027))):
        cells, zs, rows = [], [], []
        for hol in HOLIDAYS:
            for h in (1, 2, 3, 5, 10):
                for side in ("pre", "post"):
                    obs, pools, yrs = cell(sr, hol, h, side, years)
                    sets = draws(pools, yrs, U)
                    zs.append((sets - sets.mean()) / sets.std())
                    rows.append(dict(holiday=hol, h=h, side=side, **stats(obs, pools, yrs, U)))
        maxz = np.max(zs, axis=0)
        df = pd.DataFrame(rows)
        df["p_adj"] = [(1 + (maxz >= z).sum()) / (N + 1) for z in df.z]
        save(df.to_dict("records"), f"q3_grid_{label}")
        tet = df[(df.holiday == "Tet") & (df.h == 5) & (df.side == "pre")].iloc[0]
        e, s2 = df.excess_bp.to_numpy(), df.placebo_sd_bp.to_numpy() ** 2
        tau2 = max(e.var(ddof=1) - s2.mean(), 0)
        w = tau2 / (tau2 + tet.placebo_sd_bp ** 2)
        eb = e.mean() + w * (tet.excess_bp - e.mean())
        sd = np.sqrt(w) * tet.placebo_sd_bp
        save([dict(sample=label, raw_excess_bp=tet.excess_bp, grid_mean_bp=e.mean(), tau_bp=np.sqrt(tau2), weight=w,
                   shrunk_excess_bp=eb, lo95_bp=eb - 1.96 * sd if tau2 > 0 else np.nan,  # no interval if tau floors at 0
                   hi95_bp=eb + 1.96 * sd if tau2 > 0 else np.nan,
                   after_26pct_decay_bp=eb * .74, after_58pct_decay_bp=eb * .42)], f"q3_shrink_{label}")

    # Q4a
    for label, sr, years in (("vnindex", vni, range(2001, 2027)), ("vn30f", fut, range(2018, 2027))):
        ex, rows = {}, []
        for hol in HOLIDAYS:
            obs, pools, yrs = cell(sr, hol, 5, "pre", years)
            ex[hol] = pd.Series([o - p.mean() for o, p in zip(obs, pools)], index=yrs)
            rows.append(dict(holiday=hol, **stats(obs, pools, yrs, U)))
        save(rows, f"q4a_holidays_{label}")
        t = pd.DataFrame(ex).dropna(subset=["Tet"])
        t = t[t.drop(columns="Tet").notna().any(axis=1)]
        others = t.drop(columns="Tet")
        diff = (t.Tet - others.mean(axis=1)).mean()
        rng = np.random.default_rng(SEED)
        perm = np.zeros(N)
        for row in t.to_numpy():
            v = row[np.isfinite(row)]
            pick = v[rng.integers(len(v), size=N)]
            perm += pick - (v.sum() - pick) / (len(v) - 1)
        perm /= len(t)
        save([dict(sample=label, years=len(t), tet_minus_other_bp=diff * 1e4,
                   p=(1 + (perm >= diff).sum()) / (N + 1))], f"q4a_test_{label}")

    # Q4b
    z = vni.zone(HOLIDAYS["Tet"])
    r5, cum = vni.returns(5), np.concatenate([[0], np.cumsum(z)])
    obs, _, yrs = cell(vni, "Tet", 5, "pre", range(2001, 2027))
    pools = []
    for y in yrs:
        L = vni.cal[vni.last_before(run.LNY[y])]
        p = []
        for j in range(5, len(vni.cal)):
            e = vni.cal[j]
            if e.year == y or cum[j + 1] - cum[j - 4] or not np.isfinite(r5[j - 5]):
                continue
            if abs((e - pd.Timestamp(e.year, L.month, min(L.day, 28))).days) <= 3:
                p.append(r5[j - 5])
        pools.append(np.array(p))
    have = np.array([len(p) > 0 for p in pools])          # a year with no candidate cannot be tested: drop, report
    dropped = [int(y) for y in yrs[~have]]
    obs, pools = obs[have], [p for p in pools if len(p)]
    rng = np.random.default_rng(SEED)
    sets = np.mean([p[rng.integers(len(p), size=N)] for p in pools], axis=0)
    save([dict(n=len(obs), years_without_candidates=" ".join(map(str, dropped)), tet_mean_bp=obs.mean() * 1e4, same_date_mean_bp=sets.mean() * 1e4,
               same_date_q90_bp=np.quantile(sets, .9) * 1e4, p=(1 + (sets >= obs.mean()).sum()) / (N + 1),
               min_candidates=min(map(len, pools)))], "q4b_same_weeks")

    # Q4c
    close = run.load("VNINDEX")
    c = close.to_numpy()
    ends = {vni.last_before(d) for d in HOLIDAYS["Tet"]} - {None}
    X, y = [], []
    for i in range(20, len(c) - 5):
        tet = (i + 5) in ends
        if not tet and cum[i + 6] - cum[i + 1]:
            continue
        X.append([1.0, float(tet), c[i] / c[i - 20] - 1])
        y.append(r5[i])
    X, y = np.array(X), np.array(y)
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    u = X * (y - X @ beta)[:, None]
    S = u.T @ u
    for lag in range(1, 11):
        G = u[lag:].T @ u[:-lag]
        S += (1 - lag / 11) * (G + G.T)
    B = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(B @ S @ B))
    save([dict(term=t, coef=b, se=s, t=b / s) for t, b, s in zip(("const", "tet_dummy", "prior20"), beta, se)], "q4c_ols")
    obs, pools, yrs = cell(vni, "Tet", 5, "pre", range(2001, 2027))
    prior = np.array([c[i] / c[i - 20] - 1 if i >= 20 else np.nan for i in (vni.last_before(run.LNY[k]) - 5 for k in yrs)])
    rows = []
    for label, m in (("prior 20d up", prior > 0), ("prior 20d down", prior <= 0)):
        rows.append(dict(split=label, **stats(obs[m], [p for p, k in zip(pools, m) if k], yrs[m], U)))
    save(rows, "q4c_split")

    # Q5
    r = fut.returns(5)
    w = pd.DataFrame(dict(start=fut.cal, ret=r)).dropna()
    rows = []
    for label, m in (("all 2017-2026", w.start.dt.year > 0), ("2020", w.start.dt.year == 2020), ("2022", w.start.dt.year == 2022)):
        k = w[m].ret.idxmin()
        rows.append(dict(sample=label, worst_5s_start=w.start[k].date(), worst_5s_bp=w.ret[k] * 1e4,
                         vnd_per_contract_at_1850=round(w.ret[k] * REF * 1e5, -5), windows=int(m.sum()),
                         share_below_minus_500bp=(w[m].ret < -.05).mean()))
    save(rows, "q5_crash_windows")
    save([dict(limit_down_days=k, loss_bp=(1 - .93 ** k) * 1e4, vnd_per_contract_at_1850=round((1 - .93 ** k) * REF * 1e5, -5))
          for k in (1, 2, 3, 5)], "q5_limit_down")


def q3_diagnostic():
    """POST-HOC, after review. The registered draws give a holiday's pre and post cells identical uniforms (their
    placebo draws are perfectly correlated, so 50 cells act like fewer). Also: windows scaled by their year's sd."""
    vni = series_from_close(run.load("VNINDEX"))
    rows = []
    for label, sr, years in (("vnindex", vni, range(2001, 2027)), ("vn30f", futures_series(run.Market()), range(2018, 2027))):
        base = {k: cell(sr, *k, years)
                for k in ((hol, h, side) for hol in HOLIDAYS for h in (1, 2, 3, 5, 10) for side in ("pre", "post"))}
        for method, scale, indep in (("registered", False, False), ("independent pre/post", False, True),
                                     ("year-scaled + independent", True, True)):
            zs, obs_z = [], {}
            keys = sorted({(k[0], k[2]) for k in base})
            rng = np.random.default_rng(SEED)
            per = {key: {y: rng.random(N) for y in range(1986, 2028)} for key in keys} if indep else None
            shared = uniforms()
            for (hol, h, side), (obs, pools, yrs) in base.items():
                if scale:
                    obs = np.array([(o - p.mean()) / p.std() for o, p in zip(obs, pools)])
                    pools = [(p - p.mean()) / p.std() for p in pools]
                sets = draws(pools, yrs, per[(hol, side)] if indep else shared)
                zs.append((sets - sets.mean()) / sets.std())
                obs_z[(hol, h, side)] = (obs.mean() - sets.mean()) / sets.std()
            maxz = np.max(zs, axis=0)
            z = obs_z[("Tet", 5, "pre")]
            rows.append(dict(sample=label, method=method, tet5_z=z, p_adj=(1 + (maxz >= z).sum()) / (N + 1)))
    save(rows, "q3_diagnostic_posthoc")


def forward_sample_size():
    """Description only: future Tets needed to detect an excess of a given size (one-sided 5%, 80% power)."""
    vni = series_from_close(run.load("VNINDEX"))
    rows = []
    for label, sr, years in (("VNINDEX 2013-2026", vni, range(2013, 2027)), ("VNINDEX 2001-2026", vni, range(2001, 2027)),
                             ("VN30F 2018-2026", futures_series(run.Market()), range(2018, 2027))):
        obs, pools, _ = cell(sr, "Tet", 5, "pre", years)
        sd = np.std(obs - np.array([p.mean() for p in pools]), ddof=1) * 1e4
        for eff in (50, 160, 224, 313):
            rows.append(dict(sample=label, sd_per_tet_bp=sd, assumed_excess_bp=eff,
                             tets_needed=int(np.ceil(((1.645 + 0.842) * sd / eff) ** 2))))
    save(rows, "forward_sample_size")


if __name__ == "__main__":
    main()
    q3_diagnostic()
    forward_sample_size()