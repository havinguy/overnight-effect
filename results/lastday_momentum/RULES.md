# Late-day momentum on VN30 futures: pre-registered rules

Written 2026-12-29, after the data quality checks (`data_qc.md`) and **before any strategy return was computed**.
Nothing below changes after the first run. A bug fix that makes the code match this text is allowed and must be logged in
`REPORT.md`. No parameter is tuned after a fail.

## Data
- Instrument: VN30 index futures, front month (`VN30F1M`, a continuous series).
- Primary source: DNSE chart endpoint, 1-minute bars. A date with no 1-minute bar at all uses DNSE 5-minute bars for that
  contract. Bars are stamped at their start, Vietnam time (UTC+7).
- Range: 2018-08-13 (first DNSE bar) to **2026-11-17** (frozen data boundary). August 2017 to August 2018 is not available.
- VCI (1-minute from 2023-09-11, daily) and VNDirect (daily) are checks only. No price is taken from them and no price is
  edited by hand.
- Trading calendar: union of the dates in the DNSE, VCI and VNDirect daily bars.

## Same contract on both days
- Expiry = third Thursday of the month, or the previous trading day if that is not a trading day.
- `VN30F1M` holds the next contract from the first trading day after expiry. On that day the previous close is taken from
  `VN30F2M` of the previous day (same contract). On all other days it is taken from `VN30F1M`.

## Main test
For trading day t:
1. `C` = close of the 14:45 bar (closing auction) on the previous trading day, same contract.
2. `P` = close of the last bar stamped in [13:50, 14:00), i.e. the price as of 14:00.
3. `s = P / C - 1`. If `C` or `P` is missing, day t has no signal.
4. Threshold = 75th percentile (linear interpolation) of `|s|` over the previous 250 days that have a signal, excluding t.
   No trade until 250 such days exist.
5. Trade if `|s| > threshold`. Direction = sign of `s`.
6. Entry = open of the first bar stamped in [14:00, 14:10). Exit = close of the 14:45 bar. If either is missing the trade is
   dropped and counted in the report.
7. Net return (bp) = `direction * (exit / entry - 1) * 10000 - 4.3`.

## Verdict
**PASS only if all four hold, otherwise KILL:**
1. mean net return per trade > 0;
2. t >= 2.0, Newey-West standard error on the trades in date order, lags = floor(4 (n/100)^(2/9));
3. mean net > 0 in both halves. Halves split the eligible days (signal and threshold both available) into two equal counts
   by date;
4. at least 100 trades.

One primary test, so no multiple-comparison adjustment. The plain t and a block-bootstrap 95% interval (blocks of 5 trades,
10,000 draws, seed 1) are reported alongside and do not gate.

## Robustness (reported only; cannot rescue a fail)
- Cost 2.3 bp and 6.3 bp.
- Exit at 14:30: close of the last bar stamped in [14:20, 14:30).
- Entry at 14:15: open of the first bar stamped in [14:15, 14:25). The signal is still measured at 14:00.
- Longs only; shorts only.
- Expiry days removed.
- By calendar year.
- Placebo: eligible days with `0 < |s| <= threshold`, same entry, exit and cost.

## Scope
Paper only. No broker connection, no orders.
