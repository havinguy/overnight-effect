"""Closing-auction reversal. Implements closing_auction/RULES.md (read it first; decision rule is fixed there).

Run: python3 closing_auction/analyze.py   -> closing_auction/results/*.csv, *.png, summary.json
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from data_cap import DATA_CAP

DATA = ROOT / "data" / "raw_closeauction_20261229"
OUT = Path(__file__).resolve().parent / "results"
HM = lambda h, m: h * 60 + m


def daily_features(sym):
    """One row per traded day for a symbol, from 1-minute bars."""
    p = DATA / "minute" / f"{sym}.csv.gz"
    if not p.exists():
        return None
    d = pd.read_csv(p, parse_dates=["time"])
    d = d[d.time < pd.Timestamp(DATA_CAP) + pd.Timedelta(days=1)].sort_values("time")
    d["date"] = d.time.dt.normalize()
    tm = d.time.dt.hour * 60 + d.time.dt.minute
    g = d.groupby("date")
    out = pd.DataFrame({
        "value": g.accval.last() / 1000.0,   # VND bn (accval: cumulative, million VND)
        "O": g.o.first(), "hi": g.h.max(), "lo": g.l.min(), "last": g.c.last(), "raw_vol": g.v.sum(),
        "offex": ((tm < HM(9, 15)) | (tm > HM(14, 45))).groupby(d.date).any(),
    })
    out["C"] = d[tm == HM(14, 45)].groupby("date").c.last()
    pre = (tm >= HM(14, 0)) & (tm < HM(14, 30))
    out["P1430"] = d[pre].groupby("date").c.last()
    out["P1415"] = d[(tm >= HM(13, 45)) & (tm < HM(14, 15))].groupby("date").c.last()
    w = d[(tm >= HM(14, 15)) & (tm < HM(14, 30)) & (d.v > 0)]
    out["VWAP"] = (w.c * w.v).groupby(w.date).sum() / w.v.groupby(w.date).sum()
    # raw (unadjusted) price level, for the tick size only: VND traded / shares, over the whole day
    out["rawpx"] = g.accval.last() * 1e6 / g.v.sum().replace(0, np.nan)
    out["sym"] = sym
    return out.reset_index()


def load_panel():
    cand = json.loads((DATA / "candidates.json").read_text())
    P = pd.concat([x for x in map(daily_features, cand) if x is not None], ignore_index=True)
    n = P.groupby("date").sym.size()
    cal = n[n >= 50].index.sort_values()          # market trading days
    P = P[P.date.isin(cal)]
    return P, cal


def universe(P, cal):
    """{month Period: set of symbols}, from the 60 trading days before the month."""
    val = P.pivot(index="date", columns="sym", values="value").reindex(cal)
    off = P.pivot(index="date", columns="sym", values="offex").reindex(cal).astype(float).fillna(0)
    U = {}
    for m in cal.to_period("M").unique():
        past = cal[cal < m.start_time]
        if len(past) < 60:
            continue
        w = past[-60:]
        v = val.loc[w]
        med = v.fillna(0).median()
        ok = (off.loc[w].sum() == 0) & (v.notna().sum() >= 40) & (med >= 10)
        U[m] = set(med[ok].nlargest(100).index)
    return U


def build(P, cal, U):
    """Stock-day table of eligible observations, plus exclusion counts."""
    nxt = dict(zip(cal[:-1], cal[1:]))
    P = P.set_index(["sym", "date"], drop=False).rename_axis([None, None])
    mem = pd.Series(False, index=P.index)
    per = P.date.dt.to_period("M")
    for m, names in U.items():
        mem |= (per == m) & P.sym.isin(names)
    X = P[mem & P.date.isin(nxt)].copy()
    X["next_date"] = X.date.map(nxt)
    N = P[["O", "C", "hi", "lo", "offex"]].reindex(pd.MultiIndex.from_arrays([X.sym, X.next_date]))
    for k in ["O", "C", "offex"]:
        X[k + "_next"] = N[k].values
    prev = dict(zip(cal[1:], cal[:-1]))
    X["C_prev"] = P["C"].reindex(pd.MultiIndex.from_arrays([X.sym, X.date.map(prev)])).values
    exd = set()
    for s in X.sym.unique():
        for e in json.loads((DATA / "events" / f"{s}.json").read_text()):
            if e.get("exrightDate"):
                i = cal.searchsorted(pd.Timestamp(e["exrightDate"][:10]))   # non-trading date -> next trading day
                if i < len(cal):
                    exd.add((s, cal[i]))
    counts = {"member_stock_days": len(X)}

    def drop(mask, why):
        nonlocal X
        counts[why] = int(mask.sum())
        X = X[~mask]

    drop((X.offex == True) | (X.offex_next == True), "off_exchange_bars")
    drop(X.C.isna(), "no_auction_close")
    drop(X.P1430.isna(), "no_P1430")
    drop(X.O_next.isna(), "no_next_open")
    drop(pd.Series([(s, d) in exd for s, d in zip(X.sym, X.next_date)], index=X.index), "ex_date_next_day")
    X["on"] = np.log(X.O_next / X.C)
    drop(X.on.abs() > 0.075, "overnight_beyond_band")
    X["a"] = np.log(X.C / X.P1430)
    n = X.groupby("date").sym.transform("size")
    drop(n < 50, "thin_day")
    counts["eligible"] = len(X)
    return X.reset_index(drop=True), counts


def weights(x, n, top):
    """Weight per row for the n largest (top) or smallest values; ties at the cut-off share equally."""
    v = x if top else -x
    cut = np.sort(v)[-n]
    above, tie = v > cut, v == cut
    w = above.astype(float)
    w[tie] = (n - above.sum()) / tie.sum()
    return w / n


def daily_gains(X, sig="a", ret="on", by=None):
    """Per-date U (seller gain), D (buyer gain), g, auction moves. by = column to sort within (size)."""
    rows = []
    for d, z in X.dropna(subset=[sig, ret]).groupby("date"):
        r = z[ret].values
        m = r.mean()
        parts = [z] if by is None else [y for _, y in z.groupby(by)]
        U, D, au, ad, tu, td = [], [], [], [], [], []
        for y in parts:
            n = int(round(0.1 * len(y)))
            if n < 1:
                continue
            s = y[sig].values
            wu, wd = weights(s, n, True), weights(s, n, False)
            ab = y.a.values - z.a.values.mean()
            tick = np.where(y.rawpx < 10000, 10, np.where(y.rawpx < 50000, 50, 100)) / y.rawpx.values
            U.append(-(wu @ (y[ret].values - m))); D.append(wd @ (y[ret].values - m))
            au.append(wu @ ab); ad.append(wd @ ab)
            tu.append(wu @ (y.a.values / tick)); td.append(wd @ (y.a.values / tick))
        if U:
            rows.append((d, np.mean(U), np.mean(D), np.mean(au), np.mean(ad), np.mean(tu), np.mean(td)))
    G = pd.DataFrame(rows, columns=["date", "U", "D", "a_up", "a_dn", "tk_up", "tk_dn"]).set_index("date")
    G["g"] = (G.U + G.D) / 2
    return G


def nw_t(x, L=5):
    x = np.asarray(x, float); e = x - x.mean(); n = len(x)
    v = e @ e / n + 2 * sum((1 - k / (L + 1)) * (e[k:] @ e[:-k]) / n for k in range(1, L + 1))
    return x.mean() / np.sqrt(v / n)


def block_ci(x, block=10, B=5000, seed=1):
    x = np.asarray(x, float); n = len(x); rng = np.random.default_rng(seed)
    k = int(np.ceil(n / block))
    st = rng.integers(0, n, size=(B, k))
    idx = (st[:, :, None] + np.arange(block)).reshape(B, -1)[:, :n] % n
    return np.quantile(x[idx].mean(1), [0.025, 0.975])


def stats(G, label):
    lo, hi = block_ci(G.g)
    bp = 1e4
    return dict(test=label, days=len(G), gain_bp=G.g.mean() * bp, ci_lo=lo * bp, ci_hi=hi * bp,
                t_nw=nw_t(G.g), t_plain=G.g.mean() / (G.g.std() / np.sqrt(len(G))),
                seller_bp=G.U.mean() * bp, buyer_bp=G.D.mean() * bp)


def rebalance_dates(cal):
    bad = set()
    s = cal.to_series()
    for (y, m), z in s.groupby([cal.year, cal.month]):
        fr = pd.date_range(f"{y}-{m:02d}-01", periods=31)
        fr = fr[fr.month == m]
        third = lambda wd: fr[fr.weekday == wd][2]
        for wd, months in ((3, range(1, 13)), (4, (3, 6, 9, 12))):
            if m in months:
                prior = cal[cal <= third(wd)]
                if len(prior): bad.add(prior[-1])
        if m in (1, 2, 4, 5, 7, 8, 10, 11) and z.iloc[-1] < cal[-1]:
            bad.add(z.iloc[-1])
    return bad


def size_tercile(X):
    q_end = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
    mc = {}
    for s in X.sym.unique():
        r = json.loads((DATA / "stats" / f"{s}.json").read_text())
        ser = {pd.Timestamp(f"{x['year']}-{q_end[int(x['quarter'])]}"): x["marketCap"]
               for x in r if x.get("quarter") in (1, 2, 3, 4) and x.get("marketCap")}
        mc[s] = pd.Series(list(ser.values()), index=pd.DatetimeIndex(list(ser.keys())), dtype=float).sort_index()
    cache = {}

    def get(s, d):
        key = (s, d.year, d.month)
        if key not in cache:
            past = mc[s][mc[s].index < d.replace(day=1)]
            cache[key] = past.iloc[-1] if len(past) else np.nan
        return cache[key]

    X["mcap"] = [get(s, d) for s, d in zip(X.sym, X.date)]
    rk = X.groupby("date").mcap.rank(pct=True)
    return pd.cut(rk, [0, 1 / 3, 2 / 3, 1.0], labels=["small", "mid", "large"]).astype(object)


def main():
    OUT.mkdir(exist_ok=True)
    P, cal = load_panel()
    U = universe(P, cal)
    X, counts = build(P, cal, U)

    G = daily_gains(X)
    mkt = X.groupby("date").on.mean().reindex(G.index) * 1e4
    absolute = {"market_overnight_bp": mkt.mean()}
    for lab, z in (("full", slice(None)), ("first_half", slice(None, len(G) // 2)), ("second_half", slice(len(G) // 2, None))):
        absolute[f"seller_abs_bp_{lab}"] = (G.U * 1e4 - mkt).iloc[z].mean()   # not market-adjusted
        absolute[f"buyer_abs_bp_{lab}"] = (G.D * 1e4 + mkt).iloc[z].mean()
    absolute["days_g_positive"] = (G.g > 0).mean()
    half = len(G) // 2
    main_rows = [stats(G, "main"), stats(G.iloc[:half], "first half"), stats(G.iloc[half:], "second half")]
    s, h1, h2 = main_rows
    checks = {"gain>10bp": s["gain_bp"] > 10, "t>=2": s["t_nw"] >= 2.0,
              "both halves>0": h1["gain_bp"] > 0 and h2["gain_bp"] > 0,
              "both groups>0": s["seller_bp"] > 0 and s["buyer_bp"] > 0}
    checks = {k: bool(v) for k, v in checks.items()}
    verdict = "PASS" if all(checks.values()) else "KILL"

    rob = []
    X["size"] = size_tercile(X)
    for k in ["small", "mid", "large"]:
        sub = X[X["size"] == k]
        n = sub.groupby("date").sym.transform("size")
        # within-tercile sort; market move stays the all-stock mean of that day
        m = X.groupby("date").on.mean()
        rows = []
        for d, y in sub[n >= 10].groupby("date"):
            nn = int(round(0.1 * len(y)))
            wu, wd = weights(y.a.values, nn, True), weights(y.a.values, nn, False)
            r = y.on.values - m[d]
            rows.append((d, -(wu @ r), wd @ r))
        g = pd.DataFrame(rows, columns=["date", "U", "D"]).set_index("date"); g["g"] = (g.U + g.D) / 2
        rob.append(stats(g, f"size {k}"))
    for y in sorted(G.index.year.unique()):
        rob.append(stats(G[G.index.year == y], f"year {y}"))
    rb = rebalance_dates(cal)
    rob.append(stats(G[~G.index.isin(rb)], "ex rebalance/expiry days"))

    X["cc"] = np.log(X.C_next / X.C)
    rob.append(stats(daily_gains(X, ret="cc"), "exit at next close"))
    move = np.log(X["last"] / X.C_prev)  # day t close against previous close (adjusted)
    locked = (move.abs() >= 0.065) & ((X.C >= X.hi) | (X.C <= X.lo))
    counts["ceiling_floor_closes"] = int(locked.sum())
    rob.append(stats(daily_gains(X[~locked]), "ex ceiling/floor closes"))
    X["placebo"] = np.log(X.P1430 / X.P1415)
    rob.append(stats(daily_gains(X, sig="placebo"), "placebo 14:15-14:30 sort"))
    X["a_vwap"] = np.log(X.C / X.VWAP)
    rob.append(stats(daily_gains(X, sig="a_vwap"), "bounce: sort vs VWAP"))
    tick = np.where(X.rawpx < 10000, 10, np.where(X.rawpx < 50000, 50, 100)) / X.rawpx
    rob.append(stats(daily_gains(X[X.a.abs() > 1.2 * tick]), "bounce: drop <=1 tick"))

    move_tbl = {"auction_move_up_bp": G.a_up.mean() * 1e4, "auction_move_dn_bp": G.a_dn.mean() * 1e4,
                "auction_move_up_ticks": G.tk_up.mean(), "auction_move_dn_ticks": G.tk_dn.mean(),
                "share_reversed_up": G.U.mean() / G.a_up.mean(), "share_reversed_dn": G.D.mean() / -G.a_dn.mean(),
                "share_of_stockdays_zero_move": float((X.a == 0).mean())}
    pd.DataFrame(main_rows).round(3).to_csv(OUT / "main.csv", index=False)
    pd.DataFrame(rob).round(3).to_csv(OUT / "robustness.csv", index=False)
    G.to_csv(OUT / "daily_gains.csv")
    summ = dict(verdict=verdict, checks=checks, start=str(G.index[0].date()), end=str(G.index[-1].date()),
                names_per_day=float(X.groupby("date").size().mean()), symbols=int(X.sym.nunique()),
                counts=counts, moves=move_tbl, absolute=absolute)
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1, default=float))
    charts(X, G, rob)
    print(json.dumps(summ, indent=1, default=float))
    print(pd.DataFrame(main_rows + rob).round(2).to_string(index=False))


def charts(X, G, rob):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 9})
    fig, ax = plt.subplots(figsize=(8, 3.5), dpi=130)
    for col, lab, c in (("g", "average of both", "#1f4e99"), ("U", "seller (pushed up)", "#d9822b"), ("D", "buyer (pushed down)", "#2a8f6a")):
        ax.plot(G.index, G[col].cumsum() * 1e4, label=lab, color=c, lw=1.4)
    ax.axhline(0, color="k", lw=.6); ax.set_ylabel("cumulative gain, bp"); ax.legend(frameon=False)
    ax.set_title("Gain from trading in the auction instead of the next open")
    fig.tight_layout(); fig.savefig(OUT / "cumulative.png"); plt.close(fig)

    y = X.copy()
    y["ab"] = y.a - y.groupby("date").a.transform("mean")
    y["onm"] = y.on - y.groupby("date").on.transform("mean")
    y["dec"] = np.ceil(y.groupby("date").ab.rank(pct=True) * 10).clip(1, 10)
    t = y.groupby(["date", "dec"])[["ab", "onm"]].mean().groupby("dec").mean() * 1e4
    fig, ax = plt.subplots(1, 2, figsize=(8, 3.2), dpi=130)
    ax[0].bar(t.index, t.ab, color="#888"); ax[0].set_title("Auction move vs market, bp")
    ax[1].bar(t.index, t.onm, color="#1f4e99"); ax[1].set_title("Next overnight move vs market, bp")
    for a in ax: a.axhline(0, color="k", lw=.6); a.set_xlabel("decile of auction move (10 = pushed up most)")
    fig.tight_layout(); fig.savefig(OUT / "deciles.png"); plt.close(fig)

    r = pd.DataFrame(rob)
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=130)
    pos = np.arange(len(r))[::-1]
    ax.errorbar(r.gain_bp, pos, xerr=[r.gain_bp - r.ci_lo, r.ci_hi - r.gain_bp], fmt="o", color="#1f4e99", capsize=2)
    ax.set_yticks(pos, r.test); ax.axvline(0, color="k", lw=.6); ax.axvline(10, color="#c0392b", lw=.8, ls="--")
    ax.set_xlabel("average gain, bp (95% block-bootstrap CI; dashed = 10 bp bar)")
    fig.tight_layout(); fig.savefig(OUT / "robustness.png"); plt.close(fig)


if __name__ == "__main__":
    main()
