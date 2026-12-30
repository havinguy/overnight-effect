"""Edge 3, VN30F carry vs E1VFVN30. Rules: RULES.md. Run: python3 carry.py  (add --fetch to download)."""
import json, sys, time, urllib.request, hashlib
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.api as sm

H = Path(__file__).resolve().parent; D, OUT, REPO = H / "data", H / "out", H.parent / "results"
CUT, BAD = pd.Timestamp("2026-11-17"), pd.Timestamp("2020-05-21")
SYMS = ["VN30F1M", "VN30F2M", "VN30", "E1VFVN30"]

def fetch():
    D.mkdir(exist_ok=True)
    for s in SYMS:
        u = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={s}&from=1400000000&to={int(time.time())}"
        (D / f"vnd_{s}.json").write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client"}), timeout=60).read())

def load():
    def vnd(s):
        j = json.loads((D / f"vnd_{s}.json").read_text())
        return pd.Series(j["c"], index=pd.to_datetime(j["t"], unit="s").normalize(), name=s, dtype=float)
    f1 = pd.concat([pd.read_csv(REPO / f, parse_dates=["date"])[["date", "close"]] for f in
                    ("level_c_equity_curves.csv", "futures_roll_gap_inserted_rows.csv")]).set_index("date").close.sort_index()
    x = pd.concat([f1.rename("F1"), vnd("VN30F2M").rename("F2"), vnd("VN30").rename("I"), vnd("E1VFVN30").rename("E")], axis=1, sort=True)
    return x.sort_index().dropna()[:CUT]

def roll_dates(days, lag):
    """lag = sessions before expiry day (main 1; 0 = at expiry; 6 = five sessions earlier than main)."""
    out = []
    for m in pd.period_range(days[0], days[-1], freq="M"):
        third = pd.date_range(m.start_time, m.end_time.normalize(), freq="W-THU")[2]
        if third > days[-1]:                                # expiry after the data ends: roll date unknown
            continue
        i = days.searchsorted(third, "right") - 1 - lag
        if i >= 0:
            out.append(days[i])
    return pd.DatetimeIndex(out)

def periods(x, lag=1, fut_mult=1.0, deposit=False, bench="E"):
    R = roll_dates(x.index, lag)
    if lag == 0:                                            # bad bar is never a price
        R = pd.DatetimeIndex([x.index[x.index.get_loc(d) - 1] if d == BAD else d for d in R])
    a, b = x.loc[R[:-1]], x.loc[R[1:]]
    p = pd.DataFrame(index=pd.DatetimeIndex(R[1:], name="end"))
    p["start"] = R[:-1]
    p["fut_entry"], p["fut_exit"] = a.F2.values, b.F1.values
    p["fut_price"] = p.fut_exit / p.fut_entry - 1
    p["index_ret"] = b.I.values / a.I.values - 1
    p["etf_price"] = b.E.values / a.E.values - 1
    p["fut_cost"] = fut_mult * (3.2e-4 + 1.0 / p.fut_entry)          # 100,000 / (price x 100,000)
    p["fut_ret"] = p.fut_price - p.fut_cost + (0.8 * 0.05 * (p.index - p.start).dt.days / 365 if deposit else 0)
    etf_cost = np.zeros(len(p))
    if bench == "E":
        etf_cost[0] += 0.00027; etf_cost[-1] += 0.00027 + 0.001
    p["etf_cost"] = etf_cost
    p["bench_ret"] = (p.etf_price if bench == "E" else p.index_ret) - p.etf_cost
    p["gain"] = p.fut_ret - p.bench_ret
    return p

def nw(g):
    m = sm.OLS(np.asarray(g), np.ones(len(g))).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    return float(m.params[0]) * 1e4, float(m.tvalues[0])

def row(label, p):
    mean, t = nw(p.gain); h = len(p) // 2
    return dict(case=label, periods=len(p), gain_bp_month=mean, t=t, first_half_bp=p.gain[:h].mean() * 1e4,
                second_half_bp=p.gain[h:].mean() * 1e4, without_best5_bp=p.gain.sort_values()[:-5].mean() * 1e4)

