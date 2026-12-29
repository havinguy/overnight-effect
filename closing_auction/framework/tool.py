"""Plain-words closing-auction timing helper. PAPER ONLY: it never connects to a broker or places an order.

  python3 closing_auction/framework/tool.py                  asks you which stock and buy or sell
  python3 closing_auction/framework/tool.py VNM buy
  python3 closing_auction/framework/tool.py VNM sell --date 2026-11-13     replay a past day (final price)
  python3 closing_auction/framework/tool.py record           start about 14:31: saves expected prices 14:35/14:40/14:44
  python3 closing_auction/framework/tool.py settle 2027-01-05    after the next open: scores that day's record

The rule is RULES.md (FAILED its money marks: treat answers as something to record, not to act on).
Monthly universe: python3 closing_auction/paper.py universe
UNVERIFIED in a live auction: which price-board field holds the expected price.
"""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import analyze as A
import fetch as F
import paper as PL

LOG = HERE / "paper_log.csv"
SCORE = HERE / "live_record.csv"
SLOTS = ("14:35", "14:40", "14:44")


def lowest_tenth(x):
    """x: Series sym -> signal. Rule triggers: lowest tenth, and negative."""
    k = int(round(0.1 * len(x)))
    low = x.rank(method="first") <= k
    return set(x.index[low & (x < 0)])


def words(sym, side, hit, sig_bp, when):
    print(f"\n{sym}: auction move against the market {sig_bp:+.0f} bp ({when}).")
    if not hit:
        print("NO ADVICE. The rule does not apply. Do what you were going to do.")
    elif side == "buy":
        print("RULE SAYS: buy today, with an ATC order. (Lot of 100. The order cannot be changed or cancelled.)")
    else:
        print("RULE SAYS: do not sell today. Sell at tomorrow's opening auction with an ATO order.")
    print("This rule FAILED its money test: even with perfect information it was worth about 0.14% a year.")


def p1430(names, day):
    """Last price before 14:30 for each name (about two minutes, paced)."""
    cache = PL.LIVE / f"p1430_{day:%Y%m%d}.json"
    if cache.exists():
        return pd.Series(json.loads(cache.read_text()), dtype=float)
    out = {}
    for s in names:
        d = F.bars(s, "ONE_MINUTE", 120)
        if d is None:
            continue
        d = d[(d.time.dt.normalize() == day.normalize()) & (d.time.dt.hour == 14) & (d.time.dt.minute < 30)]
        if len(d):
            out[s] = float(d.c.iloc[-1])
    if PL.now_vn().strftime("%H:%M") >= "14:30":
        cache.write_text(json.dumps(out))
    return pd.Series(out, dtype=float)


def snapshot(names, base, stamp):
    """Save the whole price board and return the signal. Raises if the board shows no auction movement."""
    j = F.req("POST", PL.BOARD, json={"symbols": names})
    (PL.LIVE / f"board_{stamp}.json").write_text(json.dumps(j))
    ind = pd.Series({x["listingInfo"]["symbol"]: x["matchPrice"].get("matchPrice") for x in j}, dtype=float)
    a = np.log(ind / base).replace([np.inf, -np.inf], np.nan).dropna()
    if len(a) < 50 or (a != 0).mean() < 0.2:
        raise RuntimeError(f"board shows no expected prices ({len(a)} priced, {(a != 0).mean():.0%} moved)")
    return a - a.mean()


def ex_date_tomorrow(sym, day):
    j = F.req("GET", f"{F.IQ}/events?ticker={sym}&fromDate={day + pd.Timedelta(days=1):%Y%m%d}"
                     f"&toDate={day + pd.Timedelta(days=5):%Y%m%d}&eventCode=DIV,ISS&page=0&size=20")
    nxt = f"{day + pd.offsets.BDay(1):%Y-%m-%d}"
    return any((e.get("exrightDate") or "")[:10] == nxt for e in j["data"]["content"])


def ask(sym, side):
    PL.use_live()
    now = PL.now_vn()
    names = PL.members(now)
    if sym not in names:
        sys.exit(f"{sym} is not in this month's list of liquid stocks: NO ADVICE.")
    if ex_date_tomorrow(sym, now):
        sys.exit(f"{sym} goes ex-dividend or ex-rights tomorrow: NO ADVICE.")
    if not "14:30" <= now.strftime("%H:%M") < "14:45":
        sys.exit("It is not the closing auction (14:30-14:45 Vietnam time). No advice outside it.\n"
                 "To replay a past day add: --date YYYY-MM-DD")
    base = p1430(names, now)
    try:
        x = snapshot(names, base, f"{now:%Y%m%d_%H%M%S}")
        sig, hit, src = x[sym] * 1e4, sym in lowest_tenth(x), "board"
    except (RuntimeError, KeyError) as e:
        print("Could not read expected prices:", e)
        px = float(input(f"Type the expected matching price of {sym} in VND from your broker screen: "))
        cut = json.loads((HERE / "results" / "summary.json").read_text())["typical_signal_cutoff_bp"]
        sig, src = np.log(px / base[sym]) * 1e4, "typed"
        hit = sig <= cut          # rough: uses the backtest's typical cut-off and assumes the market did not move
    words(sym, side, hit, sig, f"expected price, {now:%H:%M}" + (", rough typed check" if src == "typed" else ""))
    row = pd.DataFrame([{"date": f"{now:%Y-%m-%d}", "time": f"{now:%H:%M:%S}", "sym": sym, "side": side,
                         "triggered": hit, "signal_bp": round(sig, 1), "source": src}])
    row.to_csv(LOG, mode="a", header=not LOG.exists(), index=False)


