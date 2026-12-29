"""Jump-model regime filter on VN-Index. Rules: RULES.md (settings read from its JSON block).

    pip install jumpmodels==0.1.1 numpy pandas scikit-learn matplotlib
    python3 regime_filter.py            # tests, verdict, tables, charts in results/
    python3 regime_filter.py --fetch    # re-download VCI files (VN30F2M etc.) into data/ first
"""
import hashlib, json, re, sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from jumpmodels.jump import JumpModel

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT / "data", ROOT / "results"
RULES_TEXT = (ROOT / "RULES.md").read_text()
R = json.loads(re.search(r"```json\n(.*?)```", RULES_TEXT, re.S).group(1))
ANN = R["annualisation"]


# ---------------------------------------------------------------- data
def read(name):
    return pd.read_csv(DATA / f"{name}.csv", parse_dates=["date"]).set_index("date").sort_index()


def futures_returns(days):
    """Front-month close-to-close returns, never across a contract switch."""
    f = pd.concat([read("level_c_equity_curves")[["close"]],
                   read("futures_roll_gap_inserted_rows")[["close"]]]).sort_index()["close"]
    assert not f.index.duplicated().any()
    f2 = read("VN30F2M_vci")["close"]
    ret = f.pct_change()
    rolls = []
    for m in pd.period_range(f.index[0], days[-1], freq="M"):
        first = m.to_timestamp()
        third = first + pd.Timedelta(days=(3 - first.weekday()) % 7 + 14)
        if third < f.index[0] or third >= days[-1]:
            continue
        expiry = days[days <= third][-1]
        after = days[days > expiry][0]
        ret.loc[after] = f.loc[after] / f2.loc[expiry] - 1      # KeyError = missing data, fail loudly
        rolls.append((expiry, after))
    return ret.iloc[1:], rolls


# ---------------------------------------------------------------- model
def features(ret):
    """Uses returns up to and including day t only (pandas ewm is causal)."""
    hd = R["features"]["dd_halflife"]
    dd = lambda h: np.sqrt((np.minimum(ret, 0.0) ** 2).ewm(halflife=h).mean())
    x = {"dd": dd(hd)}
    for h in R["features"]["sortino_halflives"]:
        x[f"sortino{h}"] = ret.ewm(halflife=h).mean() / dd(h)
    x = pd.DataFrame(x).iloc[R["features"]["warmup_returns"]:]
    assert np.isfinite(x.values).all()
    return x


def refit_positions(dates):
    first = R["train_days"]
    month_start = np.r_[False, dates.month[1:] != dates.month[:-1]]
    later = [i for i in range(first + 1, len(dates)) if month_start[i] and dates.month[i] in R["refit_months"]]
    return [first] + later


def decode_last(z, centers, lam):
    """z: (n_days, lookback, n_features). Last state of the best path in each window."""
    loss = 0.5 * ((z[:, :, None, :] - centers[None, None]) ** 2).sum(-1)
    loss = np.where(np.isnan(loss), np.inf, loss)
    v = loss[:, 0]
    for k in range(1, loss.shape[1]):
        v = loss[:, k] + np.minimum(v, v[:, ::-1] + lam)
    return v.argmin(1)


