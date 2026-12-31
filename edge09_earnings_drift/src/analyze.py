"""Implements RULES.md. python3 analyze.py -> ../results/{table.csv, verdict.json, by_year.csv, trades.csv}"""
import json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "data", ROOT / "results"
CAP = pd.Timestamp("2026-11-17")
COST, STRESS = 0.00254, 0.0040


def num(x):
    return float(str(x).replace(",", "")) if x not in (None, "") else np.nan


def load_quotes():
    rows = []
    for f in sorted((DATA / "quotes").glob("*.json")):
        d = pd.Timestamp(f.stem)
        if d > CAP:
            continue
        for x in json.loads(f.read_text()):
            s = x["securitySymbol"]
            if len(s) == 3:
                rows.append((d, s, num(x["priorClosePrice"]), num(x["closePrice"]), num(x["mainValue"]),
                             num(x["ceiling"]), num(x["floor"])))
    q = pd.DataFrame(rows, columns=["date", "sym", "ref", "close", "value", "ceil", "floor"])
    w = {c: q.pivot(index="date", columns="sym", values=c).sort_index() for c in ("ref", "close", "value", "ceil", "floor")}
    present = w["close"].notna()
    traded = (w["value"] > 0) & (w["close"] > 0) & (w["ref"] > 0)
    ret = (w["close"] / w["ref"] - 1).where(traded, 0.0).where(present)
    return w, present, traded, ret


def members(value, traded, i):
    """Top 100 by median matched value over the 60 sessions before index i, traded on >= 40."""
    v, t = value.iloc[i - 60:i].fillna(0), traded.iloc[i - 60:i]
    med = v.median()[t.sum() >= 40]
    return set(med[med > 0].nlargest(100).index)


def events(dates, w, traded, syms):
    out = []
    last_px = w["close"].where(traded).ffill()
    for f in sorted((DATA / "fin").glob("*.json")):
        s = f.stem
        if s not in syms:
            continue
        j = json.loads(f.read_text())
        inc = {(int(x["yearReport"]), int(x["lengthReport"])): x for x in j["INCOME_STATEMENT"] if x["lengthReport"] in (1, 2, 3, 4)}
        bs = {(int(x["yearReport"]), int(x["lengthReport"])): x for x in j["BALANCE_SHEET"] if x["lengthReport"] in (1, 2, 3, 4)}
        np_ = lambda x: x["isa22"] if x.get("isa22") else x.get("isa20")
        for (y, q), x in inc.items():
            p, b = inc.get((y - 1, q)), bs.get((y, q - 1) if q > 1 else (y - 1, 4))
            if p is None or b is None or not b.get("bsa80") or np_(x) is None or np_(p) is None:
                continue
            end = pd.Timestamp(year=y, month=3 * q, day=1) + pd.offsets.MonthEnd(0)
            pub = pd.Timestamp(x["publicDate"][:10]) if x.get("publicDate") else None
            ok = pub is not None and end < pub <= end + pd.Timedelta(days=150)
            D = pub if ok else end + pd.Timedelta(days=90 if q == 4 else 45)
            i = dates.searchsorted(D)                      # first session on or after D
            if D > CAP or i < 60:
                continue
            px = last_px[s].iloc[i - 1]
            mcap = b["bsa80"] / 10000 * px * 1000
            if not mcap > 0:
                continue
            out.append(dict(sym=s, year=y, q=q, D=D, fallback=not ok, i=i, sur=(np_(x) - np_(p)) / mcap))
    return pd.DataFrame(out).sort_values(["D", "sym"]).reset_index(drop=True)


def select(E):
    """Top / bottom fifth against the previous 100 universe reports known strictly before D."""
    top, bot = [], []
    D, s = E.D.to_numpy(), E.sur.to_numpy()
    for k in range(len(E)):
        n = np.searchsorted(D, D[k], side="left")
        if n < 100:
            top.append(False); bot.append(False); continue
        ref = s[n - 100:n]
        top.append(s[k] >= np.quantile(ref, 0.8)); bot.append(s[k] <= np.quantile(ref, 0.2))
    return np.array(top), np.array(bot)


