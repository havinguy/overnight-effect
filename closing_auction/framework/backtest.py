"""Backtest of framework/RULES.md. Upper limit only: uses the final auction price.
python3 closing_auction/framework/backtest.py -> framework/results/*.csv, summary.json, *.png"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import analyze as A

OUT = HERE / "results"
FEE, TAX, KRX = 0.0015, 0.001, pd.Timestamp("2025-05-05")
N_PORT, NAMES, MARK = 1000, 5, 250_000


def panel():
    P, cal = A.load_panel()
    X, _ = A.build(P, cal, A.universe(P, cal))       # already drops ex-date nights and missing prices
    w = lambda c: P.pivot(index="date", columns="sym", values=c).reindex(cal)
    idx = pd.MultiIndex.from_arrays([X.date, X.sym])
    prev = w("last").shift(1).stack().reindex(idx).values
    nxt = {d: e for d, e in zip(cal[:-1], cal[1:])}
    nidx = pd.MultiIndex.from_arrays([X.date.map(nxt), X.sym])
    for c in ("hi", "lo", "last"):
        X[c + "_next"] = w(c).stack().reindex(nidx).values
    move = np.log(X.C / prev)
    X["buy_locked"] = (move >= 0.065) & (X.C >= X.hi)                    # close locked at ceiling
    nmove = np.log(X.O_next / X["last"])
    X["sell_locked_next"] = (nmove <= -0.065) & (X.O_next <= X.lo_next)  # next open locked at floor
    X["m"] = X.groupby("date").on.transform("mean")
    X["x"] = X.a - X.groupby("date").a.transform("mean")
    return P, X, cal


def triggers(X, x):
    """Lowest tenth of the day's signal, and negative."""
    s = pd.Series(np.asarray(x), index=X.index)
    k = X.groupby("date").sym.transform("size").mul(0.1).round()
    return (s.groupby(X.date).rank(method="first") <= k) & (s < 0)


