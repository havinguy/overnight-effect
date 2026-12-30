"""Edge 2: long-only trend filter on VN-Index. Rules and pass conditions: RULES.md (written first).

    python3 trend_filter.py --fetch   # download data/ from VCI, cut at 2026-11-17
    python3 trend_filter.py           # look-ahead check, verdict, results/
    python3 trend_filter.py --signal  # today's signal from the latest closes (only if the verdict is PASS)
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT / "data", ROOT / "results"
CUTOFF, START = "2026-11-17", "2009-01-01"
BASE = (0.00027, 0.00127)                       # buy, sell
COSTS = {"15.4bp": BASE, "30bp": (0.0015, 0.0015), "40bp": (0.002, 0.002)}


def fetch(symbol, cutoff=CUTOFF):
    import datetime as dt, requests
    head = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Content-Type": "application/json",
            "Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn"}
    r = requests.post("https://trading.vietcap.com.vn/api/chart/OHLCChart/gap-chart", headers=head, timeout=30,
                      json={"timeFrame": "ONE_DAY", "symbols": [symbol], "countBack": 6000,
                            "to": int((dt.datetime.now() + dt.timedelta(days=1)).timestamp())})
    r.raise_for_status()
    d = r.json()[0]
    t = pd.to_datetime(np.array(d["t"], dtype="int64"), unit="s", utc=True).tz_convert("Asia/Ho_Chi_Minh")
    s = pd.Series(d["c"], index=t.tz_localize(None).normalize(), name="close", dtype=float).rename_axis("date")
    return s[:cutoff] if cutoff else s


def load(name):
    return pd.read_csv(DATA / f"{name}.csv", parse_dates=["date"]).set_index("date")["close"]


def month_end(close):
    m = close.index.to_period("M")
    return pd.Series(np.r_[m[1:] != m[:-1], False], index=close.index)


def monthly_signal(close, window=200):
    """1 = in, 0 = out, NaN = not a signal day."""
    avg = close.rolling(window).mean()
    return (close > avg).astype(float).where(month_end(close) & avg.notna())


def ten_month_signal(close):
    ends = close[month_end(close)]
    avg = ends.rolling(10).mean()
    return (ends > avg).astype(float).where(avg.notna()).reindex(close.index)


def band_signal(close, window=200, band=0.02):
    avg = close.rolling(window).mean()
    state, since_buy, out = 0.0, 99, []
    for c, a in zip(close.values, avg.values):
        since_buy += 1
        if not np.isnan(a):
            if state == 0 and c > a * (1 + band):
                state, since_buy = 1.0, 0
            elif state == 1 and c < a * (1 - band) and since_buy >= 2:
                state = 0.0
        out.append(state if not np.isnan(a) else np.nan)
    return pd.Series(out, index=close.index)


def position(signal):
    """Signal at row i is traded at the close of row i+1, so it earns from row i+2."""
    return signal.ffill().shift(2).fillna(0.0)


def net(pos, ret, cost, prev=0.0):
    d = np.diff(np.r_[prev, pos])
    return pos * ret - np.where(d > 0, d, 0) * cost[0] - np.where(d < 0, -d, 0) * cost[1]


def sharpe(x):
    sd = np.std(x, ddof=1)
    return 0.0 if sd == 0 else float(np.mean(x) / sd * np.sqrt(252))


def stats(x):
    eq = np.r_[1.0, np.cumprod(1 + x)]
    h = len(x) // 2
    return {"sharpe": sharpe(x), "sharpe_h1": sharpe(x[:h]), "sharpe_h2": sharpe(x[h:]),
            "worst_fall": float((eq / np.maximum.accumulate(eq) - 1).min()),
            "cagr": float(eq[-1] ** (252 / len(x)) - 1)}


def random_filters(pos, signal, ret, cost, n=1000, seed=0):
    """Month-block filters with the same in/out block counts, run counts and starting state."""
    idx = pos.index
    trade_rows = np.flatnonzero(signal.notna().shift(2, fill_value=False).reindex(idx).values)
    edges = np.unique(np.r_[0, trade_rows, len(idx)])
    size = np.diff(edges)
    state = pos.values[edges[:-1]]
    assert np.array_equal(np.repeat(state, size), pos.values)
    starts = np.r_[0, np.flatnonzero(np.diff(state)) + 1]
    run_state = state[starts]
    total = {s: int((state == s).sum()) for s in (0.0, 1.0)}
    runs = {s: int((run_state == s).sum()) for s in (0.0, 1.0)}
    rng = np.random.default_rng(seed)

    def split(t, k):
        cuts = np.sort(rng.choice(np.arange(1, t), size=k - 1, replace=False)) if k > 1 else []
        return list(np.diff(np.r_[0, cuts, t]).astype(int))

    out = np.empty(n)
    for i in range(n):
        parts = {s: split(total[s], runs[s]) for s in (0.0, 1.0)}
        fake = np.concatenate([np.full(parts[s].pop(), s) for s in run_state])
        out[i] = sharpe(net(np.repeat(fake, size), ret, cost))
    return out


def evaluate(close, signal, start=START, costs=COSTS, rand=True, cash_daily=0.0):
    ret = close.pct_change().loc[start:]
    pos = position(signal).loc[start:]
    hold = np.ones(len(ret))
    rows = {}
    for name, c in costs.items():
        x = net(pos.values, ret.values, c) + (1 - pos.values) * cash_daily
        r = {"filter": stats(x), "hold": stats(net(hold, ret.values, c))}
        r["filter"]["switches"] = int(np.abs(np.diff(pos.values)).sum())
        r["filter"]["time_in_market"] = float(pos.mean())
        if rand:
            rs = random_filters(pos, signal, ret.values, c)
            r["random_p95"] = float(np.percentile(rs, 95))
            r["random_beaten"] = float((rs < r["filter"]["sharpe"]).mean())
        rows[name] = r
    return rows, pos, ret


def conditions(r):
    f, h = r["filter"], r["hold"]
    return {"1_fall_one_third_smaller": abs(f["worst_fall"]) <= 2 / 3 * abs(h["worst_fall"]),
            "2a_sharpe_full": f["sharpe"] > h["sharpe"], "2b_sharpe_h1": f["sharpe_h1"] > h["sharpe_h1"],
            "2c_sharpe_h2": f["sharpe_h2"] > h["sharpe_h2"], "3_return_within_1pt": f["cagr"] >= h["cagr"] - 0.01,
            "4_beats_95pct_random": f["sharpe"] > r["random_p95"]}


def lookahead(close):
    """Cut or scramble the future: positions up to one session after the cut must not move."""
    rng = np.random.default_rng(1)
    full = position(monthly_signal(close))
    ends = np.flatnonzero(month_end(close).values)
    cuts = [int(c) for c in (ends[30], ends[30] + 1, ends[120] - 1, ends[120], 2500, len(close) - 20)]
    for c in cuts:
        short = close.iloc[:c + 1]
        noisy = close.copy()
        noisy.iloc[c + 1:] = noisy.iloc[c] * np.cumprod(1 + rng.normal(0, 0.03, len(close) - c - 1))
        for other in (short, noisy):
            p = position(monthly_signal(other))
            assert p.iloc[:c + 1].equals(full.iloc[:c + 1]), ("LOOK-AHEAD", close.index[c])
    leaky = lambda s: (s.shift(-25) > s.rolling(200).mean()).astype(float).where(month_end(s))   # peeks ahead
    c = cuts[3]
    assert not position(leaky(close.iloc[:c + 1])).equals(position(leaky(close)).iloc[:c + 1]), "test is blind"
    return len(cuts) * 2


def main():
    if "--fetch" in sys.argv:
        DATA.mkdir(exist_ok=True)
        for s in ("VNINDEX", "E1VFVN30"):
            fetch(s).to_csv(DATA / f"{s}.csv")
    if "--signal" in sys.argv:
        v = json.loads((OUT / "verdict.json").read_text())["verdict"]
        if v != "PASS":
            sys.exit(f"Verdict is {v}: no signal is offered.")
        c = fetch("VNINDEX", cutoff=None)
        now = pd.Timestamp.now(tz="Asia/Ho_Chi_Minh").tz_localize(None)
        if c.index[-1] == now.normalize() and now.hour < 16:
            c = c.iloc[:-1]                                   # today's bar is not final
        done = c[c.index.to_period("M") < now.to_period("M")]
        avg = done.rolling(200).mean()
        print(f"signal date {done.index[-1].date()}: close {done.iloc[-1]:.2f}, 200-day average {avg.iloc[-1]:.2f}"
              f" -> {'HOLD' if done.iloc[-1] > avg.iloc[-1] else 'CASH'}")
        return
    OUT.mkdir(exist_ok=True)
    close = load("VNINDEX")
    n_look = lookahead(close)
    sig = monthly_signal(close)
    rows, pos, ret = evaluate(close, sig)
    checks = {k: conditions(rows[k]) for k in ("15.4bp", "40bp")}
    verdict = "PASS" if all(all(v.values()) for v in checks.values()) else "KILL"

    table = []
    def add(name, r):
        for cost, v in r.items():
            for who in ("filter", "hold"):
                table.append({"variant": name, "cost": cost, "who": who, **v[who],
                              "random_p95": v.get("random_p95") if who == "filter" else None})
    add("main", rows)
    only = {"15.4bp": BASE}
    add("a_10_month", evaluate(close, ten_month_signal(close), costs=only, rand=False)[0])
    add("b_daily_2pct_band", evaluate(close, band_signal(close), costs=only, rand=False)[0])
    add("c_100_session", evaluate(close, monthly_signal(close, 100), costs=only, rand=False)[0])
    etf = load("E1VFVN30")
    days = sig.loc[etf.index[0]:].dropna()           # a signal on a day the ETF did not print moves to its next day
    etf_sig = pd.Series(np.nan, index=etf.index)
    etf_sig.iloc[etf.index.searchsorted(days.index)] = days.values
    etf_start = etf.index[etf.index.get_loc(etf_sig.first_valid_index()) + 2]
    add("d_E1VFVN30", evaluate(etf, etf_sig, start=etf_start, costs=only, rand=False)[0])
    add("e_cash_5pct", evaluate(close, sig, costs=only, rand=False, cash_daily=1.05 ** (1 / 252) - 1)[0])
    early_start = close.index[close.index.get_loc(sig.first_valid_index()) + 2]
    pre = close.loc[:"2008-12-31"]
    add("f_pre_2009", evaluate(pre, sig.loc[pre.index], start=early_start, costs=only, rand=False)[0])
    table = pd.DataFrame(table)
    table.to_csv(OUT / "variants.csv", index=False)

    x = {"filter": net(pos.values, ret.values, BASE), "hold": net(np.ones(len(ret)), ret.values, BASE)}
    r = pd.DataFrame(x, index=ret.index)
    for freq, name in (("Y", "returns_by_year"), ("M", "returns_by_month")):
        g = r.groupby(r.index.to_period(freq))
        out = g.apply(lambda d: (1 + d).prod() - 1)
        out["filter_time_in_market"] = pos.groupby(pos.index.to_period(freq)).mean()
        out.to_csv(OUT / f"{name}.csv", index_label="period", float_format="%.6f")
    meta = {"verdict": verdict, "sample": [str(ret.index[0].date()), str(ret.index[-1].date()), len(ret)],
            "half_split": str(ret.index[len(ret) // 2].date()), "lookahead_runs_unchanged": n_look,
            "etf_start": str(etf_start.date()), "early_start": str(early_start.date()),
            "conditions": checks, "main": rows}
    (OUT / "verdict.json").write_text(json.dumps(meta, indent=2, default=bool))
    print(json.dumps(meta, indent=1, default=bool))
    print(table.to_string(index=False, float_format="%.3f"))
    ch = pos[pos.diff().fillna(0) != 0]
    print("changes", len(ch), [str(d.date()) for d in ch.index[:5]], [str(d.date()) for d in ch.index[-5:]])


if __name__ == "__main__":
    main()
