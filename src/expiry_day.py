"""VN30 futures expiry-day settlement test.

PRE-REGISTERED in results/expiry_day/RULES.md (committed before this script was first run). Summary: on expiry day, fade the
VN30 index's 14:15 -> 14:45 move with the next contract from the 14:45 auction to 11:30 next session, 3.3 bp round trip.
PASS only if mean net > 0, Newey-West t >= 2.0, both halves > 0, beats non-expiry Thursdays and n >= 40; otherwise KILL.

Writes results/expiry_day/{summary,trades,index_move}.csv, data_checks.md and chart PNGs. No price is written.
Usage: python3 src/expiry_day.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from data_cap import DATA_CAP, ROOT
from lastday_momentum import boot_ci, combined, nw_t, pick
from lastday_momentum_qc import expiries, load, md

IDX = ROOT / "data" / "raw_intraday" / "expiry_day"
OUT = ROOT / "results" / "expiry_day"
COST, FIRST_EXPIRY = 3.3, pd.Timestamp("2022-06-16")


def idx_load(name: str) -> pd.DataFrame:
    d = pd.read_csv(IDX / f"{name}.csv", parse_dates=["ts"])
    d["date"] = d.ts.dt.normalize()
    d["hm"] = d.ts.dt.strftime("%H:%M")
    return d


def build() -> tuple[pd.DataFrame, dict]:
    """One row per trading Thursday or expiry day in the sample, with every leg the test needs."""
    f1, f2 = combined("F1M"), combined("F2M")
    one, five = idx_load("dnse_VN30_1m"), idx_load("dnse_VN30_5m")
    ix = dict(tuple(pd.concat([one, five[~five.date.isin(set(one.date))]]).sort_values("ts").groupby("date")))
    cal = pd.DatetimeIndex(sorted(set().union(*[set(load(f"{s}_F1M_1d").date) for s in ("dnse", "vci", "vnd")])))
    cal = cal[cal <= pd.Timestamp(DATA_CAP)]
    exp = [e for e in expiries(cal) if e >= FIRST_EXPIRY]
    days = sorted(set(exp) | {d for d in cal if d.weekday() == 3 and d >= pd.Timestamp("2022-06-01")})
    pos = {d: i for i, d in enumerate(cal)}
    rows = []
    for t in days:
        if pos[t] + 1 >= len(cal):
            continue
        n = cal[pos[t] + 1]
        i, a, b = ix.get(t), f1.get(n), f2.get(t)
        i1 = pick(i, "14:05", "14:15", "close", -1)
        rows.append(dict(
            date=t, next=n, expiry=t in set(exp), dow=t.day_name(),
            m=pick(i, "14:45", "14:46", "close", -1) / i1 - 1, m_exec=pick(i, "14:20", "14:30", "close", -1) / i1 - 1,
            entry_f2=pick(b, "14:45", "14:46", "close", -1), entry_f1=pick(f1.get(t), "14:45", "14:46", "close", -1),
            exit_1130=pick(a, "11:20", "11:31", "close", -1), exit_open=pick(a, "08:45", "09:16", "open", 0),
            exit_close=pick(a, "14:45", "14:46", "close", -1), exit_1130_f2=pick(f2.get(n), "11:20", "11:31", "close", -1),
            bars_1m=t in set(one.date)))
    return pd.DataFrame(rows).set_index("date"), ix


def net(x: pd.DataFrame, cost: float = COST, sig: str = "m", entry: str = "entry_f2", exit_: str = "exit_1130") -> pd.Series:
    x = x[x[sig].notna() & (x[sig] != 0) & x[entry].notna() & x[exit_].notna()]
    return -np.sign(x[sig]) * (x[exit_] / x[entry] - 1) * 1e4 - cost


def stats(r: pd.Series, label: str) -> dict:
    v = r.to_numpy()
    n = len(v)
    lo, hi = boot_ci(v) if n >= 10 else (np.nan, np.nan)
    return dict(test=label, n=n, mean_bp=v.mean() if n else np.nan, nw_t=nw_t(v),
                plain_t=v.mean() / (v.std(ddof=1) / np.sqrt(n)) if n > 2 else np.nan, ci_lo=lo, ci_hi=hi,
                sd_bp=v.std(ddof=1) if n > 1 else np.nan, win_rate=(v > 0).mean() if n else np.nan)


def welch(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    d = a.mean() - b.mean()
    return float(d), float(d / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def main() -> None:
    d, ix = build()
    E, C = d[d.expiry], d[~d.expiry]
    main_r, ctrl = net(E), net(C, entry="entry_f1")
    half = len(main_r) // 2
    T = [stats(main_r, "MAIN: expiry days"), stats(main_r.iloc[:half], "first half"), stats(main_r.iloc[half:], "second half"),
         stats(ctrl, "control: non-expiry Thursdays"), stats(net(E, cost=0), "gross (no cost)"),
         stats(net(E, cost=2.3), "cost 2.3 bp"), stats(net(E, cost=5.3), "cost 5.3 bp"),
         stats(net(E, exit_="exit_open"), "exit next open"), stats(net(E, exit_="exit_close"), "exit next close"),
         stats(net(E, sig="m_exec"), "executable signal (to 14:30)"),
         stats(net(C, sig="m_exec", entry="entry_f1"), "control, executable signal"),
         stats(net(C, entry="entry_f2", exit_="exit_1130_f2"), "control in literal F2M (check)")]
    T += [stats(g, str(y)) for y, g in main_r.groupby(main_r.index.year)]
    T = pd.DataFrame(T)
    m, h1, h2, c = (T.iloc[k] for k in range(4))
    rng = np.random.default_rng(1)
    pool = ctrl.to_numpy()
    draws = np.array([rng.choice(pool, len(main_r), replace=False).mean() for _ in range(10_000)])
    pctile = float((draws < m.mean_bp).mean() * 100)
    checks = {"mean net > 0": bool(m.mean_bp > 0), "NW t >= 2.0": bool(m.nw_t >= 2.0),
              "both halves > 0": bool(h1.mean_bp > 0 and h2.mean_bp > 0), "beats non-expiry Thursdays": bool(m.mean_bp > c.mean_bp),
              "n >= 40": bool(m.n >= 40)}
    verdict = "PASS" if all(checks.values()) else "KILL"

    moves = []
    for lab, f in (("signed move, bp", lambda s: s * 1e4), ("size of move, bp", lambda s: s.abs() * 1e4),
                   ("share of up moves", lambda s: (s > 0).astype(float))):
        a, b = f(E.m.dropna()).to_numpy(), f(C.m.dropna()).to_numpy()
        diff, t = welch(a, b)
        moves.append(dict(measure=lab, expiry=a.mean(), other_thursdays=b.mean(), difference=diff, welch_t=t, n_expiry=len(a), n_other=len(b)))
    moves = pd.DataFrame(moves)

    OUT.mkdir(parents=True, exist_ok=True)
    T.round(3).to_csv(OUT / "summary.csv", index=False)
    moves.round(3).to_csv(OUT / "index_move.csv", index=False)
    pd.DataFrame({"date": main_r.index.date, "direction": (-np.sign(E.m[main_r.index])).astype(int), "net_bp": main_r.round(2).values}
                 ).to_csv(OUT / "trades.csv", index=False)
    print(T.round(3).to_string(index=False))
    print(moves.round(3).to_string(index=False))
    print(f"\nexpiries in sample {len(E)}, traded {len(main_r)} ({main_r.index[0].date()} .. {main_r.index[-1].date()}); "
          f"non-expiry Thursdays {len(C)}, traded {len(ctrl)}; placebo percentile {pctile:.1f}; "
          f"difference expiry - control {m.mean_bp - c.mean_bp:+.2f} bp, Welch t {welch(main_r.to_numpy(), pool)[1]:.2f}")
    print(checks, "->", verdict)
    data_checks(d, E, ix, main_r, pctile, verdict)
    charts(main_r, ctrl, T, verdict)


def data_checks(d, E, ix, main_r, pctile, verdict) -> None:
    moved = E[E.dow != "Thursday"]
    vol1, vol2 = load("dnse_F1M_1m").groupby("date").volume.sum(), load("dnse_F2M_1m").groupby("date").volume.sum()
    ratio = (vol2.reindex(E.next) / vol2.reindex(E.index).to_numpy()).dropna()
    atc = pd.Series({t: pick(ix.get(t), "14:45", "14:46", "close", -1) for t in d.index}).dropna()
    L = ["# Expiry-day test: data checks", "", f"Verdict of the run: {verdict}. Expiry mean sits at percentile {pctile:.1f} of the random-Thursday placebo.", "",
         f"Expiries: {len(E)}, traded {len(main_r)}. Missing inputs: {', '.join(str(x.date()) for x in E.index.difference(main_r.index)) or 'none'}.",
         f"Expiry days moved off Thursday by a holiday: {', '.join(f'{t.date()} ({r.dow})' for t, r in moved.iterrows()) or 'none'}.",
         f"Next sessions more than 4 calendar days later: {', '.join(f'{t.date()} -> {r.next.date()}' for t, r in E.iterrows() if (r.next - t).days > 4) or 'none'}.",
         f"F2M volume next session / F2M volume on expiry day: below 0.2 on {int((ratio < 0.2).sum())} of {len(ratio)} expiries "
         "(confirms the series had switched contracts).",
         f"Expiry days using 5-minute index bars: {int((~E.bars_1m).sum())}.", ""]
    rows = []
    for s in ("vci", "vnd", "dnse"):
        x = idx_load(f"{s}_VN30_1d").drop_duplicates("date", keep="last").set_index("date").close
        j = pd.concat([atc, x], axis=1, join="inner", keys=["a", "b"]).dropna()
        g = (j.a / j.b - 1).abs() * 1e4
        rows.append((f"{s} daily", len(j), f"{(g < 0.5).mean() * 100:.1f}%", round(float(g.max()), 1)))
    L += ["## VN30 14:45 bar vs daily closes (test days)", md(pd.DataFrame(rows, columns=["against", "days", "within 0.5 bp", "largest gap bp"]), False), ""]
    v = idx_load("vci_VN30_1m")
    k = pd.concat(list(ix.values())).set_index("ts").close.to_frame().join(v.set_index("ts").close, rsuffix="_v", how="inner")
    if len(k):
        L += [f"VCI 1-minute index bars in common: {len(k)} from {k.index.min():%Y-%m-%d}; within 0.5 bp on "
              f"{((k.close / k.close_v - 1).abs() < 5e-5).mean() * 100:.2f}%.", ""]
    (OUT / "data_checks.md").write_text("\n".join(L))
    print("\n".join(L))


def charts(main_r, ctrl, T, verdict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, grey = "#2a6fdb", "#8a8f98"
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25, "font.size": 10})
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(main_r.index, main_r, width=18, color=blue)
    ax.plot(main_r.index, main_r.cumsum(), color="black", lw=1.4, label="running sum")
    ax.axhline(0, color="black", lw=.8)
    ax.set_title(f"Expiry-day trades, net bp (verdict: {verdict})")
    ax.set_ylabel("bp")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "chart_trades.png", dpi=150)

    keep = ["MAIN: expiry days", "first half", "second half", "control: non-expiry Thursdays", "cost 2.3 bp", "cost 5.3 bp",
            "exit next open", "exit next close", "executable signal (to 14:30)"]
    r = T.set_index("test").loc[keep]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    pos = np.arange(len(r))[::-1]
    ax.errorbar(r.mean_bp, pos, xerr=[r.mean_bp - r.ci_lo, r.ci_hi - r.mean_bp], fmt="o", color=blue, ecolor=grey, capsize=3)
    ax.axvline(0, color="black", lw=.8)
    ax.set_yticks(pos, keep)
    ax.set_title("Mean net return per trade, bp (block-bootstrap 95% interval)")
    fig.tight_layout()
    fig.savefig(OUT / "chart_robustness.png", dpi=150)


if __name__ == "__main__":
    main()
