"""Late-day momentum on VN30 futures.

PRE-REGISTERED in results/lastday_momentum/RULES.md (committed before this script was first run). Summary of the decision
rule: trade sign(s) from the first price after 14:00 to the 14:45 close when |s| (same-contract previous close -> 14:00)
exceeds the 75th percentile of the previous 250 days; 4.3 bp round trip. PASS only if mean net > 0, Newey-West t >= 2.0,
both halves > 0 and n >= 100; otherwise KILL.

Reads data/raw_intraday/lastday_momentum/. Writes results/lastday_momentum/{trades,summary}.csv and chart PNGs.
No price is written. Usage: python3 src/lastday_momentum.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from data_cap import DATA_CAP, ROOT
from lastday_momentum_qc import expiries, load

OUT = ROOT / "results" / "lastday_momentum"
COST, LOOKBACK, PCTL = 4.3, 250, 75


def combined(contract: str) -> dict:
    """date -> day's bars: 1-minute, or 5-minute when the date has no 1-minute bar."""
    one, five = load(f"dnse_{contract}_1m"), load(f"dnse_{contract}_5m")
    b = pd.concat([one, five[~five.date.isin(set(one.date))]]).sort_values("ts")
    b = b[b.date <= pd.Timestamp(DATA_CAP)]
    return dict(tuple(b.groupby("date")))


def pick(day, a: str, b: str, field: str, which: int) -> float:
    """`field` of the first (which=0) or last (which=-1) bar stamped in [a, b); NaN if none."""
    if day is None:
        return np.nan
    x = day[(day.hm >= a) & (day.hm < b)]
    return float(x[field].iloc[which]) if len(x) else np.nan


def build() -> pd.DataFrame:
    """One row per trading day: signal, threshold and the legs needed for the main test and robustness."""
    f1, f2 = combined("F1M"), combined("F2M")
    cal = pd.DatetimeIndex(sorted(set().union(*[set(load(f"{s}_F1M_1d").date) for s in ("dnse", "vci", "vnd")])))
    cal = cal[(cal >= min(f1)) & (cal <= pd.Timestamp(DATA_CAP))]
    exp = expiries(cal)
    roll = {cal[cal > e][0] for e in exp if (cal > e).any()}
    rows = []
    for prev, t in zip(cal[:-1], cal[1:]):
        day = f1.get(t)
        c = pick((f2 if t in roll else f1).get(prev), "14:45", "14:46", "close", -1)
        p = pick(day, "13:50", "14:00", "close", -1)
        rows.append(dict(date=t, s=p / c - 1, entry=pick(day, "14:00", "14:10", "open", 0),
                         entry1415=pick(day, "14:15", "14:25", "open", 0), exit=pick(day, "14:45", "14:46", "close", -1),
                         exit1430=pick(day, "14:20", "14:30", "close", -1), expiry=t in set(exp), roll=t in roll))
    d = pd.DataFrame(rows).set_index("date")
    a = d.s.dropna().abs()
    d["thr"] = a.rolling(LOOKBACK).quantile(PCTL / 100).shift(1)
    d["eligible"] = d.thr.notna() & d.s.notna()
    return d


def net(d: pd.DataFrame, mask: pd.Series, cost: float = COST, entry: str = "entry", exit_: str = "exit") -> pd.Series:
    x = d[mask & d[entry].notna() & d[exit_].notna()]
    return np.sign(x.s) * (x[exit_] / x[entry] - 1) * 1e4 - cost


def nw_t(r: np.ndarray) -> float:
    n = len(r)
    if n < 3:
        return np.nan
    e = r - r.mean()
    lags = int(np.floor(4 * (n / 100) ** (2 / 9)))
    v = e @ e / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return float(r.mean() / np.sqrt(v / n))


def boot_ci(r: np.ndarray, block: int = 5, draws: int = 10_000, seed: int = 1) -> tuple[float, float]:
    rng, n = np.random.default_rng(seed), len(r)
    k = int(np.ceil(n / block))
    starts = rng.integers(0, n - block + 1, size=(draws, k))
    idx = (starts[:, :, None] + np.arange(block)).reshape(draws, -1)[:, :n]
    lo, hi = np.percentile(r[idx].mean(axis=1), [2.5, 97.5])
    return float(lo), float(hi)


def stats(r: pd.Series, label: str) -> dict:
    v = r.to_numpy()
    n = len(v)
    lo, hi = boot_ci(v) if n >= 10 else (np.nan, np.nan)
    return dict(test=label, n=n, mean_bp=v.mean() if n else np.nan, nw_t=nw_t(v),
                plain_t=v.mean() / (v.std(ddof=1) / np.sqrt(n)) if n > 2 else np.nan, ci_lo=lo, ci_hi=hi,
                win_rate=(v > 0).mean() if n else np.nan, total_bp=v.sum())


