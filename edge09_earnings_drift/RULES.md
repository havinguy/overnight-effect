# Edge 9: drift after earnings reports on HOSE. Rules fixed before any result (2026-12-30)

Source claim (from the user's list, **unverified**): Ho, Nguyen and Tran (Research in International Business and
Finance, 2024) document this drift in Vietnam; size not retrieved, costs not tested.

## Already seen on this sample
Other studies in this repository used HOSE prices for overlapping years (overnight returns 2011-2026, closing auction
2024-2026) and other sessions tested accounting scores and baskets on HOSE (2012-2026). I have not looked at any
earnings surprise against returns.

## Data (cut-off 2026-11-17)
- Prices: HOSE daily quote report, every HOSE stock on each date from 2018: unadjusted close, reference price,
  ceiling, floor, matched value. Daily return = close / reference price - 1 (the reference is adjusted on ex-dates).
- Accounts: Vietcap quarterly statements from 2018: net profit to parent shareholders (`isa22`, else `isa20`),
  paid-in capital (`bsa80`), publication date.

## Rules
- **Known date D:** the publication date if it is after the quarter end and within 150 days; otherwise the deadline
  (45 days after quarter end for Q1-Q3, 90 days for Q4).
- **Liquid universe:** top 100 HOSE stocks by median matched value over the 60 sessions before D, traded on at least
  40 of them. (Benchmark membership is reset monthly on the same rule.)
- **Surprise:** (net profit, quarter q) - (quarter q-4), divided by market value: shares (paid-in capital of quarter
  q-1 / VND 10,000) x close on the last session before D.
- **Signal:** surprise at or above the 80th percentile of the previous 100 universe reports known before D.
- **Entry:** close of the first session after D. If that close is at the ceiling or the stock does not trade, try the
  next session, at most 5 sessions, else skip.
- **Exit:** close 40 sessions after entry; if at the floor or not traded, the next session until it can be sold.
  A stock that leaves HOSE is sold at its last close. T+2 is met by construction.
- **Benchmark:** equal-weight liquid universe, compounded over the same sessions.
- **Costs:** 25.4 bp a round trip (15.4 bp plus 5 bp slippage a side); stress 40 bp.
- **Net excess per trade** = stock return - cost - benchmark return.

## Pass, all needed; otherwise KILL
1. Mean net excess above zero with t at least 2, clustered by entry quarter.
2. Positive in both halves (trades split at the median entry date).
3. Positive at 40 bp.
4. Positive without the best 5% of trades.

Information only, cannot change the verdict: holding 20 and 60 sessions; the bottom fifth (at or below the 20th
percentile). No tuning after a fail.

## Known weaknesses, stated before results
Statements are as Vietcap shows them today, so later restatements leak into past surprises. The publication date may
be that of a reviewed or revised version, which would enter late.
