# Loser-rebound basket on HOSE

## Verdict: KILL, on all four pass marks

Recent losers did not rebound. They kept lagging. No signal script or paper-trading plan was built.

171 months (first trade August 2012, last period ends 2026-11-02), about 19 names at a time, 40 bp round trip.

| pass mark | needed | result |
|---|---|---|
| monthly excess over equal weight, Newey-West t | >= 2 | **-1.71%**, t **-5.36** (95% CI -2.34 to -1.09) |
| excess positive in both halves | both > 0 | **-1.68% / -1.75%** |
| Sharpe above VN-Index | higher | **-0.33** vs 0.60 |
| excess without its 12 best months | > 0 | **-2.31%** |

| | loser basket (net) | equal weight (net) | VN-Index (price only) |
|---|---|---|---|
| annual return | -13.8% | 7.8% | 10.5% |
| worst fall, month-end to month-end | -92% | -50% | -43% |

![Value of 1 unit: the loser basket falls to 0.13, equal weight ends 2.97, VN-Index 4.15](results/chart_value.png)

## The paper, and why this differs
Truong et al. (2023) reported losers beating winners by 1.80% and 2.17% in months two and three after ranking (HOSE 2004 to
mid-2021, 10 stocks a side, no costs, no skip). More than the abstract was read: the method section word for word, the
tables through a model-made summary of the page.

Here, before costs and after the verdict, the 10 losers **trailed** the eligible average by 1.2% in month two (t -3.3) and
1.7% in month three (t -4.3).

![Losers minus the eligible average, months 1 to 6 after ranking: -2.1, -1.2, -1.7, -0.8, -0.2, -1.1 percent](results/chart_by_month.png)

- **Not price errors:** 1 loser pick in 1,680 had a move beyond 12% in its ranking month; dropping such picks changes nothing.
- **Possibly the liquidity floor** (a post-hoc check, not a result): with no floor, over 2010 to mid-2021, losers edged past
  winners by 0.35% and 0.20% in months two and three, t below 0.5. That points to any rebound sitting in stocks too thin to
  trade, but the check does not reproduce the paper's numbers, and its sample and return measure also differ.

## Robustness (nothing turns it around; `results/variants.csv`)
| variant | excess %/month | t |
|---|---|---|
| 20 bp / 60 bp | -1.64 / -1.79 | -5.1 / -5.6 |
| 5 / 20 losers per cohort | -2.43 / -1.15 | -5.8 / -5.5 |
| no skipped month | -2.09 | -6.8 |
| 3-month ranking | -2.04 | -4.7 |
| hold 1 / 3 months | -1.69 / -1.45 | -5.0 / -5.1 |
| buys 2 sessions late / trade at s+2 | -1.81 / -1.71 | -5.3 / -5.3 |
| size terciles: small / mid / large | -1.26 / -0.57 / -0.82 | -4.8 / -2.8 / -3.8 |
| no write-offs | -1.58 | -4.9 |

The basket did worse than all 1,000 random-cohort placebos (their mean -0.24%/month, from trading and cost drag).

## Cheapest retail cost: 15.4 bp round trip (added after the verdict, not part of the rules)
2.7 bp a side plus the 0.1% tax on sales, so 2.7 bp on buys and 12.7 bp on sales, charged to the basket and to equal weight.
The registered verdict stays at 40 bp. All four pass marks also fail here (`results/cheap_cost.json`).

| | excess %/month (t) | halves | Sharpe vs VN-Index | without 12 best | basket a year |
|---|---|---|---|---|---|
| 40 bp (registered) | -1.71 (-5.36) | -1.68 / -1.75 | -0.33 vs 0.60 | -2.31 | -13.8% |
| 15.4 bp, sale money reused the same day | -1.62 (-5.10) | -1.60 / -1.64 | -0.29 vs 0.60 | -2.21 | -12.5% |
| 15.4 bp, buys wait 2 sessions for the cash | -1.71 (-5.02) | -1.70 / -1.72 | -0.36 vs 0.60 | -2.33 | -13.7% |

The basket reuses sale money the same day. DNSE's help page lists 12.5% a year for that advance, about 0.07% of the amount
for two calendar days, and the second row does **not** charge it. Waiting for settlement avoids the fee (third row) but does
worse here. The 2.7 bp fee level was supplied with the request and matches the exchange's mandatory fee; I did not confirm it
on a broker's fee schedule.

## At VND 50 million with 100-share lots
- **Holdings:** given a fresh VND 50m at each rebalance, a median **14 of 19** target stocks can be bought (range 7 to 19).
  An equal slot is about VND 2.5m, so a share priced above about VND 25,000 does not fit in one lot.
- **Running account:** starting at VND 50m in 2012 and losing money, the account could fill only about half its targets over
  the whole period and ended near **VND 11.4m** (-9.8% a year). The rebuild, which rations cash differently, got 13.1m.
  *(Corrected 2026-12-30: the lot code rounded down twice, at the order and again at the fill; it first showed 10.7m. No other
  figure changes.)*
- HOSE's lot was 10 shares before 2021; 100 is used throughout, as asked.

## Checks
- **Separate rebuild** from RULES.md alone: -1.713%/month (mine -1.713%), t -5.53, all four fail.
- **Look-ahead review:** none found. It found one departure from the rules (a cash-short buy was dropped, not retried), now
  fixed; run 1 is in `results/variants_run1.csv` (-1.69%, t -5.24).

## What is questionable
- **The sample is not fresh.** The same data was used for the low-turnover study (see RULES.md).
- Rules were committed locally before any return, but **first pushed after** the results existed, so the public history does
  not prove the order.
- 21 codes have no price data; two more have data only after they left HOSE. Mostly departed names. For a loser basket,
  missing failed stocks would more likely flatter the result than hurt it (not tested).
- Writing a never-again-traded stock off at -100% overstates some mergers (PVF); removing write-offs leaves -1.58%.
- A few HOSE rows carry a wrong date, and 19 codes show a HOSE date span their record count does not support. Only one of
  those (VPL) was ever eligible, and it was never picked.
- The raw price used for the liquidity floor and lot cost is refreshed every half-year.
- No market-impact test. Dividend tax not modelled. The VN-Index has no dividends.

## Reproduce
The data snapshot (not in git) is the one built in `low_turnover_basket/` (PR #9). To rebuild it, run the `fetch_*.py`
scripts here (several hours; CafeF's `apiweb.cafef.vn` must be allowed), then `run.py`, `posthoc.py`, `fresh_size.py`, `charts.py`.
