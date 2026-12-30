"""Portfolio backtest of the limit-up exit framework. Rules and pass marks: limitup/framework/RULES.md
(committed before any framework result).

Usage: python3 src/limitup_framework.py   (needs the price snapshot and minute files)
Writes aggregates and charts to limitup/framework/. Position-level detail stays in the gitignored snapshot.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).parent))
import limitup_backtest as bt  # noqa: E402
import limitup_minute as mn  # noqa: E402

OUT = bt.OUT / "framework"
BUY_FEE, SELL_FEE = 0.0015, 0.0025
MINUTE_FROM = "2023-09-11"
KRX = "2025-05-05"
LIQ10 = 1e10
N_PORT, SEED, NAMES = 1000, 20261229, 5
ARMS = "ABC"


def sessions_months(vni: pd.DataFrame):
    days = vni.date[(vni.date >= bt.START) & (vni.date <= bt.DATA_CAP)].tolist()
    firsts = pd.Series(days).groupby(pd.Series(days).str[:7]).first()
    return days, firsts          # month -> first session


def minute_bars(sym: str, date: str, session) -> pd.DataFrame | None:
    f = bt.SNAP / "minute" / f"{sym}_{date}.csv.gz"
    if not f.exists():
        mn.pull(sym, date, session)
    if not f.exists():
        return None
    x = pd.read_csv(f)
    x = x[(x.date == date) & (x.v > 0)].sort_values("time")
    return x if len(x) else None


def paced_ratio(x: pd.DataFrame, shares: int, col: str, auction: float):
    """Average price of rule 3-4 relative to the 09:15 bar open, and whether the ATO alone completed."""
    base, left, paid, first = x.o.iloc[0], shares, 0.0, 0
    for i, bar in enumerate(x[x.time <= "09:29"].itertuples()):
        share = auction if (i == 0 and bar.time == "09:15") else 1.0
        take = min(left, int(0.10 * share * bar.v // 100) * 100)
        paid += take * (bar.o if i == 0 else getattr(bar, col))
        if i == 0:
            first = take
        left -= take
        if not left:
            break
    if left:
        late = x[x.time > "09:29"]
        paid += left * (late.c.iloc[0] if len(late) else x.c.iloc[-1])
    return paid / shares / base, first == shares


def positions(stocks, firsts, slot: float, session, col="c", auction=1.0) -> pd.DataFrame:
    """One row per eligible stock-month: what a `slot` VND position earns under each arm."""
    months = [m for m in firsts.index if m <= "2026-10"]
    nxt = dict(zip(firsts.index[:-1], firsts.values[1:]))
    rows, paths = [], []
    for sym, d in stocks.items():
        a = {c: d[c].to_numpy() for c in ("date", "open", "high", "low", "close", "volume", "ref", "ceiling", "floor",
                                          "hose", "traded", "liq")}
        date, n = a["date"], len(a["date"])
        for month in months:
            start, end = firsts[month], nxt[month]
            b = int(np.searchsorted(date, start))
            if b == 0 or b >= n or date[b] != start:
                continue
            # eligibility uses the previous row only (liq[b] is the median of rows before b)
            if not (a["hose"][b - 1] and a["liq"][b] >= LIQ10 and a["traded"][b]):
                continue
            price = a["open"][b]
            lots = int(slot // (price * 100))
            base = {"sym": sym, "month": month, "start": start}
            if lots == 0 or a["open"][b] >= a["ceiling"][b] - 0.5:       # not bought: cash all month
                rows.append({**base, "bought": False, "cost": 0.0, "A": 0.0, "B": 0.0, "C": 0.0, "trig": "",
                             "exitB": "", "cap_ok": None, "no_minute": False, "mkt_t": "", "one": None})
                continue
            shares, cost = lots * 100, lots * 100 * price
            # growth[i] = value of the holding at the close of row i, per VND paid at the open of row b
            growth = np.ones(n)
            g = a["close"][b] / price
            growth[b] = g
            for u in range(b + 1, n):
                if a["volume"][u] > 0 and a["ref"][u] > 0:
                    g *= a["close"][u] / a["ref"][u]
                growth[u] = g

            def sell_open(first_row: int, minute: bool):
                """(row, gross value per VND paid, ATO completed, minute file missing) from first_row on."""
                for s in range(first_row, n):
                    if not a["traded"][s] or a["high"][s] <= a["floor"][s] + 0.5:
                        continue
                    v = growth[s - 1] * a["open"][s] / a["ref"][s]
                    done, missing = None, False
                    if minute and date[s] >= MINUTE_FROM:
                        x = minute_bars(sym, date[s], session)
                        if x is None:
                            missing = True
                        else:
                            ratio, done = paced_ratio(x, int(round(shares * growth[s - 1] * price / a["ref"][s] / 100)) * 100
                                                      or shares, col, auction)
                            v *= ratio
                    return s, v, done, missing
                if date[-1] < bt.CENSOR_FROM:
                    return n - 1, 0.0, None, False
                return n - 1, growth[n - 1], None, False       # still listed, no sale by the data cap: mark at last close

            r = int(np.searchsorted(date, end))
            trig = next((t for t in range(b + 2, min(r, n)) if a["hose"][t] and a["volume"][t] > 0
                         and abs(a["close"][t] - a["ceiling"][t]) < 0.5), None)
            net = lambda gross: cost * (gross * (1 - SELL_FEE) - (1 + BUY_FEE))
            # rebalance sale uses the plain open in every arm
            sc, vc, _, _ = sell_open(r, minute=False) if r < n else (n - 1, 0.0 if date[-1] < bt.CENSOR_FROM else growth[-1],
                                                                       None, False)
            row = {**base, "bought": True, "cost": cost, "C": net(vc), "trig": "", "exitB": "", "cap_ok": None,
                   "no_minute": False, "mkt_t": "", "one": None}
            ends = {"C": (sc, net(vc))}
            if trig is None:
                row.update(A=row["C"], B=row["C"])
                ends.update(A=ends["C"], B=ends["C"])
            else:
                s, vb, done, missing = sell_open(trig + 1, minute=True)
                row.update(A=net(growth[trig]), B=net(vb), trig=date[trig], exitB=date[s], cap_ok=done,
                           no_minute=missing)
                ends.update(A=(trig, row["A"]), B=(s, row["B"]))
            rows.append(row)
            paths.append((len(rows) - 1, a["date"], b, growth, cost, ends))
    return pd.DataFrame(rows), paths


def daily_pnl(paths, rows, days) -> dict:
    """Per position and arm, VND P&L marked daily over the sessions from its start (held until sold)."""
    pos = {d: i for i, d in enumerate(days)}
    out = {arm: {} for arm in ARMS}
    for idx, date, b, growth, cost, ends in paths:
        i0 = pos[date[b]]
        for arm in ARMS:
            s, final = ends[arm]
            i1 = pos.get(date[s], len(days) - 1)
            series = np.zeros(i1 - i0 + 1)
            j = b
            for k in range(i0, i1):
                while j + 1 < len(date) and date[j + 1] <= days[k]:
                    j += 1
                series[k - i0] = cost * (growth[j] - 1 - BUY_FEE)
            series[-1] = final
            out[arm][idx] = (i0, series)
    return out


def draws(rows: pd.DataFrame, rng) -> list:
    by_month = [g.index.to_numpy() for _, g in rows.groupby("month")]
    return [np.concatenate([rng.choice(ix, size=min(NAMES, len(ix)), replace=False) for ix in by_month])
            for _ in range(N_PORT)]


def cluster(x: pd.Series, month: pd.Series) -> dict:
    s = bt.stat(x, month)
    return {"n": s["n"], "months": s["dates"], "mean_bp": s["mean_bp"], "t": s["t"], "lo_bp": s["lo_bp"], "hi_bp": s["hi_bp"]}


def events(rows: pd.DataFrame, vni: pd.DataFrame) -> pd.DataFrame:
    e = rows[rows.trig != ""].copy()
    ix = vni.set_index("date").close
    e["BA"] = (e.B - e.A) / e.cost
    e["BC"] = (e.B - e.C) / e.cost
    nxt_first = vni.date.groupby(vni.date.str[:7]).first()
    after = dict(zip(nxt_first.index[:-1], nxt_first.values[1:]))
    e["mkt"] = ix.reindex(e.month.map(after)).to_numpy() / ix.reindex(e.exitB).to_numpy() - 1
    e["BCm"] = e.BC + e.mkt.clip(-1, 1).fillna(0)          # C keeps market exposure that B gives up
    e["period"] = np.where(e.exitB >= MINUTE_FROM, "minute", "daily")
    return e


def evaluate(e: pd.DataFrame, label: str) -> list:
    out = []
    cuts = {"all": e.index == e.index, "daily": e.period == "daily", "minute": e.period == "minute",
            "before KRX": e.trig < KRX, "from KRX": e.trig >= KRX}
    cuts.update({y: e.trig.str[:4] == y for y in sorted(e.trig.str[:4].unique())})
    for cut, mask in cuts.items():
        f = e[mask]
        for name, col, extra in (("B-A", "BA", 0.0), ("B-A, extra 10bp", "BA", 0.001), ("B-C", "BC", 0.0),
                                 ("B-C net of market", "BCm", 0.0)):
            out.append({"variant": label, "cut": cut, "diff": name, **cluster(f[col] - extra, f.month)})
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    stocks, vni, cal = bt.load()
    days, firsts = sessions_months(vni)
    session = requests.Session()
    variants = {"base 50m": dict(slot=10e6), "40m": dict(slot=8e6), "50m in one name": dict(slot=50e6),
                "later pieces at minute low": dict(slot=10e6, col="l"), "auction 70% of 09:15 bar": dict(slot=10e6, auction=0.7)}
    stats, ev_rows = [], {}
    for label, kw in variants.items():
        rows, paths = positions(stocks, firsts, kw["slot"], session, kw.get("col", "c"), kw.get("auction", 1.0))
        e = events(rows, vni)
        stats += evaluate(e, label)
        ev_rows[label] = (rows, paths, e)
        print(label, "positions", len(rows), "triggers", len(e), flush=True)
    pd.DataFrame(stats).to_csv(OUT / "events_stats.csv", index=False, float_format="%.3f")
    pd.DataFrame([{"variant": v, "triggers": len(x), "minute_triggers": int((x.period == "minute").sum()),
                   "ATO_alone_completed": x.cap_ok.dropna().astype(float).mean()}
                  for v, (_, _, x) in ev_rows.items()]).to_csv(OUT / "variants.csv", index=False, float_format="%.4f")

    rows, paths, e = ev_rows["base 50m"]
    e.to_csv(bt.SNAP / "framework_events.csv", index=False)
    rng = np.random.default_rng(SEED)
    picks = draws(rows, rng)
    pnl = daily_pnl(paths, rows, days)
    years = sorted({m[:4] for m in rows.month})
    n_years = rows.month.nunique() / 12
    year_of = rows.month.str[:4].to_numpy()
    vals = {arm: rows[arm].to_numpy() for arm in ARMS}
    trig = (rows.trig != "").to_numpy()
    port, byyear = [], {arm: {y: [] for y in years} for arm in ARMS}
    curves = {arm: np.zeros(len(days)) for arm in ARMS}
    for p in picks:
        rec = {"triggers_per_year": trig[p].sum() / n_years}
        for arm in ARMS:
            eq = np.zeros(len(days))
            for idx in p:
                if idx in pnl[arm]:
                    i0, s = pnl[arm][idx]
                    eq[i0:i0 + len(s)] += s
                    eq[i0 + len(s):] += s[-1]
            curves[arm] += eq / len(picks)
            v = vals[arm][p]
            slot_capital = 10e6 * NAMES
            rec[f"{arm}_total_vnd"] = v.sum()
            rec[f"{arm}_year_vnd"] = v.sum() / n_years
            rec[f"{arm}_year_pct"] = v.sum() / n_years / slot_capital * 100
            total = slot_capital + eq
            peak = np.maximum.accumulate(np.maximum(total, slot_capital))
            rec[f"{arm}_maxdd_vnd"] = (peak - total).max()
            rec[f"{arm}_maxdd_pct_capital"] = rec[f"{arm}_maxdd_vnd"] / slot_capital * 100
            ys = pd.Series(v).groupby(year_of[p]).sum()
            for y in years:
                byyear[arm][y].append(ys.get(y, 0.0))
        port.append(rec)
    port = pd.DataFrame(port)
    # added after review, no pass mark: reinvest monthly instead of topping up to the full amount
    month_of = rows.month.to_numpy()
    comp = []
    for arm in ARMS:
        ret = np.array([pd.Series(vals[arm][p]).groupby(month_of[p]).sum().to_numpy() for p in picks]) / (10e6 * NAMES)
        wealth = np.cumprod(1 + ret, axis=1)
        peak = np.maximum.accumulate(np.maximum(wealth, 1), axis=1)
        comp.append({"arm": arm, "median_compound_pct_per_year": (np.median(wealth[:, -1]) ** (1 / n_years) - 1) * 100,
                     "median_max_drawdown_pct": np.median((1 - wealth / peak).max(axis=1)) * 100,
                     "share_of_portfolios_losing_over_all_capital_if_topped_up":
                         np.mean(np.cumsum(ret, axis=1).min(axis=1) < -1)})
    pd.DataFrame(comp).to_csv(OUT / "compounded.csv", index=False, float_format="%.4f")
    print(pd.DataFrame(comp).to_string(index=False))

    rows40 = ev_rows["40m"][0]                      # capital check promised in RULES.md
    picks40 = draws(rows40, np.random.default_rng(SEED))
    small = []
    for arm in ARMS:
        v = rows40[arm].to_numpy()
        yearly_vnd = np.array([v[p].sum() for p in picks40]) / n_years
        small.append({"arm": arm, "mean_year_vnd": yearly_vnd.mean(), "mean_year_pct": yearly_vnd.mean() / 40e6 * 100})
    pd.DataFrame(small).to_csv(OUT / "capital_40m.csv", index=False, float_format="%.2f")

    summary = []
    for col in port.columns:
        q = port[col].quantile([0.05, 0.5, 0.95])
        summary.append({"metric": col, "mean": port[col].mean(), "p05": q[0.05], "p50": q[0.5], "p95": q[0.95]})
    for a, b in (("B", "A"), ("B", "C"), ("A", "C")):
        diff = port[f"{a}_year_vnd"] - port[f"{b}_year_vnd"]
        q = diff.quantile([0.05, 0.5, 0.95])
        summary.append({"metric": f"{a}-{b}_year_vnd", "mean": diff.mean(), "p05": q[0.05], "p50": q[0.5], "p95": q[0.95]})
        summary.append({"metric": f"share_{a}_ahead_of_{b}", "mean": (diff > 0).mean()})
    summary += [{"metric": "positions", "mean": len(rows)}, {"metric": "positions_not_bought", "mean": int((~rows.bought).sum())},
                {"metric": "triggers", "mean": len(e)},
                {"metric": "minute_period_triggers", "mean": int((e.period == "minute").sum())},
                {"metric": "minute_sales_ATO_completed_share", "mean": e.cap_ok.dropna().astype(float).mean()},
                {"metric": "minute_file_missing", "mean": int(e.no_minute.sum())},
                {"metric": "eligible_names_per_month_median", "mean": rows.groupby("month").size().median()},
                {"metric": "eligible_names_per_month_min", "mean": rows.groupby("month").size().min()}]
    summary = pd.DataFrame(summary)
    summary.to_csv(OUT / "portfolio_summary.csv", index=False, float_format="%.4f")
    yearly = pd.DataFrame([{"year": y, **{f"{arm}_mean_vnd": np.mean(byyear[arm][y]) for arm in ARMS}} for y in years])
    yearly.to_csv(OUT / "portfolio_by_year.csv", index=False, float_format="%.0f")

    st = pd.DataFrame(stats)
    base = st[st.variant == "base 50m"].set_index(["cut", "diff"])
    ahead = summary.set_index("metric")["mean"]
    m1 = {"mean B-A>0, t>=2": base.loc[("all", "B-A")].mean_bp > 0 and base.loc[("all", "B-A")].t >= 2,
          "daily and minute >0": base.loc[("daily", "B-A")].mean_bp > 0 and base.loc[("minute", "B-A")].mean_bp > 0,
          "extra 10bp >0": base.loc[("all", "B-A, extra 10bp")].mean_bp > 0,
          "B ahead of A in >=95% portfolios": ahead["share_B_ahead_of_A"] >= 0.95}
    bc = base.loc[("all", "B-C")]
    if (bc.mean_bp > 0 and bc.t >= 2 and base.loc[("daily", "B-C")].mean_bp > 0 and base.loc[("minute", "B-C")].mean_bp > 0
            and ahead["share_B_ahead_of_C"] >= 0.95):
        m2 = "YES"
    elif bc.mean_bp < 0 and bc.t <= -2:
        m2 = "HARMFUL"
    else:
        m2 = "NO EVIDENCE"
    verdict = "PASS" if all(m1.values()) else "KILL"
    pd.Series({**{f"M1: {k}": v for k, v in m1.items()}, "M1 verdict": verdict, "M2": m2}).to_csv(OUT / "verdict.csv", header=False)
    charts(st, curves, yearly, days)
    print(st[(st.variant == "base 50m")].to_string(index=False, float_format="%.2f"))
    print(st[st.cut == "all"].to_string(index=False, float_format="%.2f"))
    print(summary.to_string(index=False, float_format="%.2f"))
    print(yearly.to_string(index=False, float_format="%.0f"))
    print(m1, verdict, "M2:", m2)


def charts(st, curves, yearly, days) -> None:
    text, sec, grid = "#191919", "#666666", "#e6e6e6"
    col = {"A": "#9c9c9c", "B": "#257de0", "C": "#f47230"}
    lab = {"A": "A: sell at the ceiling close", "B": "B: sell next morning", "C": "C: ignore the ceiling"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": text, "xtick.color": sec,
                         "ytick.color": sec, "axes.edgecolor": grid, "axes.spines.top": False, "axes.spines.right": False})

    fig, ax = plt.subplots(figsize=(8, 4.8))
    x = pd.to_datetime(days)
    for arm in "ABC":
        ax.plot(x, curves[arm] / 1e6, color=col[arm], lw=1.8, label=lab[arm])
    ax.grid(axis="y", color=grid)
    ax.axhline(0, color=sec, lw=0.8)
    ax.set_ylabel("cumulative gain, VND million (not reinvested)")
    ax.set_title("Average of 1,000 random VND 50m portfolios", loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "chart_equity.png", dpi=150)

    fig, ax = plt.subplots(figsize=(8, 4.4))
    ix = np.arange(len(yearly))
    ax.bar(ix - 0.2, (yearly.B_mean_vnd - yearly.A_mean_vnd) / 1e6, 0.4, color=col["B"], label="next morning minus ceiling close (B-A)")
    ax.bar(ix + 0.2, (yearly.B_mean_vnd - yearly.C_mean_vnd) / 1e6, 0.4, color=col["C"], label="next morning minus keep holding (B-C)")
    ax.set_xticks(ix, ["'" + y[2:] for y in yearly.year])
    ax.axhline(0, color=sec, lw=0.8)
    ax.grid(axis="y", color=grid)
    ax.set_ylabel("VND million per year on 50m")
    ax.set_title("What the rule added each year", loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "chart_by_year.png", dpi=150)


if __name__ == "__main__":
    main()
