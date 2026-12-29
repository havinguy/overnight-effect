"""Pre-Tet VN30F test. Implements RULES.md (committed before this file produced any number)."""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / "data", HERE / "results"
CAP = pd.Timestamp("2026-11-17")
LAUNCH = pd.Timestamp("2017-08-10")
SEED, NSETS = 20270206, 10000
COST = 3.3e-4
LNY = {d.year: d for d in pd.to_datetime("""
2001-01-24 2002-02-12 2003-02-01 2004-01-22 2005-02-09 2006-01-29 2007-02-17 2008-02-07 2009-01-26
2010-02-14 2011-02-03 2012-01-23 2013-02-10 2014-01-31 2015-02-19 2016-02-08 2017-01-28 2018-02-16
2019-02-05 2020-01-25 2021-02-12 2022-02-01 2023-01-22 2024-02-10 2025-01-29 2026-02-17""".split())}


def load(sym):
    p = DATA / f"{sym}.csv"
    if not p.exists():
        return None
    s = pd.read_csv(p, parse_dates=["date"]).set_index("date")["close"]
    return s[s.index <= CAP]


class Market:
    def __init__(self):
        self.cal = load("VNINDEX").index                      # trading calendar
        self.f1, self.f2 = load("VN30F1M"), load("VN30F2M")
        self.single = {p.stem: load(p.stem) for p in DATA.glob("VN30F[0-9][0-9][0-9][0-9].csv")}
        self.L = {y: self.cal[self.cal < d][-1] for y, d in LNY.items() if (self.cal < d).any()}
        tet = set()
        for L in self.L.values():
            i = self.cal.get_loc(L)
            tet.update(range(i - 9, i + 11))
        self.tet_days = tet

    # ---- contracts
    def expiry(self, m):
        """m = pandas monthly Period."""
        first = m.to_timestamp()
        third = first + pd.Timedelta(days=(3 - first.weekday()) % 7 + 14)
        if third > self.cal[-1]:
            return third
        return self.cal[self.cal <= third][-1]

    def front(self, t):
        m = t.to_period("M")
        return m if self.expiry(m) >= t else m + 1

    def target(self, exit_):
        """Earliest contract expiring strictly after the exit date."""
        m = exit_.to_period("M")
        return m if self.expiry(m) > exit_ else m + 1

    def price(self, m, t):
        fm = self.front(t)
        series = self.f1 if m == fm else self.f2 if m == fm + 1 else None
        if series is not None and t in series.index:
            return series[t], "continuous"
        s = self.single.get(f"VN30F{m.year % 100:02d}{m.month:02d}")
        if s is not None and t in s.index:
            return s[t], "single"
        return None, "missing"

    def futures_window(self, i, h):
        """Return (gross, info) for the window cal[i] -> cal[i+h], or (None, None)."""
        a, b = self.cal[i], self.cal[i + h]
        if a < LAUNCH:
            return None, None
        m = self.target(b)
        pa, sa = self.price(m, a)
        pb, sb = self.price(m, b)
        flag = ""
        if pa is None or pb is None:                          # fallback: expiring F1M held to exit
            m = self.front(b)
            if self.expiry(m) != b:
                return None, None
            pa, sa = self.price(m, a)
            pb, sb = self.price(m, b)
            flag = "fallback_expiring"
            if pa is None or pb is None:
                return None, None
        return pb / pa - 1, dict(contract=f"{m.year % 100:02d}{m.month:02d}", entry_px=pa, exit_px=pb,
                                 entry_src=sa, exit_src=sb, flag=flag)

    def naive_window(self, i, h):
        a, b = self.cal[i], self.cal[i + h]
        if a in self.f1.index and b in self.f1.index:
            return self.f1[b] / self.f1[a] - 1, {}
        return None, None

    def index_window(self, s):
        def f(i, h):
            a, b = self.cal[i], self.cal[i + h]
            if a in s.index and b in s.index:
                return s[b] / s[a] - 1, {}
            return None, None
        return f


def tet_trades(mk, fn, years, h):
    rows = []
    for y in years:
        if y not in mk.L:
            continue
        i = mk.cal.get_loc(mk.L[y])
        if i - h < 0:
            continue
        g, info = fn(i - h, h)
        if g is None:
            continue
        nxt = mk.cal[i + 1] if i + 1 < len(mk.cal) else pd.NaT
        rows.append(dict(year=y, entry=mk.cal[i - h].date(), exit=mk.L[y].date(), reopen=nxt.date(),
                         gross=g, **info))
    return pd.DataFrame(rows)


def pool(mk, fn, year, h, before=None):
    """All ordinary h-session windows inside calendar year `year` (no daily return in a Tet period)."""
    out = []
    for i in np.flatnonzero(mk.cal.year == year):
        j = i + h
        if j >= len(mk.cal) or mk.cal[j].year != year:
            continue
        if before is not None and mk.cal[j] >= before:
            continue
        if any(k in mk.tet_days for k in range(i + 1, j + 1)):
            continue
        g, _ = fn(i, h)
        if g is not None:
            out.append(g)
    return np.array(out)


