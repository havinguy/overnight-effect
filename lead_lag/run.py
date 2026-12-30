"""VN30F vs VN30 index, minute by minute.

PRE-REGISTERED in lead_lag/RULES.md (committed before this script was first run). (a) daily cross-correlations of 1-minute
returns, raw and AR(5)-adjusted on past days. (b) one VN30F-only rule: follow a minute beyond the past-20-day 99th
percentile, enter at the open of t+2, exit at the open of t+7, 3.3 bp. PASS only if mean net > 0, day-clustered t >= 2.0,
both halves > 0, > 0 at 5.3 bp and n >= 100. (a) does not enter the verdict.

Writes CSVs and PNGs next to this file. No price is written. Usage: python3 lead_lag/run.py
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

RAW = ROOT / "data" / "raw_intraday" / "lead_lag"
MINUTES = [f"{h:02d}:{m:02d}" for h, m in (divmod(x, 60) for x in [*range(555, 690), *range(780, 870)])]
SPLIT = 135                                  # first minute of the afternoon session in the 225-minute grid
LAGS, AR, LOOKBACK, COST = range(-10, 11), 5, 20, 3.3


def grid(name: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """day x minute matrices of close and open, and the number of minutes present per day."""
    d = pd.read_csv(RAW / f"{name}.csv", parse_dates=["ts"])
    d["date"], d["hm"] = d.ts.dt.normalize(), d.ts.dt.strftime("%H:%M")
    d = d[(d.date <= pd.Timestamp(DATA_CAP)) & (d.date >= pd.Timestamp("2020-05-11")) & d.hm.isin(MINUTES)]
    c = d.pivot(index="date", columns="hm", values="close").reindex(columns=MINUTES)
    o = d.pivot(index="date", columns="hm", values="open").reindex(columns=MINUTES)
    return c, o, d.groupby("date").size()


def returns(close: np.ndarray, step: int = 1) -> list[np.ndarray]:
    """Log returns per session [morning, afternoon], days x (minutes - 1); gaps take the previous close."""
    out = []
    for a, b in ((0, SPLIT), (SPLIT, len(MINUTES))):
        x = pd.DataFrame(close[:, a:b]).ffill(axis=1).bfill(axis=1).to_numpy()
        if step > 1:
            x = x[:, step - 1::step]
        out.append(np.diff(np.log(x), axis=1))
    return out


def adjust(sess: list[np.ndarray]) -> list[np.ndarray]:
    """AR(5) residuals; coefficients pooled over the previous LOOKBACK days. NaN for the first days and first 5 minutes."""
    design = []
    for r in sess:
        X = np.stack([np.ones_like(r[:, AR:])] + [r[:, AR - k:-k] for k in range(1, AR + 1)], axis=2)
        design.append((X, r[:, AR:]))
    out = [np.full_like(r, np.nan) for r in sess]
    for i in range(LOOKBACK, len(sess[0])):
        X = np.concatenate([x[i - LOOKBACK:i].reshape(-1, AR + 1) for x, _ in design])
        y = np.concatenate([y[i - LOOKBACK:i].ravel() for _, y in design])
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        for s, (x, yy) in enumerate(design):
            out[s][i, AR:] = yy[i] - x[i] @ beta
    return out


def xcorr(f: list[np.ndarray], idx: list[np.ndarray], lags) -> np.ndarray:
    """days x lags correlation of f_t with i_{t+k}, pairs inside one session."""
    res = np.full((len(f[0]), len(lags)), np.nan)
    for d in range(len(f[0])):
        for j, k in enumerate(lags):
            a, b = [], []
            for fs, xs in zip(f, idx):
                u, v = fs[d], xs[d]
                u, v = (u[:len(u) - k], v[k:]) if k >= 0 else (u[-k:], v[:len(v) + k])
                ok = ~(np.isnan(u) | np.isnan(v))
                a.append(u[ok])
                b.append(v[ok])
            a, b = np.concatenate(a), np.concatenate(b)
            if len(a) > 20 and a.std() > 0 and b.std() > 0:
                res[d, j] = np.corrcoef(a, b)[0, 1]
    return res


def nw_t(v: np.ndarray) -> float:
    v = v[~np.isnan(v)]
    n = len(v)
    e = v - v.mean()
    L = int(np.floor(4 * (n / 100) ** (2 / 9)))
    s = e @ e / n
    for k in range(1, L + 1):
        s += 2 * (1 - k / (L + 1)) * (e[k:] @ e[:-k]) / n
    return float(v.mean() / np.sqrt(s / n))


def cluster_t(net: np.ndarray, day: np.ndarray, ndays: int) -> float:
    n = len(net)
    if n < 3:
        return np.nan
    s = np.bincount(day, weights=net - net.mean(), minlength=ndays)
    M = int(np.floor(4 * (ndays / 100) ** (2 / 9)))
    v = s @ s
    for L in range(1, M + 1):
        v += 2 * (1 - L / (M + 1)) * (s[L:] @ s[:-L])
    return float(net.mean() / (np.sqrt(v) / n))


def trades(f1: list[np.ndarray], close: np.ndarray, opn: np.ndarray, entry_lag: int = 2) -> pd.DataFrame:
    """The committed rule; entry_lag=3 is the declared later-entry variant."""
    absr = np.abs(np.concatenate(f1, axis=1))
    rows = []
    for d in range(LOOKBACK, len(close)):
        thr = np.percentile(absr[d - LOOKBACK:d], 99)
        for (a, b), r in zip(((0, SPLIT), (SPLIT, len(MINUTES))), f1):
            free = 0
            for t in range(1, b - a):                      # r[d, t-1] is the return ending with minute t
                x, ent, ex = r[d, t - 1], t + entry_lag, t + entry_lag + 5
                if t < free or ex >= b - a or abs(x) <= thr:
                    continue
                pe, px = opn[d, a + ent], opn[d, a + ex]
                if np.isnan(pe) or np.isnan(px) or np.isnan(close[d, a + t]):
                    continue
                rows.append((d, np.sign(x), np.sign(x) * (px / pe - 1) * 1e4))
                free = t + 5
    return pd.DataFrame(rows, columns=["day", "side", "gross"])


def main() -> None:
    fc, fo, nf = grid("dnse_F1M_1m")
    ic, _, ni = grid("dnse_VN30_1m")
    days = nf[nf >= 180].index.intersection(ni[ni >= 180].index).sort_values()
    N, half = len(days), len(days) // 2
    F, I, O = fc.loc[days].to_numpy(), ic.loc[days].to_numpy(), fo.loc[days].to_numpy()

    # (a) who leads
    f1, i1 = returns(F), returns(I)
    fa, ia = adjust(f1), adjust(i1)
    lags = list(LAGS)
    raw = xcorr(f1, i1, lags)[LOOKBACK:]
    adj = xcorr(fa, ia, lags)[LOOKBACK:]
    second = np.arange(LOOKBACK, N) >= half
    xc = pd.DataFrame({"lag": lags, "raw": np.nanmean(raw, 0), "raw_t": [nw_t(raw[:, j]) for j in range(len(lags))],
                       "adjusted": np.nanmean(adj, 0), "adjusted_t": [nw_t(adj[:, j]) for j in range(len(lags))]})
    xc.round(5).to_csv(HERE / "xcorr.csv", index=False)

    def D(m, ls, K):
        return m[:, [ls.index(k) for k in range(1, K + 1)]].sum(1) - m[:, [ls.index(-k) for k in range(1, K + 1)]].sum(1)

    ac = xcorr(i1, i1, [1])[LOOKBACK:, 0]
    acf = xcorr(f1, f1, [1])[LOOKBACK:, 0]
    f5, i5 = returns(F, 5), returns(I, 5)
    five = xcorr(f5, i5, [-2, -1, 0, 1, 2])[LOOKBACK:]
    Da, Dr = D(adj, lags, 5), D(raw, lags, 5)
    med = np.nanmedian(ac)
    stats = []
    for lab, v in (("D adjusted, all", Da), ("D adjusted, first half", Da[~second]), ("D adjusted, second half", Da[second]),
                   ("D raw, all", Dr), ("D raw, first half", Dr[~second]), ("D raw, second half", Dr[second]),
                   ("D adjusted, high index autocorrelation days", Da[ac > med]),
                   ("D adjusted, low index autocorrelation days", Da[ac <= med]),
                   ("D raw, 5-minute returns lags 1-2", D(five, [-2, -1, 0, 1, 2], 2)),
                   ("lag-1 autocorrelation, index", ac), ("lag-1 autocorrelation, futures", acf)):
        stats.append(dict(measure=lab, mean=np.nanmean(v), t=nw_t(v), days=int((~np.isnan(v)).sum())))
    for y in sorted(set(days[LOOKBACK:].year)):
        v = Da[days[LOOKBACK:].year == y]
        stats.append(dict(measure=f"D adjusted, {y}", mean=np.nanmean(v), t=nw_t(v), days=len(v)))
    share = np.nanmean(Da) / np.nanmean(Dr)                # stale-price test (ii)
    stats.append(dict(measure="share of raw D that survives the adjustment", mean=share, t=np.nan, days=N - LOOKBACK))
    st = pd.DataFrame(stats)
    st.round(5).to_csv(HERE / "lead_stats.csv", index=False)
    h = st.set_index("measure")
    a1, a2 = h.loc["D adjusted, first half"], h.loc["D adjusted, second half"]
    lead = ("futures lead" if min(a1["mean"], a2["mean"]) > 0 and min(a1.t, a2.t) >= 2 else
            "index leads" if max(a1["mean"], a2["mean"]) < 0 and max(a1.t, a2.t) <= -2 else "no clear lead")
    length = 0
    for k in range(1, 11):
        r = xc.set_index("lag").loc[k if lead != "index leads" else -k]
        if r.adjusted >= 0.02 and r.adjusted_t >= 2:
            length = k
        else:
            break

    # (b) the trading rule (VN30F only)
    base = trades(f1, F, O)
    late = trades(f1, F, O, entry_lag=3)

    def row(t: pd.DataFrame, cost: float, label: str, mask=None) -> dict:
        t = t if mask is None else t[mask]
        v, d = (t.gross - cost).to_numpy(), t.day.to_numpy()
        a, b = v[d < half], v[d >= half]
        return dict(test=label, n=len(v), mean_bp=v.mean(), t=cluster_t(v, d, N), first_half_bp=a.mean() if len(a) else np.nan,
                    second_half_bp=b.mean() if len(b) else np.nan, win_rate=(v > 0).mean())

    T = [row(base, COST, "MAIN (3.3 bp)"), row(base, 0, "gross"), row(base, 2.3, "cost 2.3 bp"), row(base, 5.3, "cost 5.3 bp"),
         row(late, COST, "enter one minute later"), row(late, 0, "enter one minute later, gross"),
         row(base, 3.2, "cost 3.2 bp (amendment)"), row(base, 3.5, "cost 3.5 bp (amendment)"), row(base, COST, "longs", base.side > 0), row(base, COST, "shorts", base.side < 0)]
    yr = days.year.to_numpy()
    T += [row(base, COST, str(y), yr[base.day] == y) for y in sorted(set(yr[base.day]))]
    T = pd.DataFrame(T)
    T.round(3).to_csv(HERE / "rule_summary.csv", index=False)
    pd.DataFrame({"date": days[base.day].date, "direction": base.side.astype(int), "net_bp": (base.gross - COST).round(2)}
                 ).to_csv(HERE / "trades.csv", index=False)
    m = T.iloc[0]
    checks = {"mean net > 0": bool(m.mean_bp > 0), "t >= 2.0": bool(m.t >= 2), "both halves > 0": bool(min(m.first_half_bp, m.second_half_bp) > 0),
              "> 0 at 5.3 bp": bool(T.iloc[3].mean_bp > 0), "n >= 100": bool(m.n >= 100)}
    verdict = "PASS" if all(checks.values()) else "KILL"

    print(f"sample days {N} ({days[0].date()} .. {days[-1].date()}); half split {days[half].date()}")
    print(xc.round(4).to_string(index=False))
    print(st.round(4).to_string(index=False))
    print(f"(a): {lead}; lead length {length} min; {share:.0%} of raw D survives" + ("; MOSTLY STALE PRICES" if share < 0.5 else ""))
    print(T.round(3).to_string(index=False))
    print(checks, "->", verdict)
    charts(xc, T, base, days, lead, verdict, share)


def charts(xc, T, base, days, lead, verdict, share) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, grey = "#257de0", "#9c9c9c"
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6", "font.size": 11})
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(xc.lag - .2, xc.raw, width=.4, color=grey, label="raw")
    ax.bar(xc.lag + .2, xc.adjusted, width=.4, color=blue, label="stale-adjusted")
    ax.axhline(0, color="black", lw=.8)
    ax.axvline(0, color="black", lw=.6, ls=":")
    ax.set_xlabel("minutes: index moves first  <  0  <  futures move first")
    ax.set_ylabel("average daily correlation")
    ax.set_title("VN30F moves first, but mostly because index prices are stale" if share < 0.5 and lead == "futures lead"
                 else f"VN30F against VN30, 1-minute returns ({lead})")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(HERE / "chart_xcorr.png", dpi=150)

    fig, ax = plt.subplots(figsize=(8, 4))
    for cost, lab, col in ((0, "before cost", grey), (COST, f"after {COST} bp", blue)):
        ax.plot(days[base.day], (base.gross - cost).cumsum() / 100, color=col, label=lab, lw=1.6)
    ax.axhline(0, color="black", lw=.8)
    ax.set_ylabel("sum of trade returns, %")
    ax.set_title(f"5-minute follow-the-move rule on VN30F (verdict: {verdict})")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(HERE / "chart_rule.png", dpi=150)


if __name__ == "__main__":
    main()
