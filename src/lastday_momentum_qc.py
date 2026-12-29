"""Data quality checks for the late-day momentum test. Computes NO strategy return.

Reads data/raw_intraday/lastday_momentum/ and writes results/lastday_momentum/data_qc.md (summary statistics only,
no price rows). Usage: python3 src/lastday_momentum_qc.py
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from data_cap import ROOT

RAW = ROOT / "data" / "raw_intraday" / "lastday_momentum"
OUT = ROOT / "results" / "lastday_momentum"


def load(name: str) -> pd.DataFrame:
    d = pd.read_csv(RAW / f"{name}.csv", parse_dates=["ts"])
    d["date"] = d.ts.dt.normalize()
    d["hm"] = d.ts.dt.strftime("%H:%M")
    return d


def expiries(cal: pd.DatetimeIndex) -> list[pd.Timestamp]:
    """Third Thursday of each month, moved back to the previous trading day when it is not one."""
    out = []
    for m in pd.period_range(cal[0], cal[-1], freq="M"):
        first = m.start_time
        third = first + pd.Timedelta(days=(3 - first.weekday()) % 7 + 14)
        prior = cal[cal <= third]
        if third <= cal[-1] and len(prior):
            out.append(prior[-1])
    return out


def md(df: pd.DataFrame, index: bool = True) -> str:
    if index:
        df = df.reset_index()
    rows = [[str(x) for x in df.columns], ["---"] * df.shape[1]] + [[str(x) for x in r] for r in df.itertuples(index=False)]
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    f1, f2, v1 = load("dnse_F1M_1m"), load("dnse_F2M_1m"), load("vci_F1M_1m")
    raw_daily = {s: load(f"{s}_F1M_1d") for s in ("dnse", "vci", "vnd")}
    dups = {s: int(d.date.duplicated().sum()) for s, d in raw_daily.items()}
    daily = {s: d.drop_duplicates("date", keep="last").set_index("date").close for s, d in raw_daily.items()}
    L = ["# Late-day momentum: data quality", "", "Source: DNSE 1-minute VN30F1M/F2M (primary); VCI and VNDirect as checks.", ""]

    L += ["## Coverage", md(pd.DataFrame(
        [(n, len(d), d.date.nunique(), d.ts.min(), d.ts.max()) for n, d in (("dnse F1M 1m", f1), ("dnse F2M 1m", f2), ("vci F1M 1m", v1))],
        columns=["series", "bars", "days", "first", "last"]), False), ""]

    cal = pd.DatetimeIndex(sorted(set(daily["vci"].index) | set(daily["dnse"].index) | set(daily["vnd"].index)))
    cal = cal[cal >= f1.date.min()]
    miss = cal.difference(pd.DatetimeIndex(f1.date.unique()))
    L += [f"Trading days (union of daily bars) since first DNSE bar: {len(cal)}. Days with no DNSE F1M minute bar: {len(miss)}: "
          + (", ".join(str(d.date()) for d in miss) or "none") + ".", ""]

    # time zone and session hours
    g = f1.groupby("date")
    sess = pd.DataFrame({"first": g.hm.min(), "last": g.hm.max(), "bars": g.size()})
    sess["year"] = sess.index.year
    L += ["## Time zone and session hours (ICT)", md(sess.groupby("year").agg(
        days=("bars", "size"), median_bars=("bars", "median"), min_bars=("bars", "min"),
        first_bar_mode=("first", lambda s: s.mode()[0]), last_bar_mode=("last", lambda s: s.mode()[0]),
        first_bar_min=("first", "min"), last_bar_max=("last", "max"))), ""]
    out_hours = f1[~(f1.hm.between("08:45", "11:30") | f1.hm.between("13:00", "14:45"))]
    L += [f"Bars outside 08:45-11:30 / 13:00-14:45: {len(out_hours)}. Bars stamped 14:30-14:44: {int(f1.hm.between('14:30', '14:44').sum())}. "
          f"Bars stamped 11:30: {int((f1.hm == '11:30').sum())}.", ""]

    # missing minutes in the windows the test uses
    want = {"13:00-13:59": ("13:00", "13:59", 60), "14:00-14:29": ("14:00", "14:29", 30), "14:45 (ATC)": ("14:45", "14:45", 1)}
    rows = []
    for lab, (a, b, n) in want.items():
        c = f1[f1.hm.between(a, b)].groupby("date").size().reindex(sess.index, fill_value=0)
        rows.append((lab, f"{(1 - c.sum() / (n * len(c))) * 100:.2f}%", int((c == 0).sum())))
    L += ["## Missing minutes (DNSE F1M, days that have any bar)", md(pd.DataFrame(rows, columns=["window", "minutes missing", "days with none"]), False),
          "A minute with no trade has no bar, so a small missing share is not by itself an error.", ""]
    bad = f1[(f1[["open", "high", "low", "close"]] <= 0).any(axis=1) | (f1.high < f1[["open", "close"]].max(axis=1) - 1e-6)
             | (f1.low > f1[["open", "close"]].min(axis=1) + 1e-6)]
    L += [f"Duplicate timestamps: {int(f1.ts.duplicated().sum())}. Bars with non-positive or inconsistent OHLC: {len(bad)}.", ""]

    # contract rolls: on the day after expiry the continuous series should already be the next contract
    vol1, vol2 = f1.groupby("date").volume.sum(), f2.groupby("date").volume.sum()
    ratio = (vol2 / vol1).reindex(cal)
    exp = expiries(cal)
    roll = [cal[cal > e][0] for e in exp if (cal > e).any()]
    pos = {d: i for i, d in enumerate(cal)}
    r_exp, r_roll = ratio.reindex(exp).dropna(), ratio.reindex(roll).dropna()
    other = ratio.drop(index=[d for d in set(exp) | set(roll) if d in ratio.index]).dropna()
    v2drop = pd.Series({d: vol2.get(d, np.nan) / vol2.get(cal[pos[d] - 1], np.nan) for d in roll if pos[d] > 0}).dropna()
    L += ["## Contract rolls (volume test)", md(pd.DataFrame(
        [("expiry days", len(r_exp), round(r_exp.median(), 3)), ("first day after expiry", len(r_roll), round(r_roll.median(), 3)),
         ("all other days", len(other), round(other.median(), 3))], columns=["days", "n", "median F2M/F1M volume"]), False),
        f"F2M volume on the day after expiry / F2M volume on expiry day: median {v2drop.median():.3f}, share below 0.2: {(v2drop < 0.2).mean():.2f} (n {len(v2drop)}).",
        "A collapse on the day after expiry means VN30F1M then holds the old F2M contract, so that day's same-contract previous close is F2M's.", ""]
    late = [d for d, x in v2drop.items() if x >= 0.2]
    L += [f"Roll days where F2M volume did NOT collapse: {', '.join(str(d.date()) for d in late) or 'none'}.", ""]

    # second source: minute bars
    m = f1.set_index("ts")[["open", "high", "low", "close", "volume"]].join(
        v1.set_index("ts")[["open", "high", "low", "close", "volume"]], rsuffix="_v", how="outer")
    m = m[m.index >= v1.ts.min()]
    both = m.dropna()
    L += ["## Second source: DNSE vs VCI minute bars", f"From {v1.ts.min():%Y-%m-%d}: bars in both {len(both)}, DNSE only {int(m.close_v.isna().sum())}, "
          f"VCI only {int(m.close.isna().sum())}.",
          md(pd.DataFrame([(c, f"{(np.abs(both[c] - both[c + '_v']) < 0.051).mean() * 100:.3f}%",
                            round(float(np.abs(both[c] - both[c + '_v']).max()), 2)) for c in ("open", "high", "low", "close")],
                          columns=["field", "equal within 0.05 pt", "largest gap (points)"]), False), ""]

    # 5-minute fill for days with no 1-minute bars
    f5 = load("dnse_F1M_5m")
    one = f1.set_index("ts")[["open", "close"]]
    agg = one.groupby(one.index.floor("5min")).agg({"open": "first", "close": "last"})
    k = f5.set_index("ts")[["open", "close"]].join(agg, rsuffix="_1", how="inner")
    used = f5[f5.date.isin(miss)]
    still = miss.difference(pd.DatetimeIndex(f5.date.unique()))
    L += ["## 5-minute fill", f"Overlap with 1-minute days: {len(k)} five-minute bars; open equal {((k.open - k.open_1).abs() < 0.051).mean() * 100:.3f}%, "
          f"close equal {((k.close - k.close_1).abs() < 0.051).mean() * 100:.3f}%. Days filled from 5-minute bars: {used.date.nunique()} "
          f"(median {int(used.groupby('date').size().median())} bars a day). Days still with no intraday bar: "
          f"{', '.join(str(d.date()) for d in still) or 'none'}.", ""]
    comb = pd.concat([f1, used]).sort_values("ts")
    L += [f"Combined series: {comb.date.nunique()} days, {comb.date.min():%Y-%m-%d} to {comb.date.max():%Y-%m-%d}.", ""]

    # daily closes
    atc = comb[comb.hm == "14:45"].set_index("date").close
    rows = []
    for name, s in (("DNSE daily", daily["dnse"]), ("VCI daily", daily["vci"]), ("VNDirect daily", daily["vnd"])):
        j = pd.concat([atc, s], axis=1, join="inner", keys=["a", "b"]).dropna()
        d = (j.a - j.b).abs()
        rows.append((name, len(j), f"{(d < 0.051).mean() * 100:.2f}%", int((d > 1.0).sum()), round(float(d.max()), 2)))
    L += [f"Dates with two daily rows (last kept): " + ", ".join(f"{s} {n}" for s, n in dups.items()) + ".", ""]
    L += ["## Daily closes: DNSE 14:45 bar (combined series) vs daily bars", md(pd.DataFrame(rows, columns=["against", "days", "equal within 0.05 pt", "days off by > 1 pt", "largest gap"]), False), ""]
    j = pd.concat([atc, daily["vci"]], axis=1, join="inner", keys=["a", "b"]).dropna()
    off = j[(j.a - j.b).abs() > 1.0]
    L += ["Days off by more than 1 point against VCI daily: " + (", ".join(str(d.date()) for d in off.index[:40]) or "none")
          + (f" (+{len(off) - 40} more)" if len(off) > 40 else "") + ".", ""]
    (OUT / "data_qc.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