def evaluate(mk, label, fn, years, h=5, cost=COST, drop=()):
    t = tet_trades(mk, fn, [y for y in years if y not in drop], h)
    net = t.gross.to_numpy() - cost
    rng = np.random.default_rng(SEED)
    pools = [pool(mk, fn, y, h) for y in t.year]
    sets = np.mean([p[rng.integers(len(p), size=NSETS)] for p in pools], axis=0) - cost
    boot = rng.choice(net, size=(NSETS, len(net))).mean(axis=1)
    loo = [(net.sum() - x) / (len(net) - 1) for x in net] if len(net) > 1 else [np.nan]
    ordinary = np.mean([p.mean() for p in pools]) - cost
    return dict(variant=label, h=h, cost_bp=cost * 1e4, n=len(net), years=f"{t.year.min()}-{t.year.max()}",
                mean_net_bp=net.mean() * 1e4, median_net_bp=np.median(net) * 1e4,
                hit=(net > 0).mean(), worst_bp=net.min() * 1e4,
                ci95_lo_bp=np.quantile(boot, .025) * 1e4, ci95_hi_bp=np.quantile(boot, .975) * 1e4,
                ordinary_mean_bp=ordinary * 1e4, excess_bp=(net.mean() - ordinary) * 1e4,
                placebo_p=(1 + (sets >= net.mean()).sum()) / (NSETS + 1),
                placebo_sd_bp=sets.std() * 1e4, min_loo_bp=min(loo) * 1e4)


def main():
    OUT.mkdir(exist_ok=True)
    mk = Market()
    fut_years = range(2018, 2027)
    (DATA / "local").mkdir(exist_ok=True)
    main_t = tet_trades(mk, mk.futures_window, fut_years, 5)
    main_t["net_bp"] = (main_t.gross - COST) * 1e4
    main_t.to_csv(DATA / "local" / "main_trades_with_prices.csv", index=False)     # vendor prices: gitignored
    main_t.drop(columns=["entry_px", "exit_px"]).to_csv(OUT / "by_year_futures.csv", index=False, float_format="%.6f")

    V = [evaluate(mk, "MAIN futures 5d", mk.futures_window, fut_years)]
    for c in (2.3e-4, 5.3e-4):
        V.append(evaluate(mk, f"futures 5d cost {c * 1e4}", mk.futures_window, fut_years, cost=c))
    V.append(evaluate(mk, "futures 2d", mk.futures_window, fut_years, h=2))
    V.append(evaluate(mk, "futures 5d Tet 2025-26", mk.futures_window, [2025, 2026]))
    V.append(evaluate(mk, "futures 5d Tet 2018-24", mk.futures_window, range(2018, 2025)))
    V.append(evaluate(mk, "front-month naive 5d", mk.naive_window, fut_years))
    flagged = tuple(main_t.year[main_t.get("flag", "") != ""])
    if flagged:
        V.append(evaluate(mk, f"futures 5d without fallback {flagged}", mk.futures_window, fut_years, drop=flagged))

    pre = []
    for name, years in (("VN30", range(2013, 2018)), ("VNINDEX", range(2003, 2018))):
        fn = mk.index_window(load(name))
        t = tet_trades(mk, fn, years, 5)
        net = t.gross - COST
        ordn = np.mean([pool(mk, fn, y, 5, before=LAUNCH).mean() for y in t.year]) - COST
        pre.append(dict(series=name, n=len(t), first=t.year.min(), last=t.year.max(), mean_net_bp=net.mean() * 1e4,
                        ordinary_mean_bp=ordn * 1e4, same_way=bool(net.mean() > 0 and net.mean() > ordn)))
        hist = tet_trades(mk, fn, range(2001, 2027), 5)
        hist["net_bp"] = (hist.gross - COST) * 1e4
        hist.to_csv(OUT / f"by_year_{name}.csv", index=False, float_format="%.6f")
        long_years = range(2013 if name == "VN30" else 2003, 2027)
        for h in (5, 2):
            V.append(evaluate(mk, f"{name} full history {h}d", fn, long_years, h=h))
        V.append(evaluate(mk, f"{name} pre-launch 5d", fn, years))
        V.append(evaluate(mk, f"{name} Tet 2025-26 5d", fn, [2025, 2026]))

    pd.DataFrame(V).to_csv(OUT / "variants.csv", index=False, float_format="%.4f")
    pd.DataFrame(pre).to_csv(OUT / "pre_launch.csv", index=False, float_format="%.4f")

    m = V[0]
    checks = {"1 mean net > 0": m["mean_net_bp"] > 0, "2 placebo p <= 0.10": m["placebo_p"] <= 0.10,
              "3 every leave-one-out mean > 0": m["min_loo_bp"] > 0,
              "4 pre-launch index same way": any(p["same_way"] for p in pre)}
    lines = [f"{k}: {'PASS' if v else 'FAIL'}" for k, v in checks.items()]
    lines.append("VERDICT: " + ("PASS" if all(checks.values()) else "KILL"))
    (OUT / "verdict.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    with pd.option_context("display.width", 250):
        print(main_t.to_string(index=False))
        print(pd.DataFrame(pre).to_string(index=False))
        print(pd.DataFrame(V).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