def online_states(ret, leaky=False, check=False):
    """Walk-forward online state for every penalty. 0 = bull, 1 = bear, NaN = no model yet.
    leaky=True scales features with the whole sample: used only to show the look-ahead test can fail."""
    x = features(ret)
    r = ret.loc[x.index]
    L, W = R["online_lookback_days"], R["train_days"]
    starts = refit_positions(x.index)
    out = {lam: np.full(len(x), np.nan) for lam in R["penalty_grid"]}
    for a, b in zip(starts, starts[1:] + [len(x)]):
        if a >= len(x):
            break
        train = x.iloc[a - W:a]                                   # ends the previous day
        ref = x if leaky else train
        mu, sd = ref.mean().values, ref.std(ddof=0).values
        z = (x.values - mu) / sd
        windows = np.stack([z[t - L + 1:t + 1] for t in range(a, b)])
        for lam in R["penalty_grid"]:
            jm = JumpModel(n_components=R["n_states"], jump_penalty=float(lam),
                           n_init=R["n_init"], random_state=R["seed"])
            jm.fit((train - mu) / sd, r.iloc[a - W:a], sort_by="cumret")
            out[lam][a:b] = decode_last(windows, jm.centers_, lam)
            if check:                                             # own decoder == package decoder
                for k in (0, (b - a) // 2, b - a - 1):
                    ref_state = jm.predict_online(pd.DataFrame(windows[k], columns=x.columns)).iloc[-1]
                    assert ref_state == out[lam][a + k], ("decoder mismatch", lam, a, k)
    return pd.DataFrame(out, index=x.index).reindex(ret.index)


def positions_from_signal(signal, delay):
    """signal: 1 = in market, known at close t. Held over close(t+delay) -> close(t+delay+1)."""
    return signal.shift(1 + delay)


def net_returns(pos, ret, one_way_cost, prev=0.0):
    turn = np.abs(np.diff(np.r_[prev, pos]))
    return pos * ret - one_way_cost * turn


def sharpe(x):
    sd = np.std(x, ddof=1)
    return 0.0 if sd == 0 else float(np.mean(x) / sd * np.sqrt(ANN))


def select_signal(states, ret, delay, cost_rt_bp):
    """Monthly penalty choice on the trailing validation window. Returns (bull signal, chosen penalties)."""
    n, V = len(ret), R["validation_days"]
    first_state = int(np.argmax(states.notna().all(axis=1).values))
    need = first_state + V + 1 + max([R["delay_days"]] + R["delay_variants"])   # same start for all variants
    dates = ret.index
    month_starts = [i for i in range(1, n) if dates[i].month != dates[i - 1].month]
    signal = pd.Series(np.nan, index=dates)
    chosen = {}
    pos = {lam: positions_from_signal(1 - states[lam], delay).values for lam in states}
    rv = ret.values
    for k, f in enumerate(month_starts):
        if f < need:
            continue
        g = month_starts[k + 1] if k + 1 < len(month_starts) else n
        scores = {}
        for lam in states:
            p = pos[lam][f - V:f]
            assert not np.isnan(p).any()
            scores[lam] = sharpe(net_returns(p, rv[f - V:f], cost_rt_bp / 2e4, prev=pos[lam][f - V - 1]
                                             if not np.isnan(pos[lam][f - V - 1]) else p[0]))
        best = max(sorted(scores, reverse=True), key=lambda l: scores[l])     # ties -> largest penalty
        chosen[dates[f]] = best
        signal.iloc[f:g] = 1 - states[best].iloc[f:g].values
    return signal, pd.Series(chosen)


# ---------------------------------------------------------------- measures
def max_dd(x):
    eq = np.r_[1.0, np.cumprod(1 + np.asarray(x))]
    return float((eq / np.maximum.accumulate(eq) - 1).min())


def stats(x, pos=None):
    x = np.asarray(x)
    d = {"sharpe": sharpe(x), "max_dd": max_dd(x), "cagr": float(np.prod(1 + x) ** (ANN / len(x)) - 1),
         "vol": float(np.std(x, ddof=1) * np.sqrt(ANN)), "total_return": float(np.prod(1 + x) - 1)}
    half = len(x) // 2
    d["max_dd_h1"], d["max_dd_h2"] = max_dd(x[:half]), max_dd(x[half:])
    if pos is not None:
        p = np.asarray(pos)
        d["switches"] = int(np.abs(np.diff(p)).sum())
        d["round_trips"] = int((np.diff(p) == -1).sum())
        d["time_in_cash"] = float(1 - p.mean())
    return d


def block_bootstrap(a, b, block, reps, seed):
    rng = np.random.default_rng(seed)
    n = len(a)
    diffs = np.empty(reps)
    for i in range(reps):
        s = rng.integers(0, n, size=int(np.ceil(n / block)))
        idx = ((s[:, None] + np.arange(block)) % n).ravel()[:n]
        diffs[i] = sharpe(a[idx]) - sharpe(b[idx])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"block_days": block, "sharpe_diff": sharpe(a) - sharpe(b), "ci_2.5": float(lo),
            "ci_97.5": float(hi), "share_below_zero": float((diffs <= 0).mean())}


