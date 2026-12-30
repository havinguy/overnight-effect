"""Limit-up exit rule backtest. Decision rule pre-registered in limitup/RULES.md (commit 64f6bb2, amendment 1 also pre-results).

PASS iff mean x > 0, date-clustered t >= 2.0, both halves (<=2018, >=2019) > 0, and mean - 10 bp > 0.
Usage: python3 src/limitup_backtest.py   (needs the snapshot written by src/limitup_fetch.py)
Event-level output holds vendor prices and stays inside the gitignored snapshot; only aggregates are committed.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from data_cap import DATA_CAP, ROOT  # noqa: E402

SNAP = ROOT / "data" / "snapshots" / "limitup_20261229"
OUT = ROOT / "limitup"
START = "2011-01-01"
FEE = 0.0025
LIQ = 1e9
CENSOR_FROM = "2026-11-01"


def _tick(raw: np.ndarray, date: np.ndarray) -> np.ndarray:
    old = np.select([raw < 50_000, raw < 100_000], [100, 500], 1000)
    new = np.select([raw < 10_000, raw < 50_000], [10, 50], 100)
    return np.where(date < "2016-09-12", old, new)


def limits(ref: np.ndarray, date: np.ndarray):
    """HOSE ceiling and floor implied by a reference price (ceiling rounds down, floor rounds up)."""
    band = np.where(date < "2013-01-15", 0.05, 0.07)
    up, dn = ref * (1 + band), ref * (1 - band)
    tu, td = _tick(up, date), _tick(dn, date)
    return np.floor(up / tu + 1e-6) * tu, np.ceil(dn / td - 1e-6) * td


def reference(d: pd.DataFrame):
    """(exchange reference, is-HOSE) per row, from ceiling and floor (RULES.md amendment 1).

    VCI's `ref` field is often left unadjusted on ex-dates, so it is used only when it reproduces both limits."""
    date = d.date.to_numpy(str)
    ref, ceil, flo = (d[c].to_numpy(float) for c in ("ref", "ceiling", "floor"))
    mid = (ceil + flo) / 2

    def fits(r):
        c, f = limits(r, date)
        return (r > 0) & (np.abs(c - ceil) < 0.5) & (np.abs(f - flo) < 0.5)

    out, hose = ref.copy(), fits(ref)
    step = _tick(mid, date)
    base = np.round(mid / step) * step
    for k in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6):  # nearest tick to the midpoint first
        cand = base + k * step
        new = ~hose & fits(cand)
        out[new], hose[new] = cand[new], True
    with np.errstate(divide="ignore", invalid="ignore"):
        use_mid = ~hose & (mid > 0) & (np.abs(mid / ref - 1) > 0.005)
    out[use_mid] = mid[use_mid]
    # corrupt limits (e.g. 2021-04-12): a traded price outside them means they cannot be used
    px = d[["open", "close"]].to_numpy(float)
    bad = (d.volume.to_numpy() > 0) & (((px > 0) & ((px > ceil[:, None] + 0.5) | (px < flo[:, None] - 0.5))).any(axis=1))
    out[bad], hose[bad] = ref[bad], False
    return out, hose, bad


def load():
    vni = pd.read_csv(SNAP / "VNINDEX.csv", parse_dates=["date"])
    vni["date"] = vni["date"].dt.strftime("%Y-%m-%d")
    vni = vni[vni.date <= DATA_CAP].reset_index(drop=True)
    cal = {d: i for i, d in enumerate(vni.date)}
    stocks = {}
    for f in sorted((SNAP / "prices").glob("*.csv.gz")):
        d = pd.read_csv(f)
        d = d[d.date <= DATA_CAP].sort_values("date").drop_duplicates("date").reset_index(drop=True)
        if d.empty:
            continue
        d["ref_vci"] = d.ref
        d["ref"], d["hose"], d["bad"] = reference(d)
        d["traded"] = (d.volume > 0) & (d.open > 0) & (d.ref > 0) & (d.close > 0)
        d["liq"] = d.value.fillna(0).rolling(20, min_periods=20).median().shift(1)
        stocks[f.name.split(".")[0]] = d
    # a date with limits broken on over 5% of traded rows is corrupt as a whole
    both = pd.concat([d.loc[d.volume > 0, ["date", "bad"]] for d in stocks.values()])
    share = both.groupby("date").bad.mean()
    corrupt = set(share[share > 0.05].index)
    for d in stocks.values():
        m = d.date.isin(corrupt)
        d.loc[m, "ref"], d.loc[m, "hose"] = d.loc[m, "ref_vci"], False
    print("corrupt-limit dates:", sorted(corrupt))
    return stocks, vni, cal


def basket(stocks) -> pd.Series:
    """Cap-weighted HOSE open/ref - 1 per date, weights = previous row's market cap."""
    parts = []
    for d in stocks.values():
        m = d.hose & d.traded
        parts.append(pd.DataFrame({"date": d.date[m], "r": d.open[m] / d.ref[m] - 1, "w": d.mcap.shift(1)[m]}))
    p = pd.concat(parts).dropna()
    p = p[p.w > 0]
    return (p.r * p.w).groupby(p.date).sum() / p.w.groupby(p.date).sum()


