"""Edge 4: intraday noise-band breakout on VN30F. PRE-REGISTERED in RULES.md (pushed before this was first run).

PASS only if daily net mean > 0 with Newey-West t >= 2, both halves > 0, > 0 at two ticks, > 0 without the best 5% of days
and most years positive. Writes trades.csv, summary.csv, chart.png here (no prices). Usage: python3 run.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
from data_cap import DATA_CAP                                    # noqa: E402

RAW = ROOT / "data" / "raw_intraday" / "edge04"
CHECKS = ["09:30", "10:00", "10:30", "11:00", "13:30", "14:00"]
CHECKS15 = [f"{h:02d}:{m:02d}" for h, m in (divmod(t, 60) for t in [*range(555, 676, 15), *range(795, 856, 15)])]
FEE, TICK, MULT, DNSE_VND = 2.2e-4, 0.1, 100_000, 1_000


def mins(s: str) -> int:
    return int(s[:2]) * 60 + int(s[3:])


def load(name: str) -> pd.DataFrame:
    d = pd.read_csv(RAW / f"{name}.csv", parse_dates=["ts"])
    d["date"], d["m"] = d.ts.dt.normalize(), d.ts.dt.hour * 60 + d.ts.dt.minute
    return d[d.date <= pd.Timestamp(DATA_CAP)].sort_values("ts")


def bars(c: str) -> dict:
    """date -> (minute, open, close, is_five_minute)."""
    one, five = load(f"dnse_{c}_1m"), load(f"dnse_{c}_5m")
    have = set(one.date)
    out = {}
    for src, is5 in ((one, False), (five[~five.date.isin(have)], True)):
        for d, g in src.groupby("date"):
            out[d] = (g.m.to_numpy(), g.open.to_numpy(), g.close.to_numpy(), is5)
    return out


def pick(day, a: int, b: int, col: int, which: int = 0) -> float:
    """col 1 = open, 2 = close of the first (which=0) or last (-1) bar stamped in [a, b)."""
    if day is None:
        return np.nan
    i, j = np.searchsorted(day[0], [a, b])
    return float(day[col][i if which == 0 else j - 1]) if j > i else np.nan


def calendar() -> tuple[pd.DatetimeIndex, set, set]:
    cal = pd.DatetimeIndex(sorted(set().union(*[set(load(f"{s}_F1M_1d").date) for s in ("dnse", "vci", "vnd")])))
    exp = []
    for m in pd.period_range(cal[0], cal[-1], freq="M"):
        third = m.start_time + pd.Timedelta(days=(3 - m.start_time.weekday()) % 7 + 14)
        if third <= cal[-1] and (cal <= third).any():
            exp.append(cal[cal <= third][-1])
    return cal, set(exp), {cal[cal > e][0] for e in exp if (cal > e).any()}


def prepare(checks: list[str], f1: dict, f2: dict, cal, roll) -> pd.DataFrame:
    """One row per day: O, C_prev, P(T) and sigma(T) for each check."""
    rows = []
    for prev, t in zip([None, *cal[:-1]], cal):     # the first day has no C_prev but belongs to the sigma history
        day = f1.get(t)
        if day is None:
            continue
        o = pick(day, mins("08:45"), mins("09:06"), 1)
        c = np.nan if prev is None else pick((f2 if t in roll else f1).get(prev), mins("14:45"), mins("14:46"), 2, -1)
        rows.append(dict(date=t, O=o, C=c, **{T: pick(day, mins(T) - 5, mins(T), 2, -1) for T in checks}))
    d = pd.DataFrame(rows).set_index("date")
    for T in checks:
        a = (d[T] / d.O - 1).abs().dropna()
        d["s" + T] = a.rolling(14).mean().shift(1).reindex(d.index)
    # a day is in the sample when O, C_prev and 14 earlier days exist
    d["ok"] = d.O.notna() & d.C.notna() & (d.O.notna().cumsum().shift(1) >= 14)
    return d[d.ok]


def trade(d: pd.DataFrame, f1: dict, checks: list[str], width: float = 1.0, delay: int = 0, long_only: bool = False) -> pd.DataFrame:
    """Round trips as (date, side, entry price, exit price), before costs."""
    out = []
    for t, row in d.iterrows():
        day = f1[t]
        pos, entry = 0, np.nan
        for T in checks:
            p, s = row[T], row["s" + T]
            if np.isnan(p) or np.isnan(s):
                continue
            up, lo = max(row.O, row.C) * (1 + width * s), min(row.O, row.C) * (1 - width * s)
            want = 1 if p > up else -1 if p < lo else 0
            if long_only:
                want = max(want, 0)
            if want == pos:
                continue
            fill = pick(day, mins(T) + delay, mins(T) + delay + 5, 1)
            if np.isnan(fill):
                continue
            if pos:
                out.append((t, pos, entry, fill))
            pos, entry = want, fill
        if pos:
            x = pick(day, mins("14:25"), mins("14:30"), 2, -1) if day[3] else pick(day, mins("14:29"), mins("14:30"), 1)
            if np.isnan(x):
                x = pick(day, 0, mins("14:30"), 2, -1)
            out.append((t, pos, entry, x))
    return pd.DataFrame(out, columns=["date", "side", "entry", "exit"])


def net(tr: pd.DataFrame, ticks: int = 1, commission: int = 0) -> pd.DataFrame:
    """Net return on notional and net VND for one contract."""
    pts = tr.side * (tr.exit - tr.entry) - 2 * ticks * TICK - FEE * tr.entry - 2 * commission / MULT
    return tr.assign(net=pts / tr.entry, vnd=pts * MULT)


def nw_t(v: np.ndarray) -> float:
    n = len(v)
    e = v - v.mean()
    L = int(np.floor(4 * (n / 100) ** (2 / 9)))
    s = e @ e / n
    for k in range(1, L + 1):
        s += 2 * (1 - k / (L + 1)) * (e[k:] @ e[:-k]) / n
    return float(v.mean() / np.sqrt(s / n))


def evaluate(tr: pd.DataFrame, days: pd.DatetimeIndex, label: str) -> tuple[dict, pd.Series]:
    g = tr.groupby("date")
    daily = (g.net.sum() * 1e4).reindex(days, fill_value=0.0)
    vnd = g.vnd.sum().reindex(days, fill_value=0.0)
    v = daily.to_numpy()
    h = len(v) // 2
    keep = np.sort(v)[: len(v) - int(np.ceil(0.05 * len(v)))]
    years = daily.groupby(daily.index.year).sum()
    cum = np.concatenate([[0], vnd.cumsum().to_numpy()])
    return dict(test=label, days=len(v), trades=len(tr), mean_day_bp=v.mean(), nw_t=nw_t(v), first_half_bp=v[:h].mean(),
                second_half_bp=v[h:].mean(), ex_best5_bp=keep.mean(), years_pos=int((years > 0).sum()), years=len(years),
                mean_trade_bp=tr.net.mean() * 1e4, total_vnd_m=vnd.sum() / 1e6,
                worst_fall_vnd_m=(cum - np.maximum.accumulate(cum)).min() / 1e6), daily


def main() -> None:
    f1, f2 = bars("F1M"), bars("F2M")
    cal, exp, roll = calendar()
    cal = cal[(cal >= min(f1)) & (cal <= pd.Timestamp(DATA_CAP))]
    d = prepare(CHECKS, f1, f2, cal, roll)
    days = d.index
    base = trade(d, f1, CHECKS)
    T = []
    main_row, daily = evaluate(net(base), days, "MAIN")
    two, _ = evaluate(net(base, ticks=2), days, "two ticks a side")
    T += [main_row, two, evaluate(net(base, ticks=0).assign(), days, "no slippage")[0],
          evaluate(base.assign(net=base.side * (base.exit - base.entry) / base.entry, vnd=base.side * (base.exit - base.entry) * MULT), days, "gross")[0],
          evaluate(net(base, commission=DNSE_VND), days, "with DNSE commission")[0],
          evaluate(net(trade(d, f1, CHECKS, long_only=True)), days, "long only")[0],
          evaluate(net(trade(d, f1, CHECKS, width=1.5)), days, "range 1.5x wider")[0],
          evaluate(net(trade(prepare(CHECKS15, f1, f2, cal, roll), f1, CHECKS15)), days, "15-minute checks")[0],
          evaluate(net(base[~base.date.isin(exp)]), days[~days.isin(exp)], "expiry days left out")[0],
          evaluate(net(trade(d, f1, CHECKS, delay=1)), days, "fills one minute later")[0]]
    T = pd.DataFrame(T)
    checks = {"mean > 0 and t >= 2": bool(main_row["mean_day_bp"] > 0 and main_row["nw_t"] >= 2),
              "both halves > 0": bool(min(main_row["first_half_bp"], main_row["second_half_bp"]) > 0),
              "two ticks > 0": bool(two["mean_day_bp"] > 0), "without best 5% > 0": bool(main_row["ex_best5_bp"] > 0),
              "most years > 0": bool(main_row["years_pos"] > main_row["years"] / 2)}
    verdict = "PASS" if all(checks.values()) else "KILL"
    T.round(3).to_csv(HERE / "summary.csv", index=False)
    n = net(base)
    pd.DataFrame({"date": n.date.dt.date, "direction": n.side.astype(int), "net_bp": (n.net * 1e4).round(2),
                  "net_vnd": n.vnd.round(0).astype(int)}).to_csv(HERE / "trades.csv", index=False)
    years = daily.groupby(daily.index.year).sum()
    years.round(1).rename("net_bp").rename_axis("year").to_csv(HERE / "by_year.csv")
    print(T.round(3).T.to_string())
    print(years.round(1).to_string())
    print(f"{days[0].date()} .. {days[-1].date()}; days with a trade {n.date.nunique()}; half split {days[len(days) // 2].date()}")
    print(checks, "->", verdict)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6"})
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(days, n.groupby("date").vnd.sum().reindex(days, fill_value=0).cumsum() / 1e6, color="#257de0", lw=1.5)
    ax.axhline(0, color="black", lw=.8)
    ax.set_title(f"One contract, net of costs (verdict: {verdict})")
    ax.set_ylabel("VND million")
    fig.tight_layout()
    fig.savefig(HERE / "chart.png", dpi=150)


if __name__ == "__main__":
    main()
