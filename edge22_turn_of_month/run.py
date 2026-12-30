"""Edge 22: turn of the month. Implements RULES.md. Calendar and contract code reused from edges 6 and 17."""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / "data", HERE / "results"
CAP, START, LAUNCH = pd.Timestamp("2026-11-17"), pd.Timestamp("2009-01-01"), pd.Timestamp("2017-08-10")
COST, STRESS, FEE = 3.2e-4, 6.4e-4, 100_000
HUNG = """2009-04-05 2010-04-23 2011-04-12 2012-03-31 2013-04-19 2014-04-09 2015-04-28 2016-04-16 2017-04-06
2018-04-25 2019-04-14 2020-04-02 2021-04-21 2022-04-10 2023-04-29 2024-04-18 2025-04-07 2026-04-26""".split()
TET = pd.to_datetime("""2009-01-26 2010-02-14 2011-02-03 2012-01-23 2013-02-10 2014-01-31 2015-02-19 2016-02-08
2017-01-28 2018-02-16 2019-02-05 2020-01-25 2021-02-12 2022-02-01 2023-01-22 2024-02-10 2025-01-29 2026-02-17""".split())
HOL = [(pd.Timestamp(y, m, d), n) for y in range(2009, 2027) for n, m, d in
       (("NewYear", 1, 1), ("Apr30", 4, 30), ("Apr30", 5, 1), ("Sep2", 9, 2))]
HOL += [(pd.Timestamp(d), "HungKings") for d in HUNG]


def load(sym):
    s = pd.read_csv(DATA / f"{sym}.csv", parse_dates=["date"]).set_index("date")["close"]
    return s[s.index <= CAP]


vni, f1, f2 = load("VNINDEX"), load("VN30F1M"), load("VN30F2M")
cal = vni.index


def closures():
    miss = pd.bdate_range("2008-12-01", CAP).difference(cal)
    runs = []
    for d in miss:                                    # touching = no session between
        if runs and not ((cal > runs[-1][-1]) & (cal < d)).any():
            runs[-1].append(d)
        else:
            runs.append([d])
    rows = []
    for r in runs:
        tet = any(abs((d - t).days) <= 9 for d in r for t in TET)
        names = sorted({n for d in r for h, n in HOL if abs((d - h).days) <= 4})
        L = cal[cal < r[0]][-1]
        rows.append(dict(first_closed=r[0], last_closed=r[-1], weekdays=len(r), L=L,
                         kind="Tet" if tet else "+".join(names) if names else "unexplained"))
    return pd.DataFrame(rows)


def expiry(m):
    first = m.to_timestamp()
    third = first + pd.Timedelta(days=(3 - first.weekday()) % 7 + 14)
    return third if third > cal[-1] else cal[cal <= third][-1]


def fut(a, b):
    """(return, entry price) of the earliest contract expiring strictly after b."""
    if a < LAUNCH:
        return None
    m = b.to_period("M")
    m = m if expiry(m) > b else m + 1
    px = []
    for t in (a, b):
        front = t.to_period("M")
        front = front if expiry(front) >= t else front + 1
        s = f1 if m == front else f2 if m == front + 1 else None
        if m == front and t not in f1.index and cal[cal.get_loc(t) - 1] == expiry(front - 1):
            s = f2      # vendor gap: no F1M bar the day after expiry; the F2M row is the new front (repo roll-gap audit)
        if s is None or t not in s.index:
            return None
        px.append(s[t])
    return px[1] / px[0] - 1, px[0]


def nw(y, d, lags=5):
    """OLS of y on [1, d]: difference in means and its Newey-West standard error."""
    X = np.column_stack([np.ones(len(y)), d])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    u = X * (y - X @ b)[:, None]
    S = u.T @ u
    for k in range(1, lags + 1):
        G = u[k:].T @ u[:-k]
        S += (1 - k / (lags + 1)) * (G + G.T)
    B = np.linalg.inv(X.T @ X)
    return b[1], np.sqrt((B @ S @ B)[1, 1])


def excluded():
    z = set()
    for t in TET:
        i = len(cal[cal < t]) - 1
        z.update(cal[max(i - 9, 0):i + 11])
    c = closures()
    z.update(c[~c.kind.isin(["Tet", "unexplained"])].L)
    return z


EXC = excluded()


def tet_zone():
    z = set()
    for t in TET:
        i = len(cal[cal < t]) - 1
        z.update(cal[max(i - 9, 0):i + 11])
    return z


def windows():
    """One row per month turn: positions of entry, last session of m and exit, and why it is dropped."""
    tz = tet_zone()
    c = closures()
    hol = c[~c.kind.isin(["Tet", "unexplained"])]
    month = cal.to_period("M")
    rows = []
    for m in pd.period_range("2008-12", "2026-11", freq="M"):
        cur, nxt = np.flatnonzero(month == m), np.flatnonzero(month == m + 1)
        if len(cur) < 2 or len(nxt) < 3:
            continue
        i, j = cur[-2], nxt[2]
        if cal[i] < START:
            continue
        tet = any(d in tz for d in cal[i:j + 1])
        holiday = any(r.first_closed <= cal[j] and r.last_closed >= cal[i] for r in hol.itertuples())
        rows.append(dict(month=str(m), i=i, j=j, entry=cal[i], exit=cal[j], tet=tet, holiday=holiday))
    return pd.DataFrame(rows), tz, set(hol.L)


W, TZ, PRE = windows()
KEPT = W[~W.tet & ~W.holiday]
RET = vni.pct_change()