def main() -> None:
    d = build()
    el = d.eligible
    big, small = el & (d.s.abs() > d.thr), el & (d.s.abs() <= d.thr) & (d.s.abs() > 0)
    main_r = net(d, big)
    mid = d[el].index[int(el.sum()) // 2]
    T = [stats(main_r, "MAIN"), stats(main_r[main_r.index < mid], "first half"), stats(main_r[main_r.index >= mid], "second half"),
         stats(net(d, big, cost=0), "gross (no cost)"), stats(net(d, big, cost=2.3), "cost 2.3 bp"),
         stats(net(d, big, cost=6.3), "cost 6.3 bp"), stats(net(d, big, exit_="exit1430"), "exit 14:30"),
         stats(net(d, big, entry="entry1415"), "entry 14:15"), stats(net(d, big & (d.s > 0)), "longs"),
         stats(net(d, big & (d.s < 0)), "shorts"), stats(net(d, big & ~d.expiry), "expiry days removed")]
    T += [stats(g, str(y)) for y, g in main_r.groupby(main_r.index.year)]
    T += [stats(net(d, small), "placebo: smaller-move days, net"), stats(net(d, small, cost=0), "placebo: smaller-move days, gross")]
    T = pd.DataFrame(T)
    m, h1, h2 = T.iloc[0], T.iloc[1], T.iloc[2]
    checks = {"mean net > 0": m.mean_bp > 0, "NW t >= 2.0": m.nw_t >= 2.0,
              "both halves > 0": h1.mean_bp > 0 and h2.mean_bp > 0, "n >= 100": m.n >= 100}
    verdict = "PASS" if all(checks.values()) else "KILL"

    OUT.mkdir(parents=True, exist_ok=True)
    T.round(3).to_csv(OUT / "summary.csv", index=False)
    pd.DataFrame({"date": main_r.index.date, "direction": np.sign(d.s[main_r.index]).astype(int), "net_bp": main_r.round(2).values}
                 ).to_csv(OUT / "trades.csv", index=False)
    print(T.round(3).to_string(index=False))
    print(f"\ncalendar days {len(d) + 1}; days with signal {int(d.s.notna().sum())}; eligible {int(el.sum())} "
          f"({d[el].index[0].date()} .. {d[el].index[-1].date()}); half split {mid.date()}")
    print(f"signal days {int(big.sum())}; dropped for missing entry/exit {int(big.sum()) - len(main_r)}; "
          f"days without signal {int(d.s.isna().sum())}; roll-day trades {int(d.roll[main_r.index].sum())}")
    print(checks, "->", verdict)
    charts(d, main_r, net(d, small), T, verdict)


def charts(d, main_r, placebo, T, verdict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, grey = "#2a6fdb", "#8a8f98"
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25, "font.size": 10})

    fig, ax = plt.subplots(figsize=(8, 4))
    for r, lab, col in ((main_r + COST, "before cost", grey), (main_r, f"after {COST} bp", blue)):
        ax.plot(r.index, r.cumsum() / 100, label=lab, color=col, lw=1.6)
    ax.axhline(0, color="black", lw=.8)
    ax.set_title(f"Big-move days: cumulative return (verdict: {verdict})")
    ax.set_ylabel("sum of trade returns, %")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "chart_cumulative.png", dpi=150)

    y = T[T.test.str.fullmatch(r"\d{4}")]
    fig, ax = plt.subplots(figsize=(8, 4))
    se = (y.mean_bp / y.nw_t).abs()
    ax.bar(y.test, y.mean_bp, color=blue, yerr=1.96 * se, error_kw=dict(ecolor=grey, capsize=3))
    ax.axhline(0, color="black", lw=.8)
    for x, (v, n) in enumerate(zip(y.mean_bp, y.n)):
        ax.annotate(f"n={n}", (x, 0), xytext=(0, -12 if v >= 0 else 4), textcoords="offset points", ha="center", fontsize=8)
    ax.set_title("Mean net return per trade by year (bar: approx. 95% interval)")
    ax.set_ylabel("bp")
    fig.tight_layout()
    fig.savefig(OUT / "chart_by_year.png", dpi=150)

    keep = ["MAIN", "first half", "second half", "cost 2.3 bp", "cost 6.3 bp", "exit 14:30", "entry 14:15", "longs", "shorts",
            "expiry days removed", "placebo: smaller-move days, net"]
    r = T.set_index("test").loc[keep]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    pos = np.arange(len(r))[::-1]
    ax.errorbar(r.mean_bp, pos, xerr=[r.mean_bp - r.ci_lo, r.ci_hi - r.mean_bp], fmt="o", color=blue, ecolor=grey, capsize=3)
    ax.axvline(0, color="black", lw=.8)
    ax.set_yticks(pos, [k.replace("MAIN", "MAIN TEST") for k in keep])
    ax.set_title("Mean net return per trade, bp (block-bootstrap 95% interval)")
    fig.tight_layout()
    fig.savefig(OUT / "chart_robustness.png", dpi=150)


if __name__ == "__main__":
    main()
