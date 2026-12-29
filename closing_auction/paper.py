"""Paper log for the closing-auction timing rule. PAPER ONLY: no broker connection, no orders.

  python3 closing_auction/paper.py universe            # first run of each month (about 30 min, paced)
  python3 closing_auction/paper.py signal              # 14:40-14:44 VN time: list from indicative prices
  python3 closing_auction/paper.py signal --prices f.csv   # same, indicative prices typed in (symbol,price in VND)
  python3 closing_auction/paper.py settle 2027-01-04   # after the NEXT day's open: score that date, append to log
  python3 closing_auction/paper.py check 2026-11-13    # replay one backtest date from the snapshot; writes nothing

Universe, groups and gains are those of RULES.md (imported from analyze.py). `settle` scores two lists:
  final    - sorted on the final auction price (the backtest definition; not tradeable as such)
  signal   - the list saved by `signal`, if there is one (what you could actually have acted on)
Forward data only (from PAPER_START). It does not move DATA_CAP and feeds no registered analysis.
The price-board field used by `signal` is UNVERIFIED during a live auction; the script refuses to make a list
if that field shows almost no movement from the 14:30 price.
"""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze as A
import fetch as F

LIVE = A.ROOT / "data" / "raw_closeauction_live"
LOG = HERE / "paper_log.csv"
SIGNALS = HERE / "paper_signals"
PAPER_START = pd.Timestamp("2026-12-30")
BOARD = "https://trading.vietcap.com.vn/api/price/symbols/getList"


def now_vn():
    return pd.Timestamp.now(tz="Asia/Ho_Chi_Minh").tz_localize(None)


def use_live():
    """Point the shared readers and fetcher at the live folder, uncapped up to now."""
    A.DATA, A.DATA_CAP = LIVE, str(now_vn().date())
    F.DATA_CAP, F.CAP_TS = str(now_vn().date()), int(time.time()) + 86400
    for sub in ("minute", "events"):
        (LIVE / sub).mkdir(parents=True, exist_ok=True)


def members(day):
    p = LIVE / f"universe_{day:%Y-%m}.json"
    if not p.exists():
        sys.exit(f"no universe for {day:%Y-%m}: run `paper.py universe` first")
    return json.loads(p.read_text())


def build_universe():
    use_live()
    day = now_vn().normalize()
    syms = sorted({x["symbol"] for x in F.req("GET", "https://trading.vietcap.com.vn/api/price/symbols/getAll")
                   if x["type"] == "STOCK" and x["board"] in ("HSX", "HNX", "UPCOM", "DELISTED") and len(x["symbol"]) == 3})
    val = {}
    for s in syms:
        d = F.bars(s, "ONE_DAY", 90)
        if d is not None and len(d):
            val[s] = d.set_index("time").c * d.set_index("time").v
    V = pd.DataFrame(val).sort_index()
    V = V[V.index < day.replace(day=1)].tail(60)
    cand = list(V.fillna(0).median().nlargest(200).index)
    for i, s in enumerate(cand):
        d = F.bars(s, "ONE_MINUTE", 25000)
        if d is not None:
            d.to_csv(LIVE / "minute" / f"{s}.csv.gz", index=False)
        print(i, s, flush=True)
    (LIVE / "candidates.json").write_text(json.dumps(cand))
    P, cal = A.load_panel()
    U = A.universe(P, cal[cal < day].append(pd.DatetimeIndex([day])))
    names = sorted(U[day.to_period("M")])
    (LIVE / f"universe_{day:%Y-%m}.json").write_text(json.dumps(names))
    print(f"universe {day:%Y-%m}: {len(names)} names")


def pick(x):
    """x: Series sym -> auction move. Returns (up group, down group) as weight Series."""
    n = int(round(0.1 * len(x)))
    v = x.values
    return (pd.Series(A.weights(v, n, True), x.index).loc[lambda w: w > 0],
            pd.Series(A.weights(v, n, False), x.index).loc[lambda w: w > 0])


def signal(prices_csv=None):
    use_live()
    t = now_vn()
    names = members(t)
    p1430 = {}
    for s in names:
        d = F.bars(s, "ONE_MINUTE", 120)
        if d is None:
            continue
        d = d[(d.time.dt.normalize() == t.normalize()) & (d.time.dt.hour == 14) & (d.time.dt.minute < 30)]
        if len(d):
            p1430[s] = d.c.iloc[-1]
    if prices_csv:
        ind = pd.read_csv(prices_csv, names=["sym", "px"], comment="#").set_index("sym").px
    else:
        j = F.req("POST", BOARD, json={"symbols": names})
        (LIVE / f"board_{t:%Y%m%d_%H%M}.json").write_text(json.dumps(j))
        ind = pd.Series({x["listingInfo"]["symbol"]: x["matchPrice"].get("matchPrice") for x in j}, dtype=float)
    # minute bars are back-adjusted and the board is raw; they agree for the current day
    a = np.log(ind / pd.Series(p1430, dtype=float)).replace([np.inf, -np.inf], np.nan).dropna()
    if len(a) < 50 or (a != 0).mean() < 0.2:
        sys.exit(f"NO LIST: {len(a)} names priced, {(a != 0).mean():.0%} moved. No indicative price in this field; "
                 "use --prices.")
    up, dn = pick(a)
    SIGNALS.mkdir(exist_ok=True)
    out = pd.concat([pd.DataFrame({"sym": w.index, "side": side, "weight": w.values, "move_bp": a[w.index].values * 1e4})
                     for w, side in ((up, "up"), (dn, "down"))])
    out["made_at_vn"] = f"{t:%Y-%m-%d %H:%M:%S}"
    out.to_csv(SIGNALS / f"{t:%Y-%m-%d}.csv", index=False)
    print("If you already mean to SELL, do it in today's auction:", ", ".join(up.index))
    print("If you already mean to BUY, do it in today's auction: ", ", ".join(dn.index))
    if t.hour != 14 or not 30 <= t.minute < 45:
        print("WARNING: made outside 14:30-14:45 VN time; not actionable.")


