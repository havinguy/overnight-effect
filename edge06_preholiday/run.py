"""Edge 6: pre-holiday effect without Tet. Implements RULES.md."""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / "data", HERE / "results"
CAP, START, LAUNCH = pd.Timestamp("2026-11-17"), pd.Timestamp("2009-01-01"), pd.Timestamp("2017-08-10")
COST = 3.2e-4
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
        if s is None or t not in s.index:
            return None
        px.append(s[t])
    return px[1] / px[0] - 1, px[0]


def nw_t(y, d, cost, lags=5):
    X = np.column_stack([np.ones(len(y)), d])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    u = X * (y - X @ b)[:, None]
    S = u.T @ u
    for k in range(1, lags + 1):
        G = u[k:].T @ u[:-k]
        S += (1 - k / (lags + 1)) * (G + G.T)
    B = np.linalg.inv(X.T @ X)
    return (b[1] - cost) / np.sqrt((B @ S @ B)[1, 1])


def tet_days():
    z = set()
    for t in TET:
        i = len(cal[cal < t]) - 1
        z.update(cal[max(i - 9, 0):i + 11])
    return z


def windows(ev, h, after=False):
    """[(exit/label date, entry date, exit date, holiday kind)] inside the sample."""
    out = []
    for r in ev.itertuples():
        i = cal.get_loc(r.L)
        a, b = (i, i + 1) if after else (i - h, i)
        if b < len(cal) and cal[a] >= START:
            out.append((cal[a], cal[b], r.kind, r.L))
    return out


def measure(label, ev, h=1, cost=COST, after=False, drop_best=0, years=None):
    W = windows(ev, h, after)
    if years:
        W = [w for w in W if years[0] <= w[3].year <= years[1]]
    r = np.array([vni[b] / vni[a] - 1 for a, b, _, _ in W])
    ret = vni.pct_change(h if not after else 1)
    skip = tet_days() | {b for _, b, _, _ in windows(ev_all, h, after)}
    o = ret[(ret.index >= START) & ~ret.index.isin(skip)].dropna()
    if years:
        o = o[(o.index.year >= years[0]) & (o.index.year <= years[1])]
    keep = np.argsort(r)[:len(r) - drop_best]
    row = dict(test=label, n=len(keep), net_bp=(r[keep].mean() - cost) * 1e4, ordinary_bp=o.mean() * 1e4,
               excess_bp=(r[keep].mean() - cost - o.mean()) * 1e4, hit=(r[keep] - cost > 0).mean())
    if h == 1 and not drop_best:
        s = pd.concat([pd.DataFrame(dict(y=r, d=1.0), index=[w[1] for w in W]), pd.DataFrame(dict(y=o, d=0.0))]).sort_index()
        row["t_nw"] = nw_t(s.y.to_numpy(), s.d.to_numpy(), cost)
    F = [(x, w) for w in W if (x := fut(w[0], w[1])) is not None]
    if F:
        fr = np.array([x[0] for x, _ in F])
        k = np.argsort(fr)[:len(fr) - drop_best]
        row.update(fut_n=len(k), fut_net_bp=(fr[k].mean() - cost) * 1e4, fut_hit=(fr[k] - cost > 0).mean())
    return row


allc = closures()
ev_all = allc[~allc.kind.isin(["Tet", "unexplained"])]
ev_all = ev_all[ev_all.L >= START]


def main():
    OUT.mkdir(exist_ok=True)
    allc[allc.L >= pd.Timestamp("2008-12-31")].to_csv(OUT / "closures.csv", index=False, date_format="%Y-%m-%d")
    ev = ev_all
    rows = [measure("MAIN 1 session", ev), measure("2009-2017", ev, years=(2009, 2017)),
            measure("2018-2026", ev, years=(2018, 2026)), measure("double cost", ev, cost=2 * COST),
            measure("without best 3", ev, drop_best=3),
            measure("info: 2 sessions", ev, h=2), measure("info: 3 sessions", ev, h=3),
            measure("info: first session after", ev, after=True)]
    for n in ("NewYear", "HungKings", "Apr30", "Sep2"):
        rows.append(measure(f"info: {n} only", ev[ev.kind.str.contains(n)]))
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "tests.csv", index=False, float_format="%.3f")
    yr = {}
    for a, b, _, _ in windows(ev, 1):
        x = fut(a, b)
        if x:
            yr.setdefault(b.year, []).append((x[0] - COST) * x[1] * 1e5)
    y = pd.DataFrame([dict(year=k, events=len(v), vnd_million=sum(v) / 1e6) for k, v in sorted(yr.items())])
    y.to_csv(OUT / "vnd_by_year.csv", index=False, float_format="%.1f")
    m, h1, h2, dc, nb = rows[:5]
    checks = {"1 excess>0, t>=2": m["excess_bp"] > 0 and m["t_nw"] >= 2,
              "2 both halves": h1["excess_bp"] > 0 and h2["excess_bp"] > 0,
              "3 VN30F net>0": m["fut_net_bp"] > 0,
              "4 double cost": dc["excess_bp"] > 0 and dc["fut_net_bp"] > 0,
              "5 without best 3": nb["excess_bp"] > 0 and nb["fut_net_bp"] > 0}
    v = "PASS" if all(checks.values()) else "KILL"
    lines = [f"{k}: {'pass' if x else 'FAIL'}" for k, x in checks.items()] + [f"VERDICT: {v}"]
    (OUT / "verdict.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(t.round(2).to_string(index=False))
    print(y.round(1).to_string(index=False))
    print(ev.kind.value_counts().to_string())
    print(allc[(allc.kind == "unexplained") & (allc.L >= START)].to_string(index=False))
    print(allc[allc.L.dt.year >= 2025].to_string(index=False))


if __name__ == "__main__":
    main()
