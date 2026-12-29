"""VN30F overnight-news test: the whole study in one file.
  python3 backtest.py            rebuild out/ from the saved inputs in data/
  python3 backtest.py --fetch    re-download the inputs first (later data will differ)
Sections: fetch, signal, backtest, post-hoc diagnostics (added after the verdict)."""
import hashlib, io, json, subprocess, sys, time, zipfile, datetime as dt, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.api as sm
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
D, OUT, REPO = ROOT / "data", ROOT / "out", ROOT.parent / "results"
D.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)

# ---------------- fetch ----------------
# Binance's public archive (data.binance.vision) served from its own S3 bucket
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot"

def get(url, tries=4):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if i == tries - 1: raise
        except Exception:
            if i == tries - 1: raise
        time.sleep(2 ** i)

def klines(url):
    b = get(url)
    if b is None: return None
    z = zipfile.ZipFile(io.BytesIO(b))
    x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4], names=["t", "close"])
    x = x[pd.to_numeric(x.t, errors="coerce").notna()].astype({"t": "int64", "close": "float"})
    x.loc[x.t > 10**14, "t"] //= 1000          # files from 2025 are in microseconds
    return x

def btc():
    today = dt.datetime.now(dt.timezone.utc).date()
    months = pd.period_range("2017-08", today.strftime("%Y-%m"), freq="M")
    with ThreadPoolExecutor(8) as ex:
        got = list(ex.map(lambda m: (m, klines(f"{S3}/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-{m}.zip")), months))
    parts = []
    for m, x in got:
        if x is None:   # month not yet published: use daily files
            days = [d for d in pd.date_range(m.start_time, m.end_time, freq="D") if d.date() <= today]
            for d in days:
                y = klines(f"{S3}/daily/klines/BTCUSDT/15m/BTCUSDT-15m-{d.date()}.zip")
                if y is not None: parts.append(y)
        else: parts.append(x)
    a = pd.concat(parts).drop_duplicates("t").sort_values("t")
    a.to_csv(D / "btc_15m.csv.gz", index=False)
    print("btc", len(a), pd.to_datetime(a.t.iloc[[0, -1]], unit="ms").tolist())

def vn():
    u = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol=VN30F1M&from=1500000000&to={int(time.time())}"
    j = json.loads(get(u))
    x = pd.DataFrame({"date": pd.to_datetime(j["t"], unit="s").normalize(), "open": j["o"], "close": j["c"]})
    x.to_csv(D / "vn30f1m_vndirect.csv", index=False)
    print("vn", len(x), x.date.iloc[-1].date())