def exit_trade(a: dict, t: int, cal: dict, vni, mkt, px: str):
    """Return (status, H, m, m_vniopen, s, exdate) for a sale at the ceiling close of row t."""
    n, carry = len(a["date"]), 1.0
    dt_ = a["date"][t]
    for s in range(t + 1, n):
        if not a["traded"][s]:
            continue
        locked = a["high"][s] <= a["floor"][s] + 0.5
        if locked:
            carry *= a["close"][s] / a["ref"][s]
            continue
        ds = a["date"][s]
        if ds not in cal:
            continue
        it, js = cal[dt_], cal[ds]
        nxt = js == it + 1
        H = carry * a[px][s] / a["ref"][s] - 1
        moved = (not nxt) and (not a["hose"][s]) and a["ceiling"][s] / a["ref"][s] - 1 > 0.08
        if moved:
            H = a[px][s] / a["close"][t] - 1
        I = vni.close.to_numpy()
        if px == "open":
            m = mkt.get(ds, np.nan)
            if not nxt:
                m = I[js - 1] / I[it] * (1 + m) - 1
            m2 = vni.open.to_numpy()[js] / I[it] - 1
        else:
            m = m2 = I[js] / I[it] - 1
        prev_close = a["close"][s - 1]
        exd = abs(a["ref"][s] / prev_close - 1) > 0.001 if prev_close > 0 else False
        return "ok", H, m, m2, s, exd
    if a["date"][-1] < CENSOR_FROM:
        I = vni.close.to_numpy()
        js = min(cal.get(a["date"][-1], len(I) - 1), len(I) - 1)
        m = I[js] / I[cal[dt_]] - 1
        return "lost", -1.0, m, m, n - 1, False
    return "censored", np.nan, np.nan, np.nan, -1, False


def build(stocks, vni, cal, mkt, kind: str, px: str = "open") -> pd.DataFrame:
    rows = []
    for sym, d in stocks.items():
        a = {c: d[c].to_numpy() for c in d.columns}
        at_ceil = a["hose"] & (a["volume"] > 0) & (np.abs(a["close"] - a["ceiling"]) < 0.5)
        base = a["hose"] & (a["volume"] > 0) & (a["liq"] >= LIQ) & (a["date"] >= START) & (a["date"] < DATA_CAP)
        if kind == "ceiling":
            sel = base & at_ceil
        else:  # placebo: ordinary up day
            sel = base & (a["close"] > a["ref"]) & (a["close"] < a["ceiling"] - 0.5)
        for t in np.flatnonzero(sel):
            if a["date"][t] not in cal:
                continue
            status, H, m, m2, s, exd = exit_trade(a, t, cal, vni, mkt, px)
            rows.append((sym, a["date"][t], status, H, m, m2, a["mcap"][t], bool(t > 0 and at_ceil[t - 1]), exd,
                         a["date"][s] if s >= 0 else "", cal.get(a["date"][s], 0) - cal[a["date"][t]] if s >= 0 else 0))
    return pd.DataFrame(rows, columns=["sym", "date", "status", "H", "m", "m_vni", "mcap", "repeat", "exdate", "exit", "gap"])


def stat(x: pd.Series, dates: pd.Series) -> dict:
    k = x.notna()
    x, dates = x[k], dates[k]
    n, mu = len(x), x.mean()
    g = (x - mu).groupby(dates).sum()
    G = len(g)
    se = np.sqrt(G / (G - 1) * (g ** 2).sum()) / n if G > 1 else np.nan
    return {"n": n, "dates": G, "mean_bp": mu * 1e4, "se_bp": se * 1e4, "t": mu / se,
            "lo_bp": (mu - 1.96 * se) * 1e4, "hi_bp": (mu + 1.96 * se) * 1e4}


def excess(e: pd.DataFrame, fee: float = FEE, extra: float = 0.0, col: str = "m") -> pd.Series:
    return (1 - fee) * e.H - (e[col] if col else 0) - extra