def vn30f(w, a, b, cost):
    """(gross, net, price) for close(cal[a]) -> close(cal[b]) in the contract expiring in month m+1."""
    if cal[a] < LAUNCH:
        return None
    m = pd.Period(w.month, "M") + 1
    px = []
    for k in (a, b):
        t = cal[k]
        front = t.to_period("M")
        front = front if expiry(front) >= t else front + 1
        s = f1 if m == front else f2 if m == front + 1 else None
        if m == front and t not in f1.index and cal[k - 1] == expiry(front - 1):
            s = f2                              # vendor gap the day after an expiry
        if s is None or t not in s.index:
            return None
        px.append(s[t])
    g = px[1] / px[0] - 1
    return g, g - cost - FEE / (px[0] * 1e5), px[0]


def measure(label, win=KEPT, part="full", cost=COST, years=(2009, 2026), trim=False):
    """part: full (4 days), last (last session of m), first3."""
    spans = [dict(full=(w.i, w.j), last=(w.i, w.j - 3), first3=(w.j - 3, w.j))[part] for w in win.itertuples()]
    keep = [(w, a, b) for w, (a, b) in zip(win.itertuples(), spans) if years[0] <= w.entry.year <= years[1]]
    ndays = keep[0][2] - keep[0][1]
    all_turn = {d for r in W.itertuples() for d in cal[r.i + 1:r.j + 1]}
    o = RET[(RET.index >= START) & ~RET.index.isin(TZ | PRE | all_turn)].dropna()
    o = o[(o.index.year >= years[0]) & (o.index.year <= years[1])]
    wret = np.array([vni.iloc[b] / vni.iloc[a] - 1 for _, a, b in keep])
    idx = np.arange(len(keep))
    if trim:
        idx = np.sort(np.argsort(wret)[:len(wret) - int(np.ceil(.05 * len(wret)))])
    days = [d for k in idx for d in cal[keep[k][1] + 1:keep[k][2] + 1]]
    s = pd.concat([pd.DataFrame(dict(y=RET.reindex(days), d=1.0)), pd.DataFrame(dict(y=o, d=0.0))]).sort_index()
    b, se = nw(s.y.to_numpy(), s.d.to_numpy())
    ex = b - cost / ndays
    row = dict(test=label, windows=len(idx), window_days=len(days), day_bp=RET.reindex(days).mean() * 1e4,
               other_bp=o.mean() * 1e4, coef_bp=b * 1e4, excess_bp=ex * 1e4, t_nw=ex / se,
               window_gross_bp=wret[idx].mean() * 1e4)
    F = [(w, x) for w, a, b_ in keep if (x := vn30f(w, a, b_, cost)) is not None]
    if F:
        g = np.array([x[0] for _, x in F])
        net = np.array([x[1] for _, x in F])
        if trim:
            k = np.sort(np.argsort(g)[:len(g) - int(np.ceil(.05 * len(g)))])
            g, net = g[k], net[k]
        row.update(fut_n=len(g), fut_gross_bp=g.mean() * 1e4, fut_net_bp=net.mean() * 1e4, fut_hit=(net > 0).mean())
    row["fut_no_price"] = sum(1 for w, a, b_ in keep if cal[a] >= LAUNCH and vn30f(w, a, b_, cost) is None)
    return row


def main():
    OUT.mkdir(exist_ok=True)
    W.drop(columns=["i", "j"]).to_csv(OUT / "windows.csv", index=False, date_format="%Y-%m-%d")
    left_in = W[~W.tet]
    rows = [measure("MAIN"), measure("2009-2017", years=(2009, 2017)), measure("2018-2026", years=(2018, 2026)),
            measure("stress 6.4 bp", cost=STRESS), measure("without best 5%", trim=True),
            measure("info: holiday windows left in", win=left_in), measure("info: last session only", part="last"),
            measure("info: first three sessions", part="first3"), measure("info: since 2023", years=(2023, 2026))]
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "tests.csv", index=False, float_format="%.3f")
    missing = [w.month for w in left_in.itertuples() if w.entry >= LAUNCH and vn30f(w, w.i, w.j, COST) is None]
    yr = {}
    for w in KEPT.itertuples():
        x = vn30f(w, w.i, w.j, COST)
        if x:
            yr.setdefault(w.exit.year, []).append(x[1] * x[2] * 1e5)
    y = pd.DataFrame([dict(year=k, windows=len(v), vnd_million=sum(v) / 1e6) for k, v in sorted(yr.items())])
    y.to_csv(OUT / "vnd_by_year.csv", index=False, float_format="%.1f")
    m, h1, h2, st, tr = rows[:5]
    checks = {"1 excess>0, t>=2": m["excess_bp"] > 0 and m["t_nw"] >= 2,
              "2 both halves": h1["excess_bp"] > 0 and h2["excess_bp"] > 0,
              "3 VN30F net>0 at both costs": m["fut_net_bp"] > 0 and st["fut_net_bp"] > 0,
              "4 without best 5%": tr["excess_bp"] > 0 and tr["fut_net_bp"] > 0}
    lines = [f"{k}: {'pass' if v else 'FAIL'}" for k, v in checks.items()]
    lines += [f"windows: {len(W)} month turns, {len(KEPT)} kept, {int(W.tet.sum())} with Tet, "
              f"{int((W.holiday & ~W.tet).sum())} with a holiday closure only",
              f"futures windows without a price (Tet-free, holiday windows included): {missing}",
              f"VERDICT: {'PASS' if all(checks.values()) else 'KILL'}"]
    (OUT / "verdict.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(t.round(2).to_string(index=False))
    print(y.round(2).to_string(index=False), "\ntotal", round(y.vnd_million.sum(), 2))


if __name__ == "__main__":
    main()