def eligible(day, names):
    """Stock rows for one date, from whatever A.DATA points at, with the RULES.md exclusions."""
    frames = [f for f in map(A.daily_features, names) if f is not None]
    P = pd.concat(frames, ignore_index=True)
    later = sorted(d for d, n in P.groupby("date").size().items() if d > day and n >= 50)
    if not later:
        sys.exit("next trading day's open is not available yet")
    now, nxt = P[P.date == day].set_index("sym"), P[P.date == later[0]].set_index("sym")
    X = now.join(nxt[["O", "offex"]].add_suffix("_next"))
    exd = set()
    for s in X.index:
        f = A.DATA / "events" / f"{s}.json"
        if f.exists():
            if any(f"{day:%Y-%m-%d}" < (e.get("exrightDate") or "")[:10] <= f"{later[0]:%Y-%m-%d}" for e in json.loads(f.read_text())):
                exd.add(s)
    X = X[~((X.offex == True) | (X.offex_next == True) | X.index.isin(exd))].dropna(subset=["C", "P1430", "O_next"])
    X["on"] = np.log(X.O_next / X.C)
    X = X[X.on.abs() <= 0.075].copy()
    X["a"] = np.log(X.C / X.P1430)
    return X


def score(X, up, dn):
    r = X.on - X.on.mean()
    up, dn = up[up.index.isin(r.index)], dn[dn.index.isin(r.index)]
    U = -(up / up.sum() * r[up.index]).sum()
    D = (dn / dn.sum() * r[dn.index]).sum()
    return U * 1e4, D * 1e4, (U + D) / 2 * 1e4


def settle(date):
    day = pd.Timestamp(date)
    if day < PAPER_START:
        sys.exit(f"paper log starts {PAPER_START.date()}; use `check` for backtest dates")
    use_live()
    names = members(day)
    for s in names:
        d = F.bars(s, "ONE_MINUTE", 2000)
        if d is not None:
            d.to_csv(LIVE / "minute" / f"{s}.csv.gz", index=False)
        j = F.req("GET", f"{F.IQ}/events?ticker={s}&fromDate={day:%Y%m%d}&toDate={now_vn() + pd.Timedelta(days=30):%Y%m%d}"
                         "&eventCode=DIV,ISS&page=0&size=200")
        (LIVE / "events" / f"{s}.json").write_text(json.dumps(j["data"]["content"]))
    X = eligible(day, names)
    if len(X) < 50:
        sys.exit(f"only {len(X)} eligible stocks; not scored")
    rows = [("final", *score(X, *pick(X.a)))]
    f = SIGNALS / f"{day:%Y-%m-%d}.csv"
    if f.exists():
        s = pd.read_csv(f)
        w = {k: z.set_index("sym").weight for k, z in s.groupby("side")}
        rows.append(("signal", *score(X, w["up"], w["down"])))
    new = pd.DataFrame(rows, columns=["list", "seller_bp", "buyer_bp", "gain_bp"]).round(2)
    new.insert(0, "date", f"{day:%Y-%m-%d}")
    new["n_eligible"] = len(X)
    old = pd.read_csv(LOG) if LOG.exists() else new.iloc[:0]
    out = pd.concat([old[old.date != f"{day:%Y-%m-%d}"], new]).sort_values(["date", "list"])
    out.to_csv(LOG, index=False)
    print(new.to_string(index=False))
    for k, z in out.groupby("list"):
        print(f"running {k}: {len(z)} days, mean gain {z.gain_bp.mean():.2f} bp")


def check(date):
    day = pd.Timestamp(date)
    P, cal = A.load_panel()
    names = sorted(A.universe(P, cal)[day.to_period("M")])
    X = eligible(day, names)
    U, D, g = score(X, *pick(X.a))
    ref = pd.read_csv(HERE / "results" / "daily_gains.csv", parse_dates=["date"]).set_index("date").loc[day]
    print(f"replay {date}: seller {U:.4f} buyer {D:.4f} gain {g:.4f} bp; backtest gain {ref.g * 1e4:.4f} bp")


if __name__ == "__main__":
    cmd, args = sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:]
    if cmd == "universe": build_universe()
    elif cmd == "signal": signal(args[1] if args[:1] == ["--prices"] else None)
    elif cmd == "settle" and args: settle(args[0])
    elif cmd == "check" and args: check(args[0])
    else: sys.exit(__doc__)
