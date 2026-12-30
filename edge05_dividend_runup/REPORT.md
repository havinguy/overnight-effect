# Edge 5: buying before a cash dividend's ex-date (HOSE)

## Verdict: PASS on the registered rule, but fragile. Paper only.
The four registered marks are met. The average trade is not reliably profitable.

| Monthly series, 2008 to 2026-11 | Result |
|---|---|
| Trades; months | 1,253; 224 |
| Mean monthly excess at 15.4 bp; Newey-West t | +0.98%; 2.42 |
| First half; second half | +1.76%; +0.20% |
| At 30 bp; at 40 bp | +0.63%; +0.39% |
| Without the best 5% of months | +0.16% |
| **Per trade: mean; median; share positive** | **+0.15%; -0.13%; 48%** |
| Per trade, month-clustered t (not a gate) | 1.1 |

## What is questionable
- **The series flatters it.** Days with one open position carry the full weight and supply the gain. With fixed
  capital slots (rebuild's diagnostic, earlier data: about 1-2% a year, t = 1.2) it is not significant.
- **Second half is weak:** +0.20% a month, and -0.21% at 30 bp.
- **Depends on choices.** Removing the no-buy-at-ceiling rule gives KILL (t = 1.9). A VND 0.5bn floor on the
  pre-2024 proxy also gives KILL (t = 1.8).
- **Two data repairs after results.** VCI's traded value is empty before 2022-09-15 and 50-200 times too small
  to 2024-07-19, so adjusted close x volume stands in before 2024-07-22 (RULES.md, amendments). That proxy
  depends on later payouts, a look-ahead whose size is not measurable here.
  Runs: 238 trades KILL (t = 0.76, broken filter), 1,104 PASS, 1,253 PASS.
- **Ex-date:** VCI shows the final date; a postponed one would look known early. Notice dates matched HOSE's in
  a sample: never later than VCI's `publicDate`.
- **Survivorship:** some delisted names have no VCI history. HOSE membership is taken from its news feed.

## Information only
Against the VN-Index +0.53% a month (t = 1.3). Top third by yield +1.03% (t = 3.3; yield uses the proxy price).
Stock dividends and bonus shares -0.57%. Holding through the ex-date with 5% tax: +1.91% a month but only
+0.08% per trade, the same weighting effect. None of these can be traded on without a new test.

## Checks
A separate agent rebuilt it from RULES.md: 1,250 trades, +0.99%, t = 2.43, PASS, and audited for look-ahead.
Files: `results/events.csv`, `results/monthly.csv`, `results/variants.csv`; earlier runs `run1_*`, `run2_*`.
Reproduce: `python3 fetch.py events && python3 fetch.py prices && python3 backtest.py` (needs the insider
study's HOSE news cache).