def fut_net(pos, fret, rolls):
    """pos, fret indexed by the same days. Roll cost when the position is carried from expiry into R."""
    c = R["fut_cost_round_trip_bp"] / 1e4
    x = net_returns(pos.values, fret.values, c / 2)
    prev = pos.shift(1)
    for _, after in rolls:
        if after in pos.index and pos[after] == 1 and prev[after] == 1:
            x[pos.index.get_loc(after)] -= c
    return x


# ---------------------------------------------------------------- look-ahead tests
def lookahead_tests(ret, states, signal):
    """Cut or scramble the future; everything known up to the cut must not move."""
    rng = np.random.default_rng(1)
    first = signal.first_valid_index()
    i0 = ret.index.get_loc(first)
    cuts = [i0 + 1, i0 + 250, (i0 + len(ret)) // 2, len(ret) - 400, len(ret) - 30]
    refit = features(ret).index[refit_positions(features(ret).index)[-3]]
    cuts += [ret.index.get_loc(refit) - 1, ret.index.get_loc(refit)]       # both sides of a refit
    rows = []
    for c in cuts:
        T = ret.index[c]
        for kind in ("truncate", "scramble"):
            r2 = ret.iloc[:c + 1].copy()
            if kind == "scramble":
                noise = pd.Series(rng.normal(0, 0.05, len(ret) - c - 1), index=ret.index[c + 1:])
                r2 = pd.concat([r2, noise])
            s2 = online_states(r2)
            sig2, _ = select_signal(s2, r2, R["delay_days"], R["cost_round_trip_bp"])
            same_states = states.loc[:T].equals(s2.loc[:T])
            same_signal = signal.loc[:T].equals(sig2.loc[:T])
            rows.append({"cut": T.date(), "test": kind, "states_unchanged": same_states,
                         "signal_unchanged": same_signal})
            assert same_states and same_signal, ("LOOK-AHEAD", T, kind)
    c = cuts[2]                                                             # negative control
    full, cut = online_states(ret, leaky=True), online_states(ret.iloc[:c + 1], leaky=True)
    n_diff = int((full.iloc[:c + 1].fillna(-1) != cut.fillna(-1)).values.sum())
    rows.append({"cut": ret.index[c].date(), "test": "negative control (leaky scaling)",
                 "states_unchanged": n_diff == 0, "signal_unchanged": None})
    assert n_diff > 0, "the test cannot detect a known leak"
    return pd.DataFrame(rows), n_diff


# ---------------------------------------------------------------- run
def fetch():
    import requests, datetime as dt
    head = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Content-Type": "application/json",
            "Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn"}
    for sym in ("VNINDEX", "VN30F1M", "VN30F2M"):
        j = requests.post("https://trading.vietcap.com.vn/api/chart/OHLCChart/gap-chart", headers=head, timeout=30,
                          json={"timeFrame": "ONE_DAY", "symbols": [sym], "countBack": 5000,
                                "to": int((dt.datetime.now() + dt.timedelta(days=1)).timestamp())})
        j.raise_for_status()
        d = j.json()[0]
        t = pd.to_datetime(np.array(d["t"], dtype="int64"), unit="s", utc=True).tz_convert("Asia/Ho_Chi_Minh")
        pd.DataFrame({"date": t.tz_localize(None).normalize(), "open": d["o"], "high": d["h"], "low": d["l"],
                      "close": d["c"], "volume": d["v"]}).to_csv(DATA / f"{sym}_vci.csv", index=False)