def trade(e, hold, dates, w, present, traded, ret, bench):
    s, n = e.sym, len(dates)
    start = dates.searchsorted(e.D, side="right")          # first session after D
    c, ceil, floor = w["close"][s].to_numpy(), w["ceil"][s].to_numpy(), w["floor"][s].to_numpy()
    tr, pr = traded[s].to_numpy(), present[s].to_numpy()
    for i in range(start, min(start + 5, n)):
        if tr[i] and c[i] < ceil[i] - 1e-9:
            break
    else:
        return None
    j = i + hold
    if j >= n:
        return None
    while j < n and pr[j] and not (tr[j] and c[j] > floor[j] + 1e-9):
        j += 1
    if j >= n:
        return None
    if not pr[j]:                                          # left HOSE: sold at its last close
        j = i + int(np.flatnonzero(pr[i:j])[-1])
    r = np.prod(1 + np.nan_to_num(ret[s].to_numpy()[i + 1:j + 1])) - 1
    b = np.prod(1 + bench[i + 1:j + 1]) - 1
    return dict(sym=s, D=e.D, entry=dates[i], exit=dates[j], ret=r, bench=b, fallback=e.fallback)


def cluster_t(x, g):
    e = x - x.mean()
    s = pd.Series(e).groupby(np.asarray(g)).sum()
    G = len(s)
    return x.mean() / np.sqrt((s ** 2).sum() * G / (G - 1)) * len(x)


def stats(T, label, cost=COST):
    x = (T.ret - cost - T.bench).to_numpy()
    q = T.entry.dt.to_period("Q").astype(str)
    mid = T.entry.median()
    trim = x[x <= np.quantile(x, 0.95)]
    return dict(test=label, trades=len(x), quarters=q.nunique(), net_excess_pct=x.mean() * 100, t=cluster_t(x, q),
                first_half_pct=x[(T.entry <= mid).to_numpy()].mean() * 100, second_half_pct=x[(T.entry > mid).to_numpy()].mean() * 100,
                without_best5_pct=trim.mean() * 100, median_pct=np.median(x) * 100, win_share=(x > 0).mean())


def main():
    OUT.mkdir(exist_ok=True)
    w, present, traded, ret = load_quotes()
    dates = w["close"].index
    bench, mem = np.zeros(len(dates)), {}
    month = None
    R = ret.to_numpy()
    cols = {s: k for k, s in enumerate(ret.columns)}
    for i, d in enumerate(dates):
        if i < 60:
            continue
        if (d.year, d.month) != month:
            month = (d.year, d.month)
            cur = [cols[s] for s in members(w["value"], traded, i)]
        bench[i] = np.nanmean(R[i, cur])
    E = events(dates, w, traded, set(ret.columns))
    cache = {}
    for i in E.i.unique():
        cache[i] = members(w["value"], traded, i)
    E = E[[s in cache[i] for s, i in zip(E.sym, E.i)]].reset_index(drop=True)
    top, bot = select(E)

    def run(mask, hold):
        rows = [trade(e, hold, dates, w, present, traded, ret, bench) for e in E[mask].itertuples()]
        return pd.DataFrame([r for r in rows if r])

    T = run(top, 40)
    rows = [stats(T, "top fifth, 40 sessions, 25.4 bp (the test)"), stats(T, "top fifth, 40 sessions, 40 bp", STRESS),
            stats(run(top, 20), "info: 20 sessions"), stats(run(top, 60), "info: 60 sessions"),
            stats(run(bot, 40), "info: bottom fifth, 40 sessions"), stats(run(np.ones(len(E), bool), 40), "info: every report, 40 sessions")]
    a, s = rows[0], rows[1]
    checks = {"1 net>0 and t>=2": a["net_excess_pct"] > 0 and a["t"] >= 2,
              "2 both halves>0": a["first_half_pct"] > 0 and a["second_half_pct"] > 0,
              "3 >0 at 40bp": s["net_excess_pct"] > 0, "4 >0 without best 5%": a["without_best5_pct"] > 0}
    checks = {k: bool(v) for k, v in checks.items()}
    info = dict(verdict="PASS" if all(checks.values()) else "KILL", checks=checks, events_in_universe=len(E),
                first_entry=str(T.entry.min().date()), last_entry=str(T.entry.max().date()),
                share_deadline_fallback=float(E.fallback.mean()), sessions=len(dates),
                median_days_report_to_quarter_end=float((E.D - (pd.to_datetime(dict(year=E.year, month=E.q * 3, day=1)) + pd.offsets.MonthEnd(0))).dt.days.median()))
    pd.DataFrame(rows).round(3).to_csv(OUT / "table.csv", index=False)
    (OUT / "verdict.json").write_text(json.dumps(info, indent=1))
    T.assign(x=T.ret - COST - T.bench).groupby(T.entry.dt.year).x.agg(["size", "mean"]).round(4).to_csv(OUT / "by_year.csv")
    T[["sym", "D", "entry", "exit", "fallback"]].to_csv(OUT / "trades.csv", index=False)   # no prices
    print(json.dumps(info, indent=1)); print(pd.DataFrame(rows).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
