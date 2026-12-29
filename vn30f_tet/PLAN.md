# Tet 2027 paper trade (one page)

**On hold:** [VALIDATION.md](VALIDATION.md) finds the result not concrete. Review it first.

**Paper only. No broker connection, no orders.** Evidence and limits: [REPORT.md](REPORT.md).

## Trade
| | |
|---|---|
| Buy (paper) | close of **Wed 2027-01-27** |
| Sell (paper) | close of **Wed 2027-02-03** |
| Contract | VN30F2702 (Feb 2027, expires 2027-02-18) |
| Size | 1 contract (about 185m VND notional at 1,850; margin from about 31m VND, brokers ask more) |

Dates assume the market is closed 4-10 Feb 2027 (government holiday schedule, press reports).
**Before 2027-01-20**, check the HOSE/HNX notice; if it differs, run
`python3 vn30f_tet/tet2027.py --closed FIRST:LAST` and update `paper_log.csv`.

## Steps
1. `python3 vn30f_tet/tet2027.py [--equity VND --price P]`
2. 27 Jan: `python3 vn30f_tet/log_trade.py 2027 --entry <close>`; note the bid/ask at the closing auction.
3. 3 Feb: `python3 vn30f_tet/log_trade.py 2027 --exit <close> --worst <lowest close in between>`

## Costs
- 3.3 bp round trip (also tested: 2.3, 5.3). Slippage and margin financing not included.
- **Check the derivatives tax on your broker statement.** One press item found says 0.1% per
  transfer since 2026-07-01 and I could not establish the tax base. If it applies to full notional,
  cost is about 20 bp round trip higher. The verdict would still be PASS, but the 2019 trade would turn
  from +4 to about -16 bp.

## Past losses
| Measure (VN30F, 2018-2026) | bp of notional |
|---|---|
| Worst pre-Tet trade, net | **+4** (no losing trade in 9; do not expect this to last) |
| Worst close during a pre-Tet trade | -205 (2022) |
| Worst intraday low during a pre-Tet trade | -460 (2018) |
| Worst pre-Tet window on VN-Index, 2003-2017 | -175 |
| Ordinary 5-day windows: 1-in-20 / 1-in-100 / worst | -533 / -889 / -1702 |

Size for the last line, not the first: -1702 bp on one contract at 1,850 is about 31m VND.

## When to stop (fixed now, before any forward trade)
1. Any one Tet with net below **-530 bp**: stop.
2. Two losing Tets in a row: stop.
3. After Tet 2029 (3 paper trades): stop if their mean net is not above 0.
4. No price stop inside the trade; none was tested.

Passing these does not prove the effect. Real money needs a separate decision.