def main() -> None:
    stocks, vni, cal = load()
    mkt = basket(stocks)
    raw = build(stocks, vni, cal, mkt, "ceiling")
    e = raw[raw.status != "censored"].copy()
    e["x"] = excess(e)
    e = e[e.x.notna()]
    out = []

    def add(group, name, frame, x):
        out.append({"group": group, "name": name, **stat(x, frame.date)})

    add("main", "all events", e, e.x)
    add("main", "2011-2018", e[e.date <= "2018-12-31"], e.x[e.date <= "2018-12-31"])
    add("main", "2019-2026", e[e.date >= "2019-01-01"], e.x[e.date >= "2019-01-01"])
    add("main", "extra 10bp", e, e.x - 0.001)
    for y, f in e.groupby(e.date.str[:4]):
        add("year", y, f, f.x)
    terc = e.groupby(e.date.str[:4]).mcap.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
    for k, name in enumerate(["small", "mid", "large"]):
        add("size", name, e[terc == k], e.x[terc == k])
    add("streak", "first", e[~e.repeat], e.x[~e.repeat])
    add("streak", "repeated", e[e.repeat], e.x[e.repeat])
    add("robust", "20bp extra", e, e.x - 0.002)
    c = build(stocks, vni, cal, mkt, "ceiling", px="close")
    c = c[c.status != "censored"]
    add("robust", "next close", c, excess(c))
    p = build(stocks, vni, cal, mkt, "placebo")
    p = p[p.status != "censored"]
    add("robust", "placebo up days", p, excess(p))
    add("robust", "ex-dates removed", e[~e.exdate], e.x[~e.exdate])
    add("robust", "VNINDEX open as market", e, excess(e, col="m_vni"))
    add("robust", "no market adjustment", e, excess(e, col=None))
    daily = e.groupby("date").x.mean()
    add("robust", "equal weight per date", pd.DataFrame({"date": daily.index}), pd.Series(daily.to_numpy()))

    res = pd.DataFrame(out)
    OUT.mkdir(exist_ok=True)
    res.to_csv(OUT / "results.csv", index=False, float_format="%.3f")
    main_ = res[res.group == "main"].set_index("name")
    a = main_.loc["all events"]
    checks = {"mean>0": a.mean_bp > 0, "t>=2": a.t >= 2.0,
              "both halves>0": bool((main_.loc[["2011-2018", "2019-2026"], "mean_bp"] > 0).all()),
              "mean-10bp>0": main_.loc["extra 10bp"].mean_bp > 0}
    verdict = "PASS" if all(checks.values()) else "KILL"

    gross = e.H
    diag = {"symbols_loaded": len(stocks), "events": len(e), "symbols_with_events": e.sym.nunique(),
            "censored": int((raw.status == "censored").sum()), "lost_-100pct": int((e.status == "lost").sum()),
            "exit_not_next_session": int((e.gap > 1).sum()), "ex_date_exits": int(e.exdate.sum()),
            "no_market_value": int((raw.status != "censored").sum() - len(e)),
            "abs_H_over_25pct": int((e.H.abs() > 0.25).sum()),
            "mean_H_bp": gross.mean() * 1e4, "median_H_bp": gross.median() * 1e4, "mean_market_bp": e.m.mean() * 1e4,
            "median_x_bp": e.x.median() * 1e4, "share_x_positive": (e.x > 0).mean(),
            "share_open_above_close": (e.H > 0).mean(), "share_open_below_close": (e.H < 0).mean(),
            "placebo_n": len(p), "x_p01_bp": e.x.quantile(0.01) * 1e4, "x_p05_bp": e.x.quantile(0.05) * 1e4}
    pd.Series(diag).to_csv(OUT / "diagnostics.csv", header=False, float_format="%.4f")
    e.to_csv(SNAP / "events.csv", index=False)
    charts(res, e)
    print(res.to_string(index=False, float_format="%.2f"))
    print(pd.Series(diag).to_string())
    print(checks, "VERDICT:", verdict)


def charts(res: pd.DataFrame, e: pd.DataFrame) -> None:
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
    blue, grey = "#2a78d6", "#777777"

    y = res[res.group == "year"]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(y.name, y.mean_bp, color=blue, width=0.7)
    ax.errorbar(y.name, y.mean_bp, yerr=1.96 * y.se_bp, fmt="none", ecolor=grey, capsize=3)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("mean extra return, bp")
    ax.set_title("Hold overnight minus sell at ceiling close, by year (95% CI)")
    fig.tight_layout()
    fig.savefig(OUT / "chart_by_year.png", dpi=130)

    r = res[res.group.isin(["main", "size", "streak", "robust"])].iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.errorbar(r.mean_bp, range(len(r)), xerr=1.96 * r.se_bp, fmt="o", color=blue, ecolor=grey, capsize=3)
    ax.set_yticks(range(len(r)), r.name)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("mean extra return, bp (95% CI, clustered by date)")
    ax.set_title("Main result and pre-registered checks")
    fig.tight_layout()
    fig.savefig(OUT / "chart_checks.png", dpi=130)

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.hist(e.x.clip(-0.1, 0.1) * 100, bins=80, color=blue)
    ax.axvline(0, color="black", lw=0.8)
    ax.axvline(e.x.mean() * 100, color="#d0021b", lw=1.2, label=f"mean {e.x.mean() * 1e4:.0f} bp")
    ax.axvline(e.x.median() * 100, color="#d0021b", lw=1.2, ls="--", label=f"median {e.x.median() * 1e4:.0f} bp")
    ax.legend(frameon=False)
    ax.set_xlabel("extra return per event, % (clipped at +/-10)")
    ax.set_ylabel("events")
    ax.set_title("Distribution of the extra return from waiting")
    fig.tight_layout()
    fig.savefig(OUT / "chart_distribution.png", dpi=130)


if __name__ == "__main__":
    main()