def spx():
    # FRED drops Python's HTTP client here but serves curl
    b = subprocess.run(["curl", "-sSf", "-m", "90", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500"],
                       check=True, capture_output=True).stdout
    x = pd.read_csv(io.BytesIO(b), na_values=["."]); x.columns = ["date", "close"]
    x = x.dropna(); x.to_csv(D / "spx.csv", index=False)
    print("spx", len(x), x.date.iloc[0], x.date.iloc[-1])

# ---------------- signal ----------------
VN, NY = "Asia/Ho_Chi_Minh", "America/New_York"
BAD = pd.Timestamp("2020-05-21")
WIN, MINP, Q = 250, 240, 0.75

def load_futures(asof=None):
    a = pd.concat([pd.read_csv(REPO / f, parse_dates=["date"])[["date", "open", "close"]]
                   for f in ("level_c_equity_curves.csv", "futures_roll_gap_inserted_rows.csv")])
    v = pd.read_csv(D / "vn30f1m_vndirect.csv", parse_dates=["date"])
    # never use a bar dated on/after `asof` (default: today in Vietnam): it may be unfinished
    asof = pd.Timestamp(asof) if asof is not None else pd.Timestamp.now(VN).normalize().tz_localize(None)
    v = v[(v.date > pd.Timestamp("2026-11-17")) & (v.date < asof)]
    a = pd.concat([a, v]).sort_values("date").set_index("date")
    assert not a.index.duplicated().any()
    return a

def load_index():
    return pd.read_csv(REPO / "VN30_decomposed.csv", parse_dates=["date"]).set_index("date")[["open", "close"]]

def load_spx():
    return pd.read_csv(D / "spx.csv", parse_dates=["date"]).set_index("date").close.sort_index()

def load_btc():
    b = pd.read_csv(D / "btc_15m.csv.gz")
    # index = bar END time (UTC)
    return pd.Series(b.close.values, index=pd.to_datetime(b.t, unit="ms", utc=True) + pd.Timedelta("15min")).sort_index()

def vn_time(day, hhmm):
    return (pd.Timestamp(day) + pd.Timedelta(hhmm + ":00")).tz_localize(VN).tz_convert("UTC")

def us_close_utc(day):
    return (pd.Timestamp(day) + pd.Timedelta("16:00:00")).tz_localize(NY).tz_convert("UTC")

def price_at(btc, T):
    i = btc.index.searchsorted(T, side="right") - 1
    if i < 0 or T - btc.index[i] > pd.Timedelta("6h"):
        return np.nan, pd.NaT
    return btc.iloc[i], btc.index[i]

def raw_inputs(days, spx, btc):
    """One row per Vietnamese trading day (except the first): both returns and the exact inputs."""
    rows = []
    for p, t in zip(days[:-1], days[1:]):
        i = spx.index.searchsorted(t, "left") - 1     # last US session dated < t
        j = spx.index.searchsorted(p, "left") - 1     # last US session dated < p
        ok = j >= 0
        b1, t1 = price_at(btc, vn_time(t, "08:45"))
        b0, t0 = price_at(btc, vn_time(p, "14:45"))
        rows.append(dict(date=t, prev=p,
                         spx_date=spx.index[i] if ok else pd.NaT, spx_close=spx.iloc[i] if ok else np.nan,
                         spx_base_date=spx.index[j] if ok else pd.NaT, spx_base=spx.iloc[j] if ok else np.nan,
                         btc_px=b1, btc_bar_end=t1, btc_base=b0, btc_base_end=t0,
                         spx_ret=spx.iloc[i] / spx.iloc[j] - 1 if ok else np.nan,
                         btc_ret=b1 / b0 - 1))
    return pd.DataFrame(rows).set_index("date")

def add_signal(df):
    for k in ("spx", "btc"):
        df[f"{k}_sd"] = df[f"{k}_ret"].rolling(WIN, min_periods=MINP).std().shift(1)
        df[f"z_{k}"] = df[f"{k}_ret"] / df[f"{k}_sd"]
    df["S"] = (df.z_spx + df.z_btc) / 2
    for col, s in (("pos", "S"), ("pos_spx", "z_spx"), ("pos_btc", "z_btc")):
        thr = df[s].abs().rolling(WIN, min_periods=MINP).quantile(Q).shift(1)
        df[col.replace("pos", "thr")] = thr
        df[col] = np.where(df[s].abs() >= thr, np.sign(df[s]), 0.0)
        df.loc[thr.isna() | df[s].isna(), col] = np.nan
    return df

def expiry_days(days):
    out = set()
    for m in pd.period_range(days[0], days[-1], freq="M"):
        third = pd.date_range(m.start_time, m.end_time.normalize(), freq="W-THU")[2]
        if third <= days[-1]:
            i = days.searchsorted(third, "right") - 1
            if i >= 0:
                out.add(days[i])
    return out

# ---------------- backtest ----------------
COST, TICK, SEED, NPLAC = 3.3e-4, 0.1, 20261229, 1000
LOG = []

def nw_ols(y, X, lags=4):
    X, y = np.asarray(X, float), np.asarray(y, float)
    XtXi = np.linalg.inv(X.T @ X); b = XtXi @ X.T @ y
    u = X * (y - X @ b)[:, None]; S = u.T @ u
    for l in range(1, lags + 1):
        G = u[l:].T @ u[:-l]; S += (1 - l / (lags + 1)) * (G + G.T)
    return b, b / np.sqrt(np.diag(XtXi @ S @ XtXi))

def slope(d, col="S"):
    d = d.dropna(subset=[col, "r"])
    b, t = nw_ols(d.r, np.column_stack([np.ones(len(d)), d[col]]))
    return dict(n=len(d), slope_bp=b[1] * 1e4, t=t[1], start=d.index[0].date(), end=d.index[-1].date())

def halves(d, col="S"):
    d = d.dropna(subset=[col, "r"]); h = len(d) // 2
    return {"full": slope(d, col), "first half": slope(d.iloc[:h], col), "second half": slope(d.iloc[h:], col)}

def trade_stats(d, pos="pos", cost=COST, tick=0.0):
    """d needs r, open, close. Returns stats and the daily net series (from first tradable day)."""
    d = d.dropna(subset=[pos, "r"])
    p = d[pos]
    entry = d.open + tick * p                      # long pays up, short sells lower
    gross = p * (d.close / entry - 1)
    net = gross - cost * p.abs()
    tr = net[p != 0]
    n = len(tr)
    mean, t = (np.nan, np.nan)
    if n > 10:
        b, tt = nw_ols(tr.values, np.ones((n, 1))); mean, t = b[0], tt[0]
    cum = net.cumsum(); dd = (cum - np.maximum(cum.cummax(), 0)).min()
    return dict(trades=n, days=len(d), gross_bp=gross[p != 0].mean() * 1e4, net_bp=mean * 1e4, t=t,
                hit=(tr > 0).mean(), sharpe=net.mean() / net.std() * np.sqrt(250),
                total_pct=cum.iloc[-1] * 100, max_dd_pct=dd * 100, worst_trade_pct=tr.min() * 100), net

def run_variant(market, name, d, pos="pos", **kw):
    s, _ = trade_stats(d, pos, **kw)
    LOG.append(dict(market=market, variant=name, **s))
    return s

def verdict(d):
    h = halves(d); s, _ = trade_stats(d)
    c1 = h["first half"]["slope_bp"] > 0 and h["second half"]["slope_bp"] > 0
    c2 = bool(s["t"] >= 1.5)
    return ("PASS" if c1 and c2 else "KILL"), c1, c2, h, s

def variants(market, d, expiry):
    for c in (2.3, 3.3, 5.3):
        run_variant(market, f"base, cost {c}bp", d, cost=c * 1e-4)
    run_variant(market, "S&P only", d, "pos_spx")
    run_variant(market, "Bitcoin only", d, "pos_btc")
    e = d.copy(); e["pos"] = np.sign(e.S).where(e.pos.notna())
    run_variant(market, "trade every day", e)
    run_variant(market, "without Mar-May 2020", d[~((d.index >= "2020-03-01") & (d.index <= "2020-05-31"))])
    run_variant(market, "without expiry days", d[~d.index.isin(expiry)])
    run_variant(market, "expiry days only", d[d.index.isin(expiry)])
    run_variant(market, "entry one tick worse", d, tick=TICK)
    run_variant(market, "long trades only", d.assign(pos=d.pos.clip(lower=0).where(d.pos.notna())))
    run_variant(market, "short trades only", d.assign(pos=d.pos.clip(upper=0).where(d.pos.notna())))
    for y, g in d.dropna(subset=["pos", "r"]).groupby(lambda x: x.year):
        run_variant(market, f"year {y}", g)

def placebo(d):
    d = d.dropna(subset=["pos", "r"])
    rng = np.random.default_rng(SEED); p = d.pos.values; r = d.r.values
    actual = (p * r)[p != 0].mean() - COST
    sims = np.array([(q * r)[q != 0].mean() - COST for q in (rng.permutation(p) for _ in range(NPLAC))])
    return actual * 1e4, sims * 1e4, float((1 + (sims >= actual).sum()) / (1 + NPLAC))

def lookahead_audit(df, days, spx, btc):
    a = df[["prev", "spx_date", "spx_base_date", "btc_bar_end", "btc_base_end"]].copy()
    cut = pd.DatetimeIndex([vn_time(t, "08:45") for t in a.index])
    base = pd.DatetimeIndex([vn_time(p, "14:45") for p in a.prev])
    close = pd.DatetimeIndex([us_close_utc(x) if pd.notna(x) else pd.NaT for x in a.spx_date]).tz_convert("UTC")
    bclose = pd.DatetimeIndex([us_close_utc(x) if pd.notna(x) else pd.NaT for x in a.spx_base_date]).tz_convert("UTC")
    btc_end = pd.DatetimeIndex(a.btc_bar_end); btc_b = pd.DatetimeIndex(a.btc_base_end)
    a["cutoff_utc"] = cut; a["spx_close_utc"] = close
    a["spx_margin_h"] = (cut - close).total_seconds() / 3600
    assert not (close >= cut).any(), "S&P close after cutoff"
    assert not (bclose >= base).any(), "S&P base close after previous VN close"
    assert not (btc_end > cut).any() and not (btc_b > base).any(), "BTC bar after its time"
    a.to_csv(OUT / "lookahead_audit.csv")
    # truncation test: rebuild with everything after the cutoff deleted; signal must not change
    rng = np.random.default_rng(SEED)
    idx = df.index[df.pos.notna()]
    pick = sorted(rng.choice(len(idx), size=min(100, len(idx)), replace=False))
    for t in idx[pick]:
        T = vn_time(t, "08:45")
        s2 = spx[[us_close_utc(x) < T for x in spx.index]]
        sub = add_signal(raw_inputs(days[days <= t], s2, btc[btc.index <= T]))
        assert np.isclose(sub.S.iloc[-1], df.S[t]) and sub.pos.iloc[-1] == df.pos[t], f"look-ahead at {t}"
    return dict(rows=len(a), min_spx_margin_h=float(a.spx_margin_h.min()), truncation_days_checked=len(pick))

def md(rows):
    x = pd.DataFrame(rows)
    f = lambda v: f"{v:.2f}" if isinstance(v, float) else str(v)
    return "\n".join(["| " + " | ".join(x.columns) + " |", "|" + "---|" * len(x.columns)] +
                     ["| " + " | ".join(f(v) for v in r) + " |" for r in x.itertuples(index=False)]) + "\n"

def charts(f, sims, actual, byyear):
    INK, MUTE, BLUE, ORANGE, AQUA = "#0b0b0b", "#898781", "#2a78d6", "#eb6834", "#1baf7a"
    plt.rcParams.update({"figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True, "grid.color": "#e6e5e1", "font.size": 10,
                         "text.color": INK, "axes.labelcolor": INK, "xtick.color": MUTE, "ytick.color": MUTE})
    def save(fig, n): fig.tight_layout(); fig.savefig(OUT / n, dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for c, col in ((2.3, AQUA), (3.3, BLUE), (5.3, ORANGE)):
        _, net = trade_stats(f, cost=c * 1e-4)
        ax.plot(net.index, net.cumsum() * 100, color=col, lw=1.6, label=f"net at {c} bp")
    ax.axhline(0, color=MUTE, lw=.8); ax.legend(frameon=False); ax.set_ylabel("cumulative net return, % of notional")
    ax.set_title("VN30F1M: running sum of net trade returns", loc="left"); save(fig, "equity.png")
    d = f.dropna(subset=["S", "r"]); q = pd.qcut(d.S, 10, labels=False)
    g = d.groupby(q).agg(S=("S", "mean"), r=("r", "mean"), sd=("r", "std"), n=("r", "size"))
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.errorbar(g.S, g.r * 1e4, yerr=1.96 * g.sd / np.sqrt(g.n) * 1e4, fmt="o", color=BLUE, ms=7, capsize=0)
    ax.axhline(0, color=MUTE, lw=.8); ax.set_xlabel("mean signal in decile"); ax.set_ylabel("09:00 to 14:45 return, bp (95% CI)")
    ax.set_title("Intraday return by signal decile, all days", loc="left"); save(fig, "deciles.png")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar([str(y) for y in byyear], list(byyear.values()), color=BLUE, width=.6)
    ax.axhline(0, color=MUTE, lw=.8); ax.set_ylabel("mean net per trade, bp (3.3 bp cost)")
    ax.set_title("Net return per trade by year", loc="left"); save(fig, "by_year.png")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(sims, bins=40, color="#b7b6b0"); ax.axvline(actual, color=ORANGE, lw=2)
    ax.text(actual, ax.get_ylim()[1] * .92, " actual", color=INK)
    ax.set_xlabel("mean net per trade, bp"); ax.set_title("1,000 placebo shuffles", loc="left"); save(fig, "placebo.png")

def main():
    assert hashlib.sha256((ROOT / "RULES.md").read_bytes()).hexdigest() == (OUT / "RULES.sha256").read_text().split()[0], "RULES.md changed"
    fut, idx = load_futures("2026-12-29"), load_index()     # frozen sample end
    spx, btc = load_spx()[:"2026-12-28"], load_btc()
    days = fut.index.union(idx.index[idx.index <= fut.index[-1]])
    sig = add_signal(raw_inputs(days, spx, btc))
    audit = lookahead_audit(sig, days, spx, btc)
    expiry = expiry_days(days)

    def attach(px):
        d = sig.join(px[["open", "close"]], how="inner")
        d["r"] = d.close / d.open - 1; d["expiry"] = d.index.isin(expiry)
        d.loc[d.index == BAD, "r"] = np.nan
        return d
    f, i = attach(fut), attach(idx)

    res = {}
    for name, d in (("futures", f), ("index", i)):
        v, c1, c2, h, s = verdict(d)
        res[name] = dict(verdict=v, slopes_positive_both_halves=c1, t_at_least_1_5=c2, slopes=h, base=s)
        variants(name, d, expiry)
    # extra comparisons, logged, not part of any verdict
    for label, d in (("futures on index dates", f[f.index.isin(i.dropna(subset=["pos"]).index)]),
                     ("index from 2021-07 (reliable opens)", i["2021-07-01":]),
                     ("futures from 2021-07", f["2021-07-01":])):
        run_variant("extra", label, d)
        res.setdefault("extra_slopes", {})[label] = halves(d)
    res["component_slopes"] = {"S&P z": halves(f, "z_spx"), "Bitcoin z": halves(f, "z_btc")}

    actual, sims, pval = placebo(f)
    res["placebo"] = dict(actual_net_bp=actual, p_value=pval, sims_mean=float(sims.mean()), sims_95th=float(np.quantile(sims, .95)))
    res["audit"] = audit
    res["data"] = dict(futures_days=len(f), first=str(f.index[0].date()), last=str(f.index[-1].date()),
                       days_with_signal=int(f.S.notna().sum()), tradable_days=int(f.pos.notna().sum()),
                       btc_missing_days=int(sig.btc_ret.isna().sum()), expiry_days=int(f.expiry.sum()))

    json.dump(res, open(OUT / "results.json", "w"), indent=1, default=str)
    log = pd.DataFrame(LOG); log.to_csv(OUT / "variant_log.csv", index=False)
    pd.DataFrame(sims, columns=["placebo_net_bp"]).to_csv(OUT / "placebo.csv", index=False)
    f.to_csv(OUT / "daily_futures.csv"); i.to_csv(OUT / "daily_index.csv")
    slopes = [dict(market=m, sample=k, **v) for m in ("futures", "index") for k, v in res[m]["slopes"].items()]
    cols = ["market", "variant", "trades", "gross_bp", "net_bp", "t", "hit", "sharpe", "total_pct", "max_dd_pct", "worst_trade_pct"]
    (OUT / "tables.md").write_text("## Slopes (bp of intraday return per 1.0 of signal)\n" + md(slopes) +
                                   "\n## All variants\n" + md(log[cols].to_dict("records")))
    byyear = {int(r.variant.split()[1]): r.net_bp for r in log.itertuples() if r.market == "futures" and r.variant.startswith("year")}
    charts(f, sims, actual, byyear)
    print((OUT / "tables.md").read_text())
    print(json.dumps({k: res[k] for k in ("placebo", "audit", "data", "extra_slopes", "component_slopes")}, indent=1, default=str))
    for m in ("futures", "index"):
        print(m, res[m]["verdict"], res[m]["slopes_positive_both_halves"], res[m]["t_at_least_1_5"])


# ---------------- post-hoc diagnostics (cannot change the verdict) ----------------
def posthoc():
    f = pd.read_csv(OUT / "daily_futures.csv", parse_dates=["date"], index_col="date")
    i = pd.read_csv(OUT / "daily_index.csv", parse_dates=["date"], index_col="date")
    rows = []
    def reg(label, y, x):
        d = pd.concat([y.rename("y"), x.rename("x")], axis=1).dropna()
        m = sm.OLS(d.y, sm.add_constant(d.x)).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        rows.append(dict(test=label, n=len(d), slope_bp=m.params["x"] * 1e4, t=m.tvalues["x"]))

    # where does the news go? previous close -> open, open -> close, close -> close
    exp = expiry_days(f.index)
    after_roll = pd.Series(f.index.to_series().shift(1).isin(exp).values, index=f.index)  # continuous series jumps here
    for name, d, drop in (("futures", f, after_roll), ("index", i, None)):
        gap = d.open / d.close.shift(1) - 1
        cc = d.close / d.close.shift(1) - 1
        bad = d.index == BAD
        bad = bad | pd.Series(bad, index=d.index).shift(1, fill_value=False).values
        if drop is not None: bad = bad | drop.values
        for lab, y in (("gap: prev close to open", gap), ("intraday: open to close", d.r), ("full day: close to close", cc)):
            reg(f"{name} | {lab}", y.mask(bad), d.S)
        for lab, s in (("2018-2022", slice(None, "2022-10-14")), ("2022-2026", slice("2022-10-17", None))):
            reg(f"{name} | gap, {lab}", gap.mask(bad)[s], d.S[s])

    # data sensitivity: VNDirect prices instead of the repo's for every date
    v = pd.read_csv(D / "vn30f1m_vndirect.csv", parse_dates=["date"]).set_index("date")
    alt = f.copy()
    alt[["open", "close"]] = v[["open", "close"]].reindex(alt.index)
    alt["r"] = (alt.close / alt.open - 1).mask(alt.index == BAD)
    alt_verdict, _, _, h, s = verdict(alt)
    sens = dict(verdict=alt_verdict, trades=s["trades"], net_bp=s["net_bp"], t=s["t"],
                slope_first=h["first half"]["slope_bp"], slope_second=h["second half"]["slope_bp"])

    (OUT / "posthoc.md").write_text("## Post-hoc: which part of the day does the signal predict?\n" + md(rows) +
                                        "\n## Post-hoc: VNDirect prices for all dates\n" + json.dumps(sens, default=float) + "\n")
    # statsmodels cross-check of the hand-written Newey-West
    d = f.dropna(subset=["S", "r"])
    m = sm.OLS(d.r, sm.add_constant(d.S)).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    assert np.isclose(m.tvalues["S"], slope(d)["t"]), "Newey-West mismatch"
    print((OUT / "posthoc.md").read_text())


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        vn(); btc(); spx()
    main()
    posthoc()
