# RULES: drift after a cash dividend notice (HOSE)

Written and pushed before any edge 11 return was computed. **I had already seen edge 5's result on the same
events**: it passes its registered rule, but only through the weighting of quiet days, and a first run on
2022-09 to 2026 alone was a KILL. No tuning after a fail.

**Question:** does buying right after a cash dividend notice become public beat the market over the next 10
sessions, after costs? (Source claim: announcement returns are mostly positive, with leakage before the
notice. Not verified or read.)

## Same as edge 5 (`../edge05_dividend_runup/RULES.md`, including its amendment)
Data and 2026-11-17 cut-off; universe; eligibility (VND 1bn median over 60 sessions, with the adjusted-price
proxy before 2022-09-15); merging of same ticker and ex-date; `publicDate < exrightDate <= publicDate + 90
days`; benchmark; costs (15.4, 30, 40 bp); ceiling, floor and missing-bar handling; code.

## Trade
- **Entry:** close of the first session strictly after `publicDate`, eligible and traded that session.
- **Exit:** close 10 sessions later.
- **Excluded:** notices whose ex-date session is on or before the scheduled exit, so this does not repeat
  edge 5. The ex-date is in the notice, so this is known at entry.

## Portfolio series (the one change from the brief)
Each open position has weight **1 / max(number open, 5)**; the rest is cash with zero excess. Reason: edge 5's
equal weighting gives a single open position the whole series on quiet days, which is where its gain came from.
Five positions also roughly fits a VND 40-50 million account in 100-share lots.

## Pass (all four, on the monthly series, as edge 5)
1. Mean above 0 with Newey-West (6 lags) t of at least 2. 2. Above 0 in each half of the months.
3. Above 0 at 30 and 40 bp. 4. Above 0 without the best 5% of months.
Otherwise **KILL**. Under 100 trades: **NO VERDICT**.

## Information only
Stock dividends and bonus shares; 5 and 20 sessions (same exclusion rule at that length); the 10 sessions
ending at the last close before `publicDate` (leakage, not tradable); edge 5's equal-weight series; mean
excess per trade with a month-clustered t.

## Note on the event
`publicDate` is the exchange's record-date notice. The company may have announced the dividend itself earlier
(for example after its general meeting), and that is not tested here.

## Amendments
1. **Traded value (made AFTER the first result, which stays in `results/run1_*`).** Inherits edge 5's
   amendment 2: VCI's `accumulatedValue` is 50-200 times too small from 2022-09-15 to 2024-07-19, so adjusted
   close x volume is used before 2024-07-22.