def simulate(X, cal, price, capital, seed=1):
    """Random portfolios. Returns one row per trade: portfolio, date, side, value, on, m, trig, locks."""
    rng = np.random.default_rng(seed)
    per_name = capital / NAMES
    firsts = [d for _, d in pd.Series(cal, index=cal).groupby(cal.to_period("M")).first().items()]
    days = set(X.date)
    firsts = [d for d in firsts if d in days]
    by_day = {d: z.set_index("sym") for d, z in X[X.date.isin(firsts)].groupby("date")}
    trades = []
    for p in range(N_PORT):
        hold = {}                                    # sym -> (value paid, entry close)
        for d in firsts:
            z = by_day[d]
            lot = z.rawpx * 100
            pool = z.index[lot <= per_name].to_numpy()
            pick = list(rng.choice(pool, NAMES, replace=False))
            for s in [s for s in hold if s not in pick]:
                # every unpicked name is sold, eligible or not; without eligibility the rule gives no advice
                v, c0 = hold.pop(s)
                c1 = price.at[d, s] if np.isfinite(price.at[d, s]) else c0
                trades.append((p, d, s, "sell", v * c1 / c0))
            for s in pick:
                if s in hold:
                    continue
                shares = int(per_name // (z.rawpx[s] * 100)) * 100
                v = shares * z.rawpx[s]
                hold[s] = (v, z.C[s])
                trades.append((p, d, s, "buy", v))
    T = pd.DataFrame(trades, columns=["p", "date", "sym", "side", "value"])
    cols = ["date", "sym", "on", "m", "buy_locked", "sell_locked_next", "auction_vnd"]
    return T.merge(X[cols], on=["date", "sym"], how="left")


def money(T, trig_col, capital, years):
    """Yearly VND per portfolio: own gain, and raw gain of each policy against its default."""
    for c in (trig_col, "buy_locked", "sell_locked_next"):          # NaN = stock not eligible that day: no advice
        T[c] = T[c].fillna(False).astype(bool)
    t = T[trig_col].to_numpy()
    sell = (T.side == "sell").to_numpy()
    buy = ~sell
    fill_buy = buy & t & ~T.buy_locked.to_numpy()
    fill_sell = sell & t & ~T.sell_locked_next.to_numpy()     # a floor-locked open is treated as not filled (no gain)
    v = T.value.to_numpy()
    T = T.assign(own=v * (T.on - T.m) * (fill_buy | fill_sell),
                 rule_vs_auction=v * T.on * fill_sell,        # otherwise-auction rule differs only on sales
                 rule_vs_open=v * T.on * fill_buy,            # otherwise-open rule differs only on buys
                 auction_vs_open=v * T.on * np.where(buy, 1, -1),
                 changed_a=fill_sell, changed_o=fill_buy, fired=t)
    return T


def main():
    OUT.mkdir(exist_ok=True)
    P, X, cal = panel()
    price = P.pivot(index="date", columns="sym", values="C").reindex(cal).ffill()
    # auction value per stock-day, for order size
    vals = []
    for s in X.sym.unique():
        m = pd.read_csv(A.DATA / "minute" / f"{s}.csv.gz", parse_dates=["time"])
        m = m[m.time < pd.Timestamp(A.DATA_CAP) + pd.Timedelta(days=1)]
        m["date"] = m.time.dt.normalize()
        tm = m.time.dt.hour * 60 + m.time.dt.minute
        au = (m.groupby("date").accval.last() - m[tm < 885].groupby("date").accval.last()) * 1e6
        vals.append(au.rename("auction_vnd").reset_index().assign(sym=s))
    X = X.merge(pd.concat(vals), on=["date", "sym"], how="left")
    X["trig"] = triggers(X, X.x)
    years = (X.date.max() - X.date.min()).days / 365.25
    cells = {}
    for name, sgn in (("down side (kept)", 1), ("up side (dropped)", -1)):
        k = triggers(X, sgn * X.x)
        d = X[k].groupby("date")
        raw, adj = d.apply(lambda z: sgn * z.on.mean(), include_groups=False), d.apply(lambda z: sgn * (z.on - z.m).mean(), include_groups=False)
        cells[name] = {"raw_bp": raw.mean() * 1e4, "raw_ci": list(A.block_ci(raw) * 1e4),
                       "adj_bp": adj.mean() * 1e4, "adj_ci": list(A.block_ci(adj) * 1e4)}

    summary = {"years": years, "cells": cells, "capital": {}}
    for capital in (50e6, 40e6):
        T = simulate(X, cal, price, capital)
        T = T.merge(X[["date", "sym", "trig"]], on=["date", "sym"], how="left")
        T = money(T, "trig", capital, years)
        cols = ["own", "rule_vs_auction", "rule_vs_open", "auction_vs_open"]
        port = T.groupby("p")[cols].sum() / years
        yr = T.groupby([T.date.dt.year, "p"]).own.sum().groupby(level=0).mean()
        yr_len = {y: ((min(pd.Timestamp(f"{y}-12-31"), X.date.max()) - max(pd.Timestamp(f"{y}-01-01"), X.date.min())).days + 1) / 365.25 for y in yr.index}
        yr = {int(y): float(v / yr_len[y]) for y, v in yr.items()}
        k0 = X.date.min()
        krx = {"before": float(T[T.date < KRX].groupby("p").own.sum().mean() / ((KRX - k0).days / 365.25)),
               "after": float(T[T.date >= KRX].groupby("p").own.sum().mean() / ((X.date.max() - KRX).days / 365.25))}
        share = T.value / T.auction_vnd.where(T.auction_vnd > 0)
        n_tr = T.groupby("p").size()
        fees = (T.value * np.where(T.side == "sell", FEE + TAX, FEE)).groupby(T.p).sum() / years
        summary["capital"][f"{int(capital / 1e6)}m"] = {
            "trades_per_year": n_tr.mean() / years,
            "rule_fires_per_year": T.groupby("p").fired.sum().mean() / years,
            "changed_vs_auction_default_per_year": T.groupby("p").changed_a.sum().mean() / years,
            "changed_vs_open_default_per_year": T.groupby("p").changed_o.sum().mean() / years,
            "vnd_per_year": {c: {"mean": port[c].mean(), "p10": port[c].quantile(.1), "p90": port[c].quantile(.9)} for c in cols},
            "own_pct_of_capital_per_year": port.own.mean() / capital * 100,
            "share_portfolios_own_positive": (port.own > 0).mean(),
            "own_by_year": yr, "own_by_krx": krx,
            "fees_and_tax_vnd_per_year": fees.mean(),
            "order_share_of_auction": {"median": share.median(), "p99": share.quantile(.99), "frac_over_1pct": (share > .01).mean()},
            "locked_trades_share": float((((T.side == "buy") & T.buy_locked) | ((T.side == "sell") & T.sell_locked_next)).mean()),
        }
        side = T.groupby(["p", "side"]).own.sum().unstack().mean() / years
        summary["capital"][f"{int(capital / 1e6)}m"]["own_vnd_per_year_by_side"] = side.to_dict()
        if capital == 50e6:
            port.round(0).to_csv(OUT / "portfolios_50m.csv")
    c = summary["capital"]["50m"]
    marks = {"1_own_at_least_250k": c["vnd_per_year"]["own"]["mean"] >= MARK,
             "2_80pct_portfolios_positive": c["share_portfolios_own_positive"] >= 0.8,
             "3_positive_every_year_and_krx": all(v > 0 for v in [*c["own_by_year"].values(), *c["own_by_krx"].values()])}
    summary["marks"] = {k: bool(v) for k, v in marks.items()}
    summary["verdict"] = "PAPER ONLY" if all(marks.values()) else "FAIL"

    # noise simulation: all stock-days, then scaled to money with the 50m trade count and value
    T = simulate(X, cal, price, 50e6)
    rng = np.random.default_rng(2)
    rows = []
    base = X.trig
    for sd in (0, 10, 20, 30, 50, 75, 100, 150, 300):
        reps = []
        for _ in range(20 if sd else 1):
            sig = X.x + rng.normal(0, sd / 1e4, len(X))
            sig = sig - sig.groupby(X.date).transform("mean")
            k = triggers(X, sig)
            g = (X.on - X.m)[k].groupby(X.date[k]).mean()
            Tn = T.merge(X[["date", "sym"]].assign(k=k.values), on=["date", "sym"], how="left")
            own = money(Tn, "k", 50e6, years).groupby("p").own.sum().mean() / years
            reps.append((g.mean() * 1e4, own, (k & base).sum() / base.sum()))
        r = np.mean(reps, axis=0)
        rows.append({"noise_sd_bp": sd, "own_bp_per_trigger": r[0], "own_vnd_per_year_50m": r[1], "overlap_with_true_list": r[2]})
    N = pd.DataFrame(rows)
    N.round(3).to_csv(OUT / "noise.csv", index=False)
    av = X.auction_vnd[base & (X.auction_vnd > 0)]      # fill check on triggered stock-days
    summary["one_order_share_of_auction"] = {f"{v}m": {"median": float((v * 1e6 / av).median()),
        "frac_days_over_5pct": float((v * 1e6 / av > 0.05).mean())} for v in (5, 10, 40, 50)}
    summary["typical_signal_cutoff_bp"] = float(X[base].groupby("date").x.max().median() * 1e4)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
    charts(summary, N, pd.read_csv(OUT / "portfolios_50m.csv"))
    print(json.dumps(summary, indent=1, default=float)); print(N.round(1).to_string(index=False))


def charts(S, N, port):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=160)
    ax.hist(port.own / 1000, bins=40, color="#257de0")
    ax.axvline(0, color="#191919", lw=1); ax.axvline(250, color="#f47230", ls="--")
    ax.set_xlabel("rule's own gain, thousand VND a year on 50 million (dashed: pass mark)"); ax.set_ylabel("portfolios")
    ax.set_title("Upper limit: below the mark even with the final price")
    fig.tight_layout(); fig.savefig(OUT / "portfolios.png"); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=160)
    ax.plot(N.noise_sd_bp, N.own_vnd_per_year_50m / 1000, "o-", color="#257de0")
    ax.axhline(250, color="#f47230", ls="--"); ax.axhline(0, color="#191919", lw=1)
    ax.set_xlabel("simulated error in the signal, bp"); ax.set_ylabel("thousand VND a year")
    ax.set_title("Simulation: a noisier signal earns less")
    fig.tight_layout(); fig.savefig(OUT / "noise.png"); plt.close(fig)


if __name__ == "__main__":
    main()
