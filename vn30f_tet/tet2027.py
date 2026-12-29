"""Paper-trade dates and size for Tet 2027. Prints only: no broker connection, no orders, no network.

  python3 vn30f_tet/tet2027.py
  python3 vn30f_tet/tet2027.py --equity 1000000000 --price 1850
  python3 vn30f_tet/tet2027.py --closed 2027-02-05:2027-02-10     # if the exchange notice differs

The default closure (4-10 Feb 2027) is the government holiday schedule as reported by the press.
No HOSE/HNX notice had been found on 2026-12-29: CHECK THE NOTICE and pass --closed if it differs.
"""
import argparse
import datetime as dt
import math

MULTIPLIER = 100_000          # VND per index point
MARGIN = 0.17                 # VSDC initial margin as reported by press; brokers add on top
STRESS = 0.17                 # worst ordinary 5-session VN30F window 2018-2026, rounded


def third_thursday(y, m):
    first = dt.date(y, m, 1)
    return first + dt.timedelta(days=(3 - first.weekday()) % 7 + 14)


def plan(closed_from, closed_to):
    closed = {closed_from + dt.timedelta(days=k) for k in range((closed_to - closed_from).days + 1)}
    is_session = lambda d: d.weekday() < 5 and d not in closed

    def prev(d):
        d -= dt.timedelta(days=1)
        while not is_session(d):
            d -= dt.timedelta(days=1)
        return d

    exit_ = prev(closed_from)
    entry = exit_
    for _ in range(5):
        entry = prev(entry)

    def expiry(y, m):
        d = third_thursday(y, m)
        return d if is_session(d) else prev(d)

    y, m = exit_.year, exit_.month
    if expiry(y, m) <= exit_:
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return entry, exit_, f"VN30F{y % 100:02d}{m:02d}", expiry(y, m)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--closed", default="2027-02-04:2027-02-10", help="first:last day of the Tet closure")
    ap.add_argument("--price", type=float, help="VN30F price, for notional and margin")
    ap.add_argument("--equity", type=float, help="paper account size in VND; needs --price")
    ap.add_argument("--max-loss", type=float, default=0.05, help="share of equity lost in the stress move (0.05)")
    a = ap.parse_args()
    lo, hi = (dt.date.fromisoformat(x) for x in a.closed.split(":"))
    entry, exit_, contract, exp = plan(lo, hi)
    print(f"Closure assumed : {lo} .. {hi}  (verify against the HOSE/HNX notice)")
    print(f"ENTRY (paper buy at the close) : {entry} {entry:%A}")
    print(f"EXIT  (paper sell at the close): {exit_} {exit_:%A}")
    print(f"Contract: {contract} (expires {exp}); by the 2027 exchange code, check the symbol on your screen")
    size = 1
    if a.price and a.equity:
        size = math.floor(a.equity * a.max_loss / (a.price * MULTIPLIER * STRESS))
    print(f"SIZE: {size} contract(s)" + ("" if a.price and a.equity else " (default; pass --equity and --price to size)"))
    if a.price:
        n = a.price * MULTIPLIER * size
        print(f"Notional {n:,.0f} VND; minimum margin {n * MARGIN:,.0f} VND; "
              f"{STRESS:.0%} stress loss {n * STRESS:,.0f} VND")
    if size == 0:
        print("Size 0: the account is too small for this loss limit. Do not take the trade.")


if __name__ == "__main__":
    main()
