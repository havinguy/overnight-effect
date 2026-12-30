"""Edge 13, cash-and-carry. Rules: RULES.md. Run: python3 carry13.py  (--fetch to download the data)."""
import hashlib, json, sys, time, urllib.request
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.api as sm

H = Path(__file__).resolve().parent; D, OUT, REPO = H / "data", H / "out", H.parent / "results"
CUT, BAD = pd.Timestamp("2026-11-17"), pd.Timestamp("2020-05-21")

def fetch():
    D.mkdir(exist_ok=True)
    for s in ("VN30", "E1VFVN30"):
        u = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={s}&from=1400000000&to={int(time.time())}"
        (D / f"vnd_{s}.json").write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client"}), timeout=60).read())

def load():
    def vnd(s):
        j = json.loads((D / f"vnd_{s}.json").read_text())
        return pd.Series(j["c"], index=pd.to_datetime(j["t"], unit="s").normalize(), dtype=float)
    f = pd.concat([pd.read_csv(REPO / n, parse_dates=["date"])[["date", "close"]] for n in
                   ("level_c_equity_curves.csv", "futures_roll_gap_inserted_rows.csv")]).set_index("date").close.sort_index()
    x = pd.concat([f.rename("F"), vnd("VN30").rename("I"), vnd("E1VFVN30").rename("E")], axis=1, sort=True)
    return x.dropna()[:CUT]

def expiries(days):
    out = []
    for m in pd.period_range(days[0], days[-1], freq="M"):
        third = pd.date_range(m.start_time, m.end_time.normalize(), freq="W-THU")[2]
        if third <= days[-1]:
            i = days.searchsorted(third, "right") - 1
            if i >= 0: out.append(days[i])
    return pd.DatetimeIndex(out)

def trades(x, trig=0.004, etf_cost=(2.7e-4, 12.7e-4), fut_cost=3.2e-4, leg="E", settle="F"):
    days = x.index; exps = expiries(days); prem = x.F / x.I - 1
    rows, free_from = [], 0
    for exp in exps:
        e = days.get_loc(exp)
        out = e - 1 if exp == BAD else e                     # bad bar is never a price
        start = 0 if exp == exps[0] else days.get_loc(exps[exps.get_loc(exp) - 1]) + 1
        for t in range(max(start, free_from), e - 4):        # e - t >= 5 sessions left
            if prem.iloc[t] >= trig and days[t] != BAD:
                n, q = t + 1, x.iloc[t + 1]; z = x.iloc[out]
                f_out = z.I if settle == "I" else z.F
                fut = (q.F - f_out) / q.F
                hedge = z[leg] / q[leg] - 1
                cost = sum(etf_cost) + fut_cost + 1.0 / q.F  # 100,000 / (F x 100,000)
                rows.append(dict(signal=days[t], entry=days[n], exit=days[out], expiry_month=exp.strftime("%Y-%m"),
                                 premium_signal=prem.iloc[t], premium_entry=prem.iloc[n], fut_leg=fut, hedge_leg=hedge,
                                 cost=cost, net=fut + hedge - cost))
                free_from = e + 1
                break
    return pd.DataFrame(rows)

def stats(tr):
    n = len(tr)
    if n == 0: return dict(trades=0)
    g = pd.factorize(tr.expiry_month)[0]
    t = sm.OLS(tr.net.values, np.ones(n)).fit(cov_type="cluster", cov_kwds={"groups": g}).tvalues[0] if n > 2 else np.nan
    h, k = n // 2, max(1, int(np.ceil(0.05 * n)))
    return dict(trades=n, net_bp=tr.net.mean() * 1e4, t=float(t), hit=(tr.net > 0).mean(),
                first_half_bp=tr.net[:h].mean() * 1e4, second_half_bp=tr.net[h:].mean() * 1e4,
                without_best_bp=tr.net.sort_values()[:-k].mean() * 1e4, worst_bp=tr.net.min() * 1e4)

def md(df):
    f = lambda v: f"{v:.2f}" if isinstance(v, float) else str(v)
    return "\n".join(["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)] +
                     ["| " + " | ".join(map(f, r)) + " |" for r in df.itertuples(index=False)]) + "\n"

def main():
    assert hashlib.sha256((H / "RULES.md").read_bytes()).hexdigest() == (OUT / "RULES.sha256").read_text().split()[0]
    x = load(); tr = trades(x)
    stress = trades(x, etf_cost=(40e-4, 0), fut_cost=6.4e-4)
    m, ms = stats(tr), stats(stress)
    if m["trades"] < 30:
        verdict, ok = "NO VERDICT", {}
    else:
        ok = dict(mean_and_t=bool(m["net_bp"] > 0 and m["t"] >= 2), both_halves=bool(m["first_half_bp"] > 0 and m["second_half_bp"] > 0),
                  stress=bool(ms["net_bp"] > 0), without_best=bool(m["without_best_bp"] > 0))
        verdict = "PASS" if all(ok.values()) else "KILL"
    cases = [("main 0.40%", tr), ("stress cost", stress), ("info: trigger 0.25%", trades(x, 0.0025)),
             ("info: trigger 0.75%", trades(x, 0.0075)), ("info: VN30 index as hedge", trades(x, leg="I")),
             ("info: futures leg at VN30 close", trades(x, settle="I"))]
    c = pd.DataFrame([dict(case=a, **stats(b)) for a, b in cases])
    if len(tr):
        days = (tr.exit - tr.entry).dt.days
        hurdle = tr.net - 0.05 * 1.2 * days / 365
        years = pd.DataFrame([dict(year=str(y), trades=len(g), net_bp=g.net.mean() * 1e4, fut_leg_bp=g.fut_leg.mean() * 1e4,
                                   hedge_leg_bp=g.hedge_leg.mean() * 1e4) for y, g in tr.groupby(tr.entry.dt.year)])
        legs = tr[["premium_signal", "premium_entry", "fut_leg", "hedge_leg", "cost", "net"]].mean() * 1e4
        extra = (f"\nMean, bp: {legs.round(1).to_dict()}\nDays held (mean): {days.mean():.1f}; total days in trades: {days.sum()}\n"
                 f"Hurdle (net - 5%/yr on 1.2x): mean {hurdle.mean() * 1e4:.1f} bp, t {hurdle.mean() / hurdle.std() * np.sqrt(len(tr)):.2f}\n"
                 f"Sum of net over sample: {tr.net.sum() * 100:.2f}% of one leg\n\n## Years\n{md(years)}")
        tr.to_csv(OUT / "trades.csv", index=False, float_format="%.6f")
    else:
        extra = ""
    price = float(x.F.iloc[-1]); N = price * 1e5
    cap = f"\nOne contract at {price}: leg {N/1e6:.1f}m; ETF in full plus 20% margin = {1.2*N/1e6:.1f}m VND.\n"
    c.to_csv(OUT / "cases.csv", index=False)
    text = f"VERDICT {verdict} {ok}\nsample {x.index[0].date()} to {x.index[-1].date()}\n\n## Cases\n{md(c)}{cap}{extra}"
    (OUT / "tables.md").write_text(text); print(text)

if __name__ == "__main__":
    if "--fetch" in sys.argv: fetch()
    main()
