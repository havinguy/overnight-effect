"""Stress test of the fixed limit-up exit rule. Questions and verdict rules: limitup/VALIDATION_PLAN.md
(commit b67af4b, before any of these numbers). Nothing is tuned; every listed cut is printed and saved.

Usage: python3 src/limitup_validate.py   (after limitup_backtest.py, limitup_minute.py, limitup_cafef.py)
Writes aggregates only to limitup/validation_cuts.csv and limitup/validation_q1.csv.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import limitup_backtest as bt  # noqa: E402

rows: list[dict] = []


def add(q: str, cut: str, x: pd.Series, dates: pd.Series, **extra) -> dict:
    r = {"q": q, "cut": cut, **bt.stat(x, dates), **extra}
    rows.append(r)
    return r


def features(e: pd.DataFrame, stocks: dict, vni: pd.DataFrame) -> pd.DataFrame:
    """Everything here is known at the close of t."""
    breadth = pd.concat([d.loc[d.hose & (d.volume > 0), ["date"]].assign(
        fl=(d.close <= d.floor + 0.5), ce=(d.close >= d.ceiling - 0.5)) for d in stocks.values()])
    breadth = breadth.groupby("date")[["fl", "ce"]].mean()
    ix = vni.set_index("date").close
    below = ix < ix.rolling(200, min_periods=200).mean()
    ret = ix.pct_change()
    out = []
    for sym, g in e.groupby("sym"):
        d = stocks[sym].reset_index(drop=True)
        pos = pd.Series(d.index, index=d.date)
        day = np.where(d.volume > 0, d.close / d.ref, 1.0)
        cum = pd.Series(np.log(np.where(np.isfinite(day) & (day > 0), day, 1.0))).cumsum()
        vmed = d.volume.rolling(20, min_periods=20).median().shift(1)
        for i, r in g.iterrows():
            t = int(pos[r.date])
            out.append((i, d.low[t] >= d.ceiling[t] - 0.5, d.open[t] >= d.ceiling[t] - 0.5, d.liq[t],
                        cum[t - 1] - cum[max(t - 6, 0)], cum[t - 1] - cum[max(t - 21, 0)], d.volume[t] / vmed[t]))
    f = pd.DataFrame(out, columns=["i", "locked_all_day", "open_at_ceiling", "liq", "ret5", "ret20", "vol_ratio"]).set_index("i")
    e = e.join(f)
    e["mkt_day"] = e.date.map(ret)
    e["floor_share"] = e.date.map(breadth.fl)
    e["ceil_share"] = e.date.map(breadth.ce)
    e["below200"] = e.date.map(below).astype(bool)
    e["weekday"] = pd.to_datetime(e.date).dt.day_name()
    return e


def q1_q2(e: pd.DataFrame, stocks: dict) -> None:
    m = e[(e.status == "ok") & (e.exit >= "2023-09-11")]
    recs, missing = [], 0
    for i, r in m.iterrows():
        f = bt.SNAP / "minute" / f"{r.sym}_{r.exit}.csv.gz"
        x = pd.read_csv(f) if f.exists() else pd.DataFrame()
        x = x[x.date == r.exit] if len(x) else x
        if not len(x) or x.v.sum() <= 0:
            missing += 1
            continue
        x = x[x.v > 0].sort_values("time")
        d = stocks[r.sym]
        day = d[d.date == r.exit].iloc[0]
        factor = x.c.iloc[-1] / day.close          # back-adjustment of the minute file
        has_open = x.time.iloc[0] == "09:15"
        first = x.iloc[0]

        def vwap(a: str, b: str) -> float:
            w = x[(x.time >= a) & (x.time <= b)]
            if not len(w):
                w = x[x.time >= a].head(1)
            if not len(w):
                w = x.tail(1)
            return (w.c * w.v).sum() / w.v.sum() / first.o

        recs.append((i, bool(has_open), abs(first.o / factor / day.open - 1) <= 0.002, first.v if has_open else 0.0,
                     first.v * day.open if has_open else 0.0, vwap("09:15", "09:19"), vwap("09:15", "09:29"),
                     vwap("09:16", "09:20")))
    k = pd.DataFrame(recs, columns=["i", "has_open", "match", "v1", "value1", "r5", "r15", "r1620"]).set_index("i")
    k = e.loc[k.index].join(k)

    q1 = {"events": len(m), "with_minute_data": len(k), "missing": missing, "share_with_0915_bar": k.has_open.mean(),
          "share_open_matches_within_0.2pct": k.match.mean(), "median_0915_value_bn_vnd": k.value1.median() / 1e9,
          "p10_0915_value_bn_vnd": k.value1.quantile(0.1) / 1e9, "median_0915_shares": k.v1.median()}
    for size in (0.1, 0.5, 1.0, 5.0):
        share = np.where(k.value1 > 0, size * 1e9 / k.value1.replace(0, np.nan), np.inf)
        share = np.nan_to_num(share, nan=np.inf)
        q1[f"order_{size}bn_le_10pct"] = (share <= 0.10).mean()
        q1[f"order_{size}bn_median_participation"] = np.median(share)
    pd.Series(q1).to_csv(bt.OUT / "validation_q1.csv", header=False, float_format="%.4f")
    print(pd.Series(q1).to_string())

    add("Q2", "open print (same events)", bt.excess(k), k.date)
    for col, name in (("r5", "VWAP 09:15-09:19"), ("r15", "VWAP 09:15-09:29"), ("r1620", "VWAP 09:16-09:20")):
        x = (1 - bt.FEE) * ((1 + k.H) * k[col] - 1) - k.m
        add("Q2", name, x, k.date, share_of_open=x.mean() / bt.excess(k).mean())


def cafef_events(mkt: pd.Series, vni: pd.DataFrame, cal: dict) -> pd.DataFrame:
    cancel = {}
    for c in json.loads((bt.SNAP / "hose_delisted.json").read_text()):
        if c.get("code") and c.get("cancelDate"):
            d = dt.datetime.fromtimestamp(c["cancelDate"] + 7 * 3600, dt.timezone.utc).date().isoformat()
            cancel[c["code"]] = max(cancel.get(c["code"], ""), d)
    out, covered = [], []
    for f in sorted((bt.SNAP / "cafef").glob("*.csv.gz")):
        sym = f.name.split(".")[0]
        d = pd.read_csv(f)
        d = d[d.date <= bt.DATA_CAP].reset_index(drop=True)
        if not len(d):
            continue
        covered.append(sym)
        d["ceiling"], d["floor"] = bt.limits(d.ref.to_numpy(float), d.date.to_numpy(str))
        d["hose"] = (d.ref > 0) & (d.close <= d.ceiling + 0.5) & (d.close >= d.floor - 0.5)
        d["traded"] = (d.volume > 0) & (d.open > 0) & (d.ref > 0) & (d.close > 0)
        d["liq"] = d.value.fillna(0).rolling(20, min_periods=20).median().shift(1)
        a = {c: d[c].to_numpy() for c in d.columns}
        sel = d.hose & (d.volume > 0) & (abs(d.close - d.ceiling) < 0.5) & (d.liq >= bt.LIQ) & (d.date >= bt.START) \
            & (d.date < min(cancel.get(sym, bt.DATA_CAP), bt.DATA_CAP))
        for t in np.flatnonzero(sel.to_numpy()):
            if a["date"][t] not in cal:
                continue
            status, H, m, _, s, _ = bt.exit_trade(a, t, cal, vni, mkt, "open")
            if status != "censored":
                out.append((sym, a["date"][t], status, H, m))
    print("CafeF: codes with rows", len(covered), "of 24")
    return pd.DataFrame(out, columns=["sym", "date", "status", "H", "m"])


def main() -> None:
    stocks, vni, cal = bt.load()
    e = pd.read_csv(bt.SNAP / "events.csv")
    e = features(e, stocks, vni)
    head = add("headline", "all events", e.x, e.date)

    q1_q2(e, stocks)

    for name, mask in {
        "2018": e.date.str[:4] == "2018", "2022": e.date.str[:4] == "2022", "2024-2026": e.date >= "2024-01-01",
        "exit before KRX (2025-05-05)": e.exit < "2025-05-05", "exit since KRX": e.exit >= "2025-05-05",
        "VNINDEX below 200-day average": e.below200, "VNINDEX at/above 200-day average": ~e.below200,
    }.items():
        add("Q3", name, e.x[mask], e.date[mask])

    top1 = e.x <= e.x.quantile(0.99)
    top_syms = e.groupby("sym").x.sum().nlargest(10).index
    top_days = e.groupby("date").x.sum().nlargest(10).index
    for name, mask in {
        "drop top 1% of events": top1, "drop top 10 stocks": ~e.sym.isin(top_syms),
        "drop top 10 dates": ~e.date.isin(top_days), "median value >= 10bn": e.liq >= 1e10,
        "median value >= 50bn": e.liq >= 5e10,
    }.items():
        add("Q4", name, e.x[mask], e.date[mask], share_of_headline=e.x[mask].mean() * 1e4 / head["mean_bp"])

    worst = e.x <= e.x.quantile(0.05)

    def terc(col):
        return pd.qcut(e[col].rank(method="first"), 3, labels=["low", "mid", "high"]).astype(str).where(e[col].notna(), "n/a")

    groups = {"repeat": e.repeat, "locked_all_day": e.locked_all_day, "open_at_ceiling": e.open_at_ceiling,
              "liquidity": terc("liq"), "mcap": terc("mcap"), "prior_5d_return": terc("ret5"),
              "prior_20d_return": terc("ret20"), "volume_ratio": terc("vol_ratio"), "vnindex_day": terc("mkt_day"),
              "floor_share": terc("floor_share"), "ceiling_share": terc("ceil_share"), "weekday": e.weekday,
              "below_200dma": e.below200, "year": e.date.str[:4]}
    for name, g in groups.items():
        for level in sorted(g.unique(), key=str):
            mask = g == level
            add("Q5", f"{name}={level}", e.x[mask], e.date[mask], share_of_worst5=worst[mask].mean())
    print("worst 5%: cut-off bp", e.x.quantile(0.05) * 1e4, "mean bp", e.x[worst].mean() * 1e4)

    zero = bt.excess(e.assign(m=e.m.where(e.status != "lost", 0.0)))
    add("Q6", "market move = 0 on the -100% events (rebuild's choice)", zero, e.date)

    mkt = bt.basket(stocks)
    c = cafef_events(mkt, vni, cal)
    if len(c):
        c["x"] = bt.excess(c)
        c = c[c.x.notna()]
        add("Q7", "CafeF events alone", c.x, c.date, lost=int((c.status == "lost").sum()), codes=c.sym.nunique())
        add("Q7", "pooled with main", pd.concat([e.x, c.x], ignore_index=True),
            pd.concat([e.date, c.date], ignore_index=True))

    res = pd.DataFrame(rows)
    res.to_csv(bt.OUT / "validation_cuts.csv", index=False, float_format="%.3f")
    with pd.option_context("display.width", 250):
        print(res.drop(columns=["lo_bp", "hi_bp"]).to_string(index=False, float_format="%.2f", na_rep=""))


if __name__ == "__main__":
    main()
