"""Edge 17: the Friday effect. Implements RULES.md. Calendar and contract code reused from edge 6."""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / "data", HERE / "results"
CAP, START, LAUNCH = pd.Timestamp("2026-11-17"), pd.Timestamp("2009-01-01"), pd.Timestamp("2017-08-10")
COST, STRESS, FEE_MONTH = 3.2e-4, 6.4e-4, 100_000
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


def events(weekday):
    """Exit sessions of the given weekday whose previous session was the previous trading weekday."""
    gap = 3 if weekday == 0 else 1
    return pd.DatetimeIndex([b for a, b in zip(cal[:-1], cal[1:])
                             if b >= START and b.weekday() == weekday and (b - a).days == gap and b not in EXC])


def fee_share(exits, price):
    """VND 100,000 a month split over that month's trades, as a share of notional."""
    n = pd.Series(1, index=exits).groupby(exits.to_period("M")).transform("size")
    return FEE_MONTH / n.to_numpy() / (price * 1e5)


def futures(exits, cost):
    """gross, net, entry price for the events that have a VN30F trade."""
    rows = {}
    for b in exits:
        x = fut(cal[cal.get_loc(b) - 1], b)
        if x:
            rows[b] = x
    t = pd.DataFrame(rows, index=["gross", "px"]).T.astype(float)
    t.index = pd.DatetimeIndex(t.index)
    t["net"] = t.gross - cost - fee_share(t.index, t.px.to_numpy())
    return t


def measure(label, weekday=4, cost=COST, years=(2009, 2026), trim=False, ret=None):
    E = events(weekday)
    r = vni.pct_change() if ret is None else ret
    o = r[(r.index >= START) & ~r.index.isin(EXC) & ~r.index.isin(E)].dropna()
    E = E[(E.year >= years[0]) & (E.year <= years[1])]
    o = o[(o.index.year >= years[0]) & (o.index.year <= years[1])]
    level = vni.reindex(cal[cal.get_indexer(E) - 1]).to_numpy()   # index level at entry stands in for the price
    g = r.reindex(E)
    fee = pd.Series(fee_share(E, level), index=E)
    F = futures(E, cost) if ret is None else futures(E[:0], cost)      # no VN30F opens: close-to-close only
    if trim:
        g = g.drop(g.nlargest(int(np.ceil(.05 * len(g)))).index)
        F = F.drop(F.gross.nlargest(int(np.ceil(.05 * len(F)))).index)
    net = g - cost - fee[g.index]
    s = pd.concat([pd.DataFrame(dict(y=g, d=1.0)), pd.DataFrame(dict(y=o, d=0.0))]).sort_index()
    _, se = nw(s.y.to_numpy(), s.d.to_numpy())
    ex = net.mean() - o.mean()
    row = dict(test=label, n=len(g), gross_bp=g.mean() * 1e4, net_bp=net.mean() * 1e4, other_bp=o.mean() * 1e4,
               excess_bp=ex * 1e4, t_nw=ex / se, gross_diff_bp=(g.mean() - o.mean()) * 1e4,
               gross_t=(g.mean() - o.mean()) / se)
    if len(F):
        row.update(fut_n=len(F), fut_gross_bp=F.gross.mean() * 1e4, fut_net_bp=F.net.mean() * 1e4)
    return row


def january():
    r = vni.pct_change()
    r = r[(r.index >= START) & ~r.index.isin(EXC)].dropna()
    d = (r.index.month == 1).astype(float)
    b, se = nw(r.to_numpy(), d)
    by = r[r.index.month == 1].groupby(r[r.index.month == 1].index.year).apply(lambda x: (1 + x).prod() - 1)
    return dict(januaries=len(by), jan_sessions=int(d.sum()), jan_daily_bp=r[d == 1].mean() * 1e4,
                other_daily_bp=r[d == 0].mean() * 1e4, diff_bp=b * 1e4, t_nw=b / se,
                januaries_up=int((by > 0).sum()), median_january_pct=by.median() * 100)


def main():
    OUT.mkdir(exist_ok=True)
    rows = [measure("MAIN Friday"), measure("2009-2017", years=(2009, 2017)), measure("2018-2026", years=(2018, 2026)),
            measure("stress 6.4 bp", cost=STRESS), measure("without best 5%", trim=True),
            measure("info: since 2023", years=(2023, 2026)), measure("info: 2009 to VN30F launch", years=(2009, 2016))]
    for wd, n in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]):
        rows.append(measure(f"info: {n}", weekday=wd))
    o = pd.read_csv(DATA / "VNINDEX.csv", parse_dates=["date"]).set_index("date")
    rows.append(measure("info: Friday open-to-close", ret=(o.close / o.open - 1).reindex(cal)))
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "tests.csv", index=False, float_format="%.3f")
    j = january()
    pd.DataFrame([j]).to_csv(OUT / "january.csv", index=False, float_format="%.3f")
    F = futures(events(4), COST)
    F["vnd"] = F.net * F.px * 1e5
    y = F.groupby(F.index.year).vnd.agg(["size", "sum"])
    y = pd.DataFrame(dict(year=y.index, trades=y["size"], vnd_million=y["sum"] / 1e6))
    y.to_csv(OUT / "vnd_by_year.csv", index=False, float_format="%.1f")
    m, h1, h2, st, tr = rows[:5]
    checks = {"1 excess>0, t>=2": m["excess_bp"] > 0 and m["t_nw"] >= 2,
              "2 both halves": h1["excess_bp"] > 0 and h2["excess_bp"] > 0,
              "3 VN30F net>0 at both costs": m["fut_net_bp"] > 0 and st["fut_net_bp"] > 0,
              "4 without best 5%": tr["excess_bp"] > 0 and tr["fut_net_bp"] > 0}
    lines = [f"{k}: {'pass' if v else 'FAIL'}" for k, v in checks.items()]
    lines += [f"five-tries bar (t>=2.6), not part of verdict: {'cleared' if m['t_nw'] >= 2.6 else 'NOT cleared'}",
              f"VERDICT: {'PASS' if all(checks.values()) else 'KILL'}"]
    (OUT / "verdict.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(t.round(2).to_string(index=False))
    print(j)
    print(y.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