def main():
    OUT.mkdir(exist_ok=True)
    if "--fetch" in sys.argv:
        fetch()
    close = read("VNINDEX_decomposed")["close"]
    ret = close.pct_change().dropna()
    d, cost, fut_c = R["delay_days"], R["cost_round_trip_bp"], R["fut_cost_round_trip_bp"]

    states = online_states(ret, check=True)
    signal, chosen = select_signal(states, ret, d, cost)
    pos_all = positions_from_signal(signal, d)
    days = ret.index[ret.index >= pos_all.first_valid_index()]
    y = ret.loc[days]
    ma = (close > close.rolling(R["ma_window"]).mean()).astype(float).where(close.rolling(R["ma_window"]).count() == R["ma_window"])

    look, leak_n = lookahead_tests(ret, states, signal)
    look.to_csv(OUT / "lookahead_tests.csv", index=False)
    assert np.array_equal(pos_all.loc[days].values, signal.shift(2).loc[days].values)

    log = []
    def record(name, pos, one_way_bp, note=""):
        x = net_returns(pos.values, y.values, one_way_bp / 1e4)
        log.append({"variant": name, "market": "VNINDEX", "delay": note, "cost_rt_bp": 2 * one_way_bp,
                    **stats(x, pos.values)})
        return x

    P = {"jump_model": pos_all.loc[days], "buy_hold": pd.Series(1.0, index=days),
         "ma200": positions_from_signal(ma, d).loc[days]}
    assert all(p.notna().all() for p in P.values())
    X = {k: record(f"base:{k}", p, cost / 2, d) for k, p in P.items()}

    # VN30F1M
    fret, rolls = futures_returns(close.index)
    fy = fret.reindex(days).fillna(0.0)
    assert fret.index[0] <= days[0]
    FX = {k: fut_net(p, fy, rolls) for k, p in P.items()}
    for k in FX:
        log.append({"variant": f"base:{k}", "market": "VN30F1M", "delay": d, "cost_rt_bp": fut_c,
                    **stats(FX[k], P[k].values)})

    # delays (penalty reselected with that delay), costs, fixed penalties
    for dv in R["delay_variants"]:
        s2, _ = select_signal(states, ret, dv, cost)
        p = positions_from_signal(s2, dv).loc[days].fillna(0.0)
        record(f"delay{dv}:jump_model", p, cost / 2, dv)
        record(f"delay{dv}:ma200", positions_from_signal(ma, dv).loc[days], cost / 2, dv)
        log.append({"variant": f"delay{dv}:jump_model", "market": "VN30F1M", "delay": dv,
                    "cost_rt_bp": fut_c, **stats(fut_net(p, fy, rolls), p.values)})
    for c in R["cost_variants_bp"]:
        for k, p in P.items():
            record(f"cost{c}:{k}", p, c / 2, d)
    for lam in R["penalty_grid"]:
        p = positions_from_signal(1 - states[lam], d).loc[days]
        record(f"fixed_penalty_{lam}", p, cost / 2, d)
        log.append({"variant": f"fixed_penalty_{lam}", "market": "VN30F1M", "delay": d, "cost_rt_bp": fut_c,
                    **stats(fut_net(p, fy, rolls), p.values)})
    # VN-Index signal on the VN30 index
    v30 = read("VN30_decomposed")["close"].pct_change().dropna()
    common = days.intersection(v30.index)
    for k, p in P.items():
        q = p.loc[common]
        log.append({"variant": f"vn30_index:{k}", "market": "VN30", "delay": d, "cost_rt_bp": cost,
                    **stats(net_returns(q.values, v30.loc[common].values, cost / 2e4), q.values)})
    log = pd.DataFrame(log)
    log.to_csv(OUT / "variant_log.csv", index=False)

    boot = pd.DataFrame([{"vs": k, **block_bootstrap(X["jump_model"], X[k], b, R["bootstrap"]["reps"],
                                                      R["bootstrap"]["seed"])}
                         for k in ("buy_hold", "ma200") for b in R["bootstrap"]["block_days"]])
    boot.to_csv(OUT / "bootstrap.csv", index=False)

    yr = []
    for year in sorted(set(days.year)):
        m = days.year == year
        row = {"year": year, "days": int(m.sum())}
        for k in X:
            row[f"{k}_return"] = float(np.prod(1 + X[k][m]) - 1)
            row[f"{k}_max_dd"] = max_dd(X[k][m])
            row[f"fut_{k}_return"] = float(np.prod(1 + FX[k][m]) - 1)
        row["jm_time_in_cash"] = float(1 - P["jump_model"].values[m].mean())
        yr.append(row)
    pd.DataFrame(yr).to_csv(OUT / "by_year.csv", index=False)

    s, b = stats(X["jump_model"]), stats(X["buy_hold"])
    fs, fb = stats(FX["jump_model"]), stats(FX["buy_hold"])
    checks = {
        "1_sharpe_above_buy_hold": {"strategy": s["sharpe"], "benchmark": b["sharpe"], "pass": s["sharpe"] > b["sharpe"]},
        "2_drawdown_25pct_smaller": {"strategy": s["max_dd"], "benchmark": b["max_dd"],
                                     "reduction": 1 - s["max_dd"] / b["max_dd"],
                                     "pass": abs(s["max_dd"]) <= 0.75 * abs(b["max_dd"])},
        "3a_smaller_drawdown_first_half": {"strategy": s["max_dd_h1"], "benchmark": b["max_dd_h1"],
                                           "pass": abs(s["max_dd_h1"]) < abs(b["max_dd_h1"])},
        "3b_smaller_drawdown_second_half": {"strategy": s["max_dd_h2"], "benchmark": b["max_dd_h2"],
                                            "pass": abs(s["max_dd_h2"]) < abs(b["max_dd_h2"])},
        "4a_futures_smaller_drawdown": {"strategy": fs["max_dd"], "benchmark": fb["max_dd"],
                                        "pass": abs(fs["max_dd"]) < abs(fb["max_dd"])},
        "4b_futures_sharpe_not_lower": {"strategy": fs["sharpe"], "benchmark": fb["sharpe"],
                                        "pass": fs["sharpe"] >= fb["sharpe"]},
    }
    verdict = "PASS" if all(c["pass"] for c in checks.values()) else "KILL"
    summary = {"verdict": verdict, "rules_sha256": hashlib.sha256(RULES_TEXT.encode()).hexdigest(),
               "test_start": str(days[0].date()), "test_end": str(days[-1].date()), "test_days": len(days),
               "half_split": str(days[len(days) // 2].date()), "checks": checks,
               "negative_control_states_changed": leak_n}
    (OUT / "verdict.json").write_text(json.dumps(summary, indent=2, default=bool))

    pd.DataFrame({"signal_bull": signal, "position": pos_all, "penalty": chosen.reindex(ret.index).ffill()}
                 ).dropna(subset=["signal_bull"]).to_csv(OUT / "daily_signal.csv", index_label="date")
    chosen.to_csv(OUT / "penalty_choices.csv", index_label="month_start", header=["penalty"])
    charts(days, X, FX, P, chosen)

    cols = ["variant", "market", "sharpe", "max_dd", "cagr", "switches", "time_in_cash"]
    print(json.dumps(summary, indent=2, default=bool))
    print(log[cols + ["max_dd_h1", "max_dd_h2", "round_trips", "vol"]].to_string(index=False, float_format="%.3f"))
    print(boot.to_string(index=False, float_format="%.3f"))
    print(pd.DataFrame(yr).to_string(index=False, float_format="%.3f"))
    print(look.to_string(index=False))
    print(chosen.value_counts().sort_index())


def charts(days, X, FX, P, chosen):
    names = {"jump_model": ("Jump model", "#0072B2"), "buy_hold": ("Buy and hold", "#555555"),
             "ma200": ("200-day average", "#E69F00")}
    for tag, data, title in (("vnindex", X, "VN-Index, 40 bp round trip"), ("vn30f", FX, "VN30F1M, 3.3 bp + rolls")):
        fig, ax = plt.subplots(2, 1, figsize=(11, 7), sharex=True, height_ratios=[2, 1])
        for k, (label, colour) in names.items():
            eq = np.cumprod(1 + data[k])
            peak = np.maximum.accumulate(np.r_[1, eq])[1:]
            ax[0].plot(days, eq, color=colour, label=label, lw=1.4)
            ax[1].plot(days, eq / peak - 1, color=colour, lw=1.1)
        for a in ax:
            a.fill_between(days, 0, 1, where=P["jump_model"].values == 0, color="#D55E00", alpha=0.12,
                           transform=a.get_xaxis_transform(), label="Model in cash")
            a.grid(alpha=0.25)
        ax[0].legend(frameon=False)
        ax[0].set_title(f"{title}: growth of 1, out of sample, after costs")
        ax[1].set_title("Drawdown")
        ax[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, 0))
        fig.tight_layout()
        fig.savefig(OUT / f"equity_{tag}.png", dpi=130)
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(11, 3))
    ax.step(chosen.index, chosen.values, where="post", color="#0072B2")
    ax.set_title("Jump penalty chosen each month")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "penalty_path.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    main()
