# Edge 13: cash-and-carry when VN30F is rich. Rules fixed before any trade return was computed

## Idea
When VN30F1M closes well above the VN30 index, short one front-month contract, buy the same VND value of
ETF E1VFVN30, and close both at expiry. Paper only; no orders.

## Data (cut-off 2026-11-17)
- VN30F1M close: ../results/level_c_equity_curves.csv + futures_roll_gap_inserted_rows.csv.
- VN30 index and E1VFVN30 close: VNDirect dchart (data/vnd_<symbol>.json, same files as edge 3, not committed).
- Calendar: dates present in all three. Expiry = third Thursday of the month, or the last session before it.
  Only expiries on or before the cut-off.
- 2020-05-21 is a bad futures bar and an expiry day: it gives no signal, and trades due that day exit (both
  legs) at the 2020-05-20 close.

## Main rule
- Signal at close t: F1M(t)/VN30(t) - 1 >= 0.40%, and at least 5 sessions after t up to and including expiry.
- Enter both legs at the close of the NEXT session. Exit both at the close of the last trading day.
- One position at a time (a signal while a position is open is ignored).

## Return per trade (per unit of VND value of one leg)
net = (F_in - F_out)/F_in + (ETF_out/ETF_in - 1) - ETF cost - futures cost - margin fee
- ETF cost 2.7 bp buy + 12.7 bp sale. Futures 3.2 bp round trip.
- Margin fee: VND 100,000 once per trade (a trade lasts under a month) = 1/F_in (multiplier VND 100,000).
- Stress: ETF 40 bp and futures 6.4 bp, each for the whole round trip; margin fee unchanged.
- Cash earns nothing.

## Pass (all)
1. mean net > 0 with t >= 2, standard errors clustered by expiry month;
2. mean net > 0 in both halves (equal trade counts in time order; an odd extra trade goes to the second);
3. mean net > 0 at stress cost;
4. mean net > 0 without the best 5% of trades (rounded up, at least one).
Fewer than 30 trades: NO VERDICT. No tuning after a fail.

## Information only, never decides
Triggers 0.25% and 0.75%; the VN30 index instead of the ETF (same costs); futures leg settled at the VN30
close instead of the futures close (rough proxy for final settlement); hurdle of 5% a year on capital of
1.2 x leg value (ETF in full + 20% margin); trades by year; capital for one contract vs VND 40-50 million.

## Already seen before writing this
- Repo basis work (C13, C14, futures_basis_*): futures overnight return, basis changes, expiry behaviour.
- Edge 3, same data: futures-minus-index basis on roll days (typically about 0.2% either way, with premiums
  near 2% in mid-2018 and 3.6% on a far contract in Jan 2021); discount earned about +1% a year on average;
  E1VFVN30 beat the price index by about 1% a year net of fees and has some days far from the index.
- Not seen: how many signals this rule gives, or any return of this trade.
