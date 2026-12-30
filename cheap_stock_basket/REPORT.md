# Cheap (low price-to-book) stocks on HOSE

## Verdict: KILL, on all four pass marks

The cheapest fifth by price to book did worse than holding every eligible stock. No signal script or paper plan.

161 months (June 2013 to 2026-11-02), 14 May rebalances, 15 to 54 stocks, 15.4 bp round trip, sale money reused once settled.

| pass mark | needed | result |
|---|---|---|
| monthly excess over equal weight, Newey-West t | >= 2 | **-0.24%**, t **-0.64** (95% CI -0.99 to +0.50) |
| excess positive in both halves | both > 0 | **-0.41% / -0.08%** |
| Sharpe above VN-Index | higher | **0.22** vs 0.56 |
| excess without its 12 best months | > 0 | **-1.07%** |

| | cheap basket (net) | equal weight (net) | VN-Index (price only) |
|---|---|---|---|
| annual return | 2.1% | 7.7% | 9.3% |
| value of 1 unit at the end | 1.32 | 2.70 | 3.31 |

![Value of 1 unit from June 2013](results/chart_value.png)

![Cheapest fifth minus equal weight by holding year](results/chart_by_year.png)

## The starting point does not say what was assumed
Huang, Liu and Shu (2023) was read where it concerns value (not cover to cover). It finds **no significant value effect for
book-to-market** (long-short +0.14% a week, t 1.02; regression t 0.34). Its value effect comes from earnings-to-price. So this
result does not contradict the paper. Its test also differs: long-short, weekly, value-weighted, HOSE and HNX, no costs.

## Other cuts (information only; `results/variants.csv`)
| variant | excess %/month | t |
|---|---|---|
| 30 bp (ACBS) / 40 bp | -0.25 / -0.25 | -0.65 / -0.66 |
| 10 / 20 / 30 cheapest | -0.62 / -0.48 / -0.29 | -0.81 / -0.91 / -0.71 |
| cheapest 30% | -0.15 | -0.49 |
| banks, insurers, brokers left out | -0.30 | -0.73 |
| size terciles: small / mid / large | -0.38 / -0.07 / +0.21 | -0.63 / -0.15 / 0.74 |
| latest share count x latest price factor | -0.25 | -0.66 |
| highest earnings-to-price fifth (the paper's measure) | -0.02 | -0.10 |
| no write-offs | -0.16 | -0.45 |

- **Random baskets:** 91% of 1,000 random baskets of the same size did at least as well.
- **VND 50 million, 100-share lots:** a median 29 of 30 or so target stocks can be bought (15 to 50). Excess -0.39% (t -1.19);
  the account ends near VND 60m (1.4% a year).
- By year: `results/by_year.csv`, `results/by_holding_year.csv`.

## Checks
- **Separate rebuild** from RULES.md: -0.18% (t -0.48), all four fail. 457 picks in common; 3 differ. Most of the return gap
  is delisting: the rules said "as in the earlier projects" without spelling out the -100% write-off, and the rebuild did not
  apply one. My no-write-off run (-0.16%) is close to its figure.
- **Look-ahead review:** nothing that could change the verdict.

## What is questionable
- **Stale accounts in 2016.** CafeF lacks financial year 2015 for most firms, so May 2016 ranks most stocks on December 2014
  balance sheets. That holding year was the worst (-34 points). Without it: -0.04% (t -0.12), all four still fail.
- **Write-offs matter for the level.** Delisted names with no later price are written off (19% of the final basket value). Some
  with only CafeF fallback data may have traded elsewhere afterwards (not checked).
- **A bad share count** (KBC, 2020 annual file, about 80 times too small) put KBC in the 2021 basket. Correcting it changes
  nothing to two decimals.
- **Possible April-March firms** (CMG, TCH, ITD; from the reviewer's background knowledge, not confirmed here) would be dated
  three months early. Removing them: -0.29% (t -0.75).
- **Stock dividends around year-end** can make a few stocks look cheaper than they were (2 picks suspected).
- **Missing statements** appear as zero equity or capital (some insurers and brokers), so those stocks are left out.
- Balance sheets are as shown in 2026, so restatements cannot be ruled out. Not a fresh sample (see RULES.md). No
  market-impact test or dividend tax.

The reruns for the 2016 year, KBC and April-March are in `results/sensitivity.json` (added after the results).

## Reproduce
Price snapshot as in PR #9 and statements as in PR #15. Then `coverage.py`, `run.py`, `sensitivity.py`, `charts.py`.
No vendor prices or statements are committed.
