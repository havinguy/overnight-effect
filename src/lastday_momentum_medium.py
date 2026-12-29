"""Numbers and charts for the Medium draft (results/lastday_momentum/medium/).

POST HOC: the alternative readings below were not pre-registered and cannot change the KILL verdict. Each changes one
thing in the committed rules. Writes alt_readings.csv, extra_numbers.csv and chart PNGs. No price is written.
Usage: python3 src/lastday_momentum_medium.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import lastday_momentum as M
from data_cap import DATA_CAP, ROOT
from lastday_momentum_qc import expiries, load

OUT = ROOT / "results" / "lastday_momentum" / "medium"
TEXT, SECOND, GRID, BLUE, ORANGE, GREY = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#9c9c9c"
SOURCE = "Source: DNSE intraday bars, VN30 front-month futures, 2019-08 to 2026-11. Author's calculation."


def run(five_fill=True, roll_fix=True, signal_end="14:00", entry_from="14:00") -> tuple[pd.Series, int]:
    """Net trade returns under one reading; the defaults are the committed rules."""
    bars = {}
    for c in ("F1M", "F2M"):
        if five_fill:
            bars[c] = M.combined(c)
        else:
            b = load(f"dnse_{c}_1m")
            bars[c] = dict(tuple(b[b.date <= pd.Timestamp(DATA_CAP)].groupby("date")))
    cal = pd.DatetimeIndex(sorted(set().union(*[set(load(f"{s}_F1M_1d").date) for s in ("dnse", "vci", "vnd")])))
    cal = cal[(cal >= pd.Timestamp("2018-08-13")) & (cal <= pd.Timestamp(DATA_CAP))]
    roll = {cal[cal > e][0] for e in expiries(cal) if (cal > e).any()} if roll_fix else set()
    ten_later = (pd.Timestamp("2000-01-01 " + entry_from).floor("10min") + pd.Timedelta(minutes=10)).strftime("%H:%M")
    rows = []
    for prev, t in zip(cal[:-1], cal[1:]):
        day = bars["F1M"].get(t)
        c = M.pick(bars["F2M" if t in roll else "F1M"].get(prev), "14:45", "14:46", "close", -1)
        p = M.pick(day, "13:50", signal_end, "close", -1)
        rows.append(dict(date=t, s=p / c - 1, entry=M.pick(day, entry_from, ten_later, "open", 0),
                         exit=M.pick(day, "14:45", "14:46", "close", -1)))
    d = pd.DataFrame(rows).set_index("date")
    d["thr"] = d.s.dropna().abs().rolling(M.LOOKBACK).quantile(M.PCTL / 100).shift(1)
    big = d.thr.notna() & (d.s.abs() > d.thr)
    return M.net(d, big), int(big.sum())


READINGS = [("The rules as written", {}),
            ("Skip the 5-minute backup data", dict(five_fill=False)),
            ("Ignore the contract change after expiry", dict(roll_fix=False)),
            ("Take the signal price at 13:59", dict(signal_end="13:59")),
            ("Enter one minute later (14:01)", dict(entry_from="14:01")),
            ("Enter five minutes later (14:05)", dict(entry_from="14:05"))]


def halves(r: pd.Series) -> dict:
    """Half means, split at the committed split date (RULES.md), so the other three pass conditions can be read off."""
    d = M.build()
    mid = d[d.eligible].index[int(d.eligible.sum()) // 2]
    return dict(first_half_bp=round(r[r.index < mid].mean(), 3), second_half_bp=round(r[r.index >= mid].mean(), 3))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    alt = []
    for name, kw in READINGS:
        r, _ = run(**kw)
        alt.append(dict(reading=name, n=len(r), mean_bp=round(r.mean(), 3), nw_t=round(M.nw_t(r.to_numpy()), 3), **halves(r)))
    alt = pd.DataFrame(alt)
    alt.to_csv(OUT / "alt_readings.csv", index=False)
    print(alt.to_string(index=False))

    tr = pd.read_csv(OUT.parent / "trades.csv", parse_dates=["date"]).set_index("date")
    summ = pd.read_csv(OUT.parent / "summary.csv").set_index("test")
    assert abs(alt.nw_t[0] - summ.nw_t["MAIN"]) < 0.001, "default reading must reproduce the committed result"
    d = M.build()
    five_days = set(load("dnse_F1M_5m").date) - set(load("dnse_F1M_1m").date)
    early = tr.net_bp[tr.index.year.isin([2020, 2021])].sum()
    x = dict(total_net_pct=tr.net_bp.sum() / 100, total_gross_pct=(tr.net_bp + M.COST).sum() / 100,
             share_2020_2021_of_net=early / tr.net_bp.sum(), trades_2020_2021=int(tr.index.year.isin([2020, 2021]).sum()),
             mean_net_other_years_bp=tr.net_bp[~tr.index.year.isin([2020, 2021])].mean(), eligible_days=int(d.eligible.sum()),
             trades_on_5min_days=int(tr.index.isin(five_days).sum()))
    pd.Series(x, name="value").round(4).rename_axis("number").to_csv(OUT / "extra_numbers.csv")
    print(x)
    charts(tr, summ, alt)


def charts(tr, summ, alt) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.color": TEXT, "axes.labelcolor": SECOND,
                         "xtick.color": SECOND, "ytick.color": SECOND, "axes.edgecolor": GRID, "figure.facecolor": "white",
                         "axes.facecolor": "white", "axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "xtick.major.size": 0, "ytick.major.size": 0})

    def frame(title, sub, height=5.4):
        fig, ax = plt.subplots(figsize=(7, height))
        fig.text(.03, .975, title, fontsize=16, fontweight="bold", va="top")
        fig.text(.03, .975 - 0.62 / height, sub, fontsize=11.5, color=SECOND, va="top")
        fig.text(.03, .02, SOURCE, fontsize=8.5, color=SECOND)
        ax.set_axisbelow(True)
        return fig, ax

    def save(fig, name, **adj):
        fig.subplots_adjust(**adj)
        fig.savefig(OUT / name, dpi=200)
        plt.close(fig)

    fig, ax = frame("Costs take over a third of the gain", "Sum of all trade returns, %, before and after costs")
    for r, col, lab in (((tr.net_bp + M.COST).cumsum() / 100, ORANGE, "before costs"), (tr.net_bp.cumsum() / 100, BLUE, "after costs")):
        ax.plot(r.index, r, color=col, lw=2.2)
        ax.annotate(f"{lab}\n{r.iloc[-1]:.0f}%", (r.index[-1], r.iloc[-1]), xytext=(6, 0), textcoords="offset points",
                    color=col, fontsize=11, va="center", fontweight="bold")
    ax.grid(axis="y", color=GRID)
    ax.axhline(0, color=GREY, lw=1)
    save(fig, "chart1_cumulative.png", left=.08, right=.82, top=.82, bottom=.12)

    y = summ[summ.index.str.fullmatch(r"\d{4}")]
    fig, ax = frame("2020 and 2021 carried the result", "Average return per trade after costs, in basis points (0.01%)")
    ax.bar(y.index, y.mean_bp, color=[BLUE if k in ("2020", "2021") else GREY for k in y.index], width=.68)
    for i, v in enumerate(y.mean_bp):
        ax.annotate(f"{v:+.0f}" if round(v) else "0", (i, v), xytext=(0, 4 if v >= 0 else -4), textcoords="offset points", ha="center",
                    va="bottom" if v >= 0 else "top", fontsize=11)
    ax.axhline(0, color=GREY, lw=1)
    ax.set_yticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_ylim(min(y.mean_bp) - 3, max(y.mean_bp) + 3)
    ax.set_xticks(range(len(y)), [f"{k}\n{int(n)}" for k, n in zip(y.index, y.n)], fontsize=10.5)
    fig.text(.03, .07, "Small numbers under each year: trades that year. 2019 and 2026 are part years.", fontsize=9, color=SECOND)
    save(fig, "chart2_by_year.png", left=.05, right=.97, top=.80, bottom=.20)

    fig, ax = frame("Some readings pass. The written one fails.", "Test score (t-statistic) under each reading. Pass mark: 2.0", 5.6)
    pos = np.arange(len(alt))[::-1]
    ax.barh(pos, alt.nw_t, color=[BLUE] + [GREY] * (len(alt) - 1), height=.5)
    for p, name, t in zip(pos, alt.reading, alt.nw_t):
        ax.text(0, p + .36, name, fontsize=11, va="bottom", fontweight="bold" if p == pos[0] else "normal")
        ax.text(.04, p, f"{t:.3f}", va="center", fontsize=11, color="white", fontweight="bold")
    ax.axvline(2.0, color=ORANGE, lw=2)
    ax.text(2.0, pos[0] + .75, "2.0", color=ORANGE, ha="center", va="center", fontsize=11, fontweight="bold",
            bbox=dict(facecolor="white", edgecolor="none", pad=2))
    ax.set_xlim(0, 2.6)
    ax.set_ylim(-.45, len(alt) - .1)
    ax.set_yticks([])
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    fig.text(.03, .065, "Grey bars were tried after the result was known. None of them counts.", fontsize=9, color=SECOND)
    save(fig, "chart3_readings.png", left=.03, right=.97, top=.83, bottom=.11)


if __name__ == "__main__":
    main()