def md(df):
    f = lambda v: f"{v:.2f}" if isinstance(v, float) else str(v)
    return "\n".join(["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)] +
                     ["| " + " | ".join(map(f, r)) + " |" for r in df.itertuples(index=False)]) + "\n"

def main():
    assert hashlib.sha256((H / "RULES.md").read_bytes()).hexdigest() == (OUT / "RULES.sha256").read_text().split()[0]
    x = load(); p = periods(x)
    # data checks: the far contract on R must be the contract that is front month after expiry
    R = roll_dates(x.index, 1); jumps = []
    for d in R:
        i = x.index.get_loc(d)
        if i + 2 < len(x):   # F2 on R -> F1 two sessions later (first day the new contract is front)
            jumps.append(dict(roll=d.date(), f2_to_new_f1=x.F1.iloc[i + 2] / x.F2.iloc[i] - 1,
                              old_f1_instead=x.F1.iloc[i + 2] / x.F1.iloc[i] - 1, index=x.I.iloc[i + 2] / x.I.iloc[i] - 1,
                              expiry_basis=x.F1.iloc[i + 1] / x.I.iloc[i + 1] - 1))
    j = pd.DataFrame(jumps); j.to_csv(OUT / "roll_checks.csv", index=False)
    main_ = row("main", p)
    dbl = periods(x, fut_mult=2)
    ok = dict(t_at_least_2=bool(main_["t"] >= 2 and main_["gain_bp_month"] > 0),
              both_halves=bool(main_["first_half_bp"] > 0 and main_["second_half_bp"] > 0),
              double_costs=bool(dbl.gain.mean() > 0), without_best5=bool(main_["without_best5_bp"] > 0))
    verdict = "PASS" if all(ok.values()) else "KILL"
    cases = pd.DataFrame([main_, row("double futures costs", dbl), row("info: idle cash earns 5%", periods(x, deposit=True)),
                          row("info: roll at expiry", periods(x, lag=0)), row("info: roll 5 sessions earlier", periods(x, lag=6)),
                          row("info: vs price index", periods(x, bench="I"))])
    days = (p.index - p.start).dt.days
    fee = 0.008 * days / 365
    split = {"discount earned (future - index)": p.fut_price - p.index_ret,
             "less dividends and tracking (ETF - index + fee)": -(p.etf_price - p.index_ret + fee),
             "plus fund fee avoided (0.8%/yr, assumed)": fee,
             "less futures trading cost": -3.2e-4 + 0 * p.gain,
             "less margin fee": -(p.fut_cost - 3.2e-4),
             "plus ETF costs avoided": p.etf_cost}
    assert np.allclose(sum(split.values()), p.gain)
    sp = pd.DataFrame([dict(part=k, bp_month=v.mean() * 1e4, pct_year=v.mean() * 12 * 100) for k, v in split.items()] +
                      [dict(part="Gain", bp_month=p.gain.mean() * 1e4, pct_year=p.gain.mean() * 12 * 100)])
    years = pd.DataFrame([dict(year=str(y), periods=len(g), futures_pct=((1 + g.fut_ret).prod() - 1) * 100,
                               etf_pct=((1 + g.bench_ret).prod() - 1) * 100, gain_bp_month=g.gain.mean() * 1e4)
                          for y, g in p.groupby(p.index.year)])
    total = dict(futures=float((1 + p.fut_ret).prod()), etf=float((1 + p.bench_ret).prod()), index=float((1 + p.index_ret).prod()))
    # account size and margin (assumed 18.5% broker margin requirement)
    price, m = float(x.F1.iloc[-1]), 0.185
    N = price * 1e5
    path = []                                               # worst close-to-entry fall inside each period
    for s, e, ent in zip(p.start, p.index, p.fut_entry):
        i, j_ = x.index.get_loc(s), x.index.get_loc(e)
        seg = pd.concat([x.F2.iloc[i:i + 2], x.F1.iloc[i + 2:j_ + 1]])   # on expiry day the held contract is still F2
        path.append(min(0.0, seg.min() / ent - 1))
    path = -np.array(path)
    acct = pd.DataFrame([dict(account_m_vnd=A, contract_m_vnd=N / 1e6, leverage=N / (A * 1e6), borrowed_m_vnd=(N - A * 1e6) / 1e6,
                              fall_to_margin_call_pct=(A * 1e6 - m * N) / (N * (1 - m)) * 100,
                              periods_with_that_fall=int((path >= (A * 1e6 - m * N) / (N * (1 - m))).sum()),
                              fall_to_lose_all_pct=A * 1e6 / N * 100) for A in (40, 50)])
    p.reset_index()[["start", "end", "fut_ret", "bench_ret", "gain", "fut_price", "index_ret", "etf_price", "fut_cost", "etf_cost"]].to_csv(OUT / "period_returns.csv", index=False, float_format="%.6f")
    cases.to_csv(OUT / "cases.csv", index=False)
    text = (f"VERDICT {verdict} {ok}\nfirst roll {p.start.iloc[0].date()} last {p.index[-1].date()} price {price}\n\n## Cases\n{md(cases)}\n## Split\n{md(sp)}"
            f"\n## Years\n{md(years)}\n## Account\n{md(acct)}\nTotal growth of 1: {total}\nWorst period: futures {p.fut_ret.min():.4f}, ETF {p.bench_ret.min():.4f}; "
            f"worst intra-period fall {path.max():.4f}; max drawdown (month-end) futures {((1+p.fut_ret).cumprod()/(1+p.fut_ret).cumprod().cummax()-1).min():.4f}, ETF {((1+p.bench_ret).cumprod()/(1+p.bench_ret).cumprod().cummax()-1).min():.4f}\n"
            f"Roll check: mean |F2(R)->new F1 - index| {np.abs(j.f2_to_new_f1-j['index']).mean():.4f}, using old F1 {np.abs(j.old_f1_instead-j['index']).mean():.4f}; "
            f"expiry-day basis median |{j.expiry_basis.abs().median():.4f}| max {j.expiry_basis.abs().max():.4f}\n")
    (OUT / "tables.md").write_text(text); print(text)

if __name__ == "__main__":
    if "--fetch" in sys.argv: fetch()
    main()
