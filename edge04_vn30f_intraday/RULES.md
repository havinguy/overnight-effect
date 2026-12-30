# Edge 4: intraday noise-band breakout on VN30F, pre-registered rules

Written 2026-12-30, before any return of this strategy was computed. No tuning after a fail.

## What was already known on this sample
- Late-day momentum (PR #8): following the day's direction 14:00-14:45 on big-move days, gross +11.6 bp, net +7.3 bp at
  4.3 bp (t 1.956, KILL), most of it in 2020-21; also positive gross (+5.1 bp) on other days.
- Lead-lag (PR #12): following a large 1-minute VN30F move for 5 minutes, gross +1.8 bp, net -1.5 bp at 3.3 bp (KILL).
- So some intraday momentum in VN30F was already suspected. This is **not** a clean out-of-sample test.

## Source of the idea
Zarattini, Aziz and Barbon (2024), an intraday momentum rule on SPY, as described in the request and from general knowledge
of the paper. It was not re-read for this study. Machine-learning versions were set aside: one fixed rule, no training.

## Data
- `VN30F1M`, DNSE 1-minute bars (5-minute on a date with none), stamped at their start, Vietnam time. 2018-08-13 to
  **2026-11-17**. VCI/VNDirect daily bars only define the trading calendar.
- Previous close = the previous trading day's 14:45 bar close of the same contract: on the first trading day after expiry
  (third Thursday, or the trading day before a holiday) it is `VN30F2M`'s.

## Rule
- `O` = open of the day's first bar stamped 08:45-09:05. `P(T)` = close of the last bar stamped in [T-5 min, T).
- Check times T: 09:30, 10:00, 10:30, 11:00, 13:30, 14:00. (11:30 and 13:00 are left out: the next fill would straddle lunch.)
- `sigma(T)` = mean of `|P(T)/O - 1|` over the previous 14 days that have both.
- Upper = `max(O, C_prev) * (1 + sigma(T))`; lower = `min(O, C_prev) * (1 - sigma(T))`.
- At each T the target position is +1 if `P(T)` > upper, -1 if `P(T)` < lower, else 0 (so a position closes when a check is
  back inside the range, and can reverse). One contract.
- A change is filled at the open of the first bar stamped in [T, T+5 min). If `P(T)` or that bar is missing, nothing changes.
- Any open position is closed at the open of the first bar stamped in [14:29, 14:30); on 5-minute days at the close of the
  14:25 bar. If missing, at the close of the last bar before 14:30. Nothing is held into the auction or overnight.
- A day without `O`, `C_prev` or 14 earlier days is not in the sample.

## Costs
Per round trip: 2.2 bp of price (exchange fee, clearing fee, tax; **no broker commission**) plus one tick (0.1 point) of
slippage on each side, applied in points at the actual price. That is about 3.2 bp near 2,000 points and more at low prices;
it is used instead of a flat 3.2 bp because a tick is a fixed number of points.

## Measure and verdict
Daily return = sum over the day's trades of net return on notional (0 on a day without trades).
**PASS only if all hold, otherwise KILL:**
1. mean daily net return > 0 with Newey-West t >= 2.0 (lags = floor(4 (n/100)^(2/9)));
2. mean > 0 in both halves (sample days split into two equal counts);
3. mean > 0 with two ticks of slippage a side;
4. mean > 0 after removing the best 5% of sample days (by daily net return);
5. more than half of calendar years (part years included) have a positive sum.

## Information only (cannot change the verdict)
Long side only; range 1.5 times wider (1.5 sigma); checks every 15 minutes (09:15 to 11:15 and 13:15 to 14:15); expiry days
left out; DNSE commission of VND 1,000 per side added; fills one minute later (first bar in [T+1, T+6)).

## Money
Worst fall of one contract's cumulative net profit in VND (100,000 VND per point), against an account of VND 40-50 million.
Paper only. No broker connection or orders.