def record():
    PL.use_live()
    day = PL.now_vn()
    names = PL.members(day)
    while PL.now_vn().strftime("%H:%M") < "14:30":
        time.sleep(20)
    base = p1430(names, day)
    for slot in SLOTS:
        if PL.now_vn().strftime("%H:%M") > slot:
            print(slot, "already passed; not recorded")
            continue
        while PL.now_vn().strftime("%H:%M") < slot:
            time.sleep(5)
        try:
            x = snapshot(names, base, f"{day:%Y%m%d}_{slot.replace(':', '')}")
            (PL.LIVE / f"signal_{day:%Y%m%d}_{slot.replace(':', '')}.json").write_text(x.to_json())
            print(slot, "saved; triggered:", ", ".join(sorted(lowest_tenth(x))) or "none")
        except RuntimeError as e:
            print(slot, "NOT saved:", e)


def settle(date):
    day = pd.Timestamp(date)
    if day < PL.PAPER_START:
        sys.exit(f"the live record starts {PL.PAPER_START.date()}")
    PL.use_live()
    names = PL.members(day)
    for s in names:
        d = F.bars(s, "ONE_MINUTE", 2000)
        if d is not None:
            d.to_csv(PL.LIVE / "minute" / f"{s}.csv.gz", index=False)
        j = F.req("GET", f"{F.IQ}/events?ticker={s}&fromDate={day:%Y%m%d}&toDate={PL.now_vn() + pd.Timedelta(days=10):%Y%m%d}"
                         "&eventCode=DIV,ISS&page=0&size=50")
        (PL.LIVE / "events" / f"{s}.json").write_text(json.dumps(j["data"]["content"]))
    X = PL.eligible(day, names)
    adj = X.on - X.on.mean()
    final = lowest_tenth(X.a - X.a.mean())
    rows = []
    for slot in SLOTS:
        f = PL.LIVE / f"signal_{day:%Y%m%d}_{slot.replace(':', '')}.json"
        if not f.exists():
            continue
        hit = [s for s in lowest_tenth(pd.Series(json.loads(f.read_text()))) if s in adj.index]
        if hit:
            rows.append({"date": date, "slot": slot, "n": len(hit), "gain_adj_bp": adj[hit].mean() * 1e4,
                         "gain_raw_bp": X.on[hit].mean() * 1e4, "overlap_with_final": len(final & set(hit)) / len(hit)})
    if not rows:
        sys.exit("no recorded expected-price list for that day")
    new = pd.DataFrame(rows).round(2)
    old = pd.read_csv(SCORE) if SCORE.exists() else new.iloc[:0]
    out = pd.concat([old[old.date != date], new])
    out.to_csv(SCORE, index=False)
    print(new.to_string(index=False))
    for slot, z in out.groupby("slot"):
        g = z.gain_adj_bp
        t = g.mean() / (g.std() / np.sqrt(len(g))) if len(g) > 2 else np.nan
        print(f"{slot}: {len(g)} days, mean {g.mean():.1f} bp, t {t:.1f}  (mark: 60 days, > 10 bp, t >= 2)")


def replay(sym, side, date):
    day = pd.Timestamp(date)
    P, cal = A.load_panel()
    names = sorted(A.universe(P, cal)[day.to_period("M")])
    if sym not in names:
        sys.exit(f"{sym} is not in that month's list: NO ADVICE.")
    X = PL.eligible(day, names)          # drops ex-date nights, needs the next open
    if sym not in X.index:
        sys.exit(f"{sym}: excluded that day (missing price or ex-date): NO ADVICE.")
    x = X.a - X.a.mean()
    hit = sym in lowest_tenth(x)
    words(sym, side, hit, x[sym] * 1e4, f"REPLAY {date}, final auction price, not available in real time")
    print(f"What happened next: the open was {X.on[sym] * 1e4:+.0f} bp from that close (market {X.on.mean() * 1e4:+.0f}).")


def main(argv):
    if argv[:1] == ["record"]:
        return record()
    if argv[:1] == ["settle"] and len(argv) == 2:
        return settle(argv[1])
    date = None
    if "--date" in argv:
        i = argv.index("--date"); date = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    sym = (argv[0] if argv else input("Which stock (for example VNM)? ")).strip().upper()
    side = (argv[1] if len(argv) > 1 else input("Are you planning to buy or sell? ")).strip().lower()
    if side not in ("buy", "sell"):
        sys.exit("please answer buy or sell")
    replay(sym, side, date) if date else ask(sym, side)


if __name__ == "__main__":
    main(sys.argv[1:])
