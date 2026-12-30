# Edge 21, low volatility on HOSE: **PASS on the registered gates, and fragile**

Hold the fifth of eligible stocks with the least volatile daily returns over the past year, monthly. 180 months to
2026-11; median 145 eligible names. Rules: [RULES.md](RULES.md) (31cd801, before any return).

**Read this first.** Most of the alpha is from 2011-2019. It is not shown in the second half, since 2023, or with a
4% risk-free rate, and the basket did not clearly earn more than equal weight. What it did was lose less.

| pass gate (alpha per month, 15.4 bp costs) | value | |
|---|---|---|
| 1. Alpha > 0, t >= 2 | +0.44%, t 2.50 (beta 0.55) | pass |
| 2. Alpha > 0 in both halves | +0.75% / +0.13% | pass |
| 3. Alpha > 0 at 40 bp | +0.41% (t 2.34) | pass |
| 4. Alpha > 0 without the 5% of months where it beat equal weight most | +0.26% | pass |

## How fragile
| cut | alpha per month |
|---|---|
| First half, 2011-11 to 2019-04 | +0.75% (t 3.1) |
| **Second half, 2019-05 to 2026-10** | **+0.13% (t 0.5)** |
| Since 2023 (46 months) | +0.39% (t 1.4) |
| Without the best months | +0.26% |
| At 40 bp round trip | +0.41% (t 2.3) |
| With a 4% a year risk-free rate | +0.29% (t 1.6) |
| Raw excess over equal weight (not alpha) | +0.09% (t 0.3) |

- By year the basket lagged equal weight badly in strong markets (2020, 2021, 2023) and led in falling ones.
- Yearly growth 9.4% against 6.2%; Sharpe 0.65 against 0.36; worst fall 26% against 49%.
- Lowest-beta fifth (information): -0.15% (t -0.7). The result is specific to sorting on volatility.

## Blind rebuild
Built from the rules by a separate agent: all four gates pass, **+0.50% (t 2.90)**, halves +0.84% / +0.14%, 40 bp
+0.47%, without the best months +0.33%. With a 4% rate: +0.34% (t 2.0) and second half **-0.03%**.

## A bug fixed after the first run
Cheap HNX stocks passed my HOSE test by price rounding (834 eligible stock-months). The first run showed +0.56%
(t 3.14), halves +0.91% / +0.21%. The fix (dated note in RULES.md) weakened the result; both runs pass.

## Price adjustment
| price series | alpha | t | second half |
|---|---|---|---|
| Registered (chained from exchange reference) | +0.44% | 2.5 | +0.13% |
| Vietcap's own adjusted closes | +0.62% | 2.5 | +0.07% |
| Vendor reference field | +0.43% | 2.2 | +0.22% |
| Unadjusted (dividends and splits left out; not a valid return) | +0.08% | 0.4 | -0.28% |

The result needs dividends counted, which is expected for steady payers, and two independent adjustments agree.

## Other checks (post hoc, `results/posthoc.csv`)
Daily moves clipped to the 7% limit: +0.43% (t 2.5). Adding last month's market return, for stale prices: +0.44%
(t 2.5). Only stocks trading at least VND 10bn a day (161 months): +0.58% (t 2.7).

## Limits
History already seen by earlier projects; no untouched period. Prices begin 2010-10. A PASS here is not a reason to
trade it. It would need a forward record.
