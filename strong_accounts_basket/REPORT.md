# Strong-accounts basket on HOSE

## Verdict: KILL, on all four pass marks

The 20 stocks with the best accounts did no better than holding every eligible stock. No signal script or paper plan.

89 months (first trade June 2019, last period ends 2026-11-02), 8 May rebalances, 15.4 bp round trip, sale money reused only once settled.

| pass mark | needed | result |
|---|---|---|
| monthly excess over equal weight, Newey-West t | >= 2 | **-0.05%**, t **-0.15** (95% CI -0.71 to +0.61) |
| excess positive in both halves | both > 0 | +0.13% / **-0.22%** |
| Sharpe above VN-Index | higher | **0.42** vs 0.48 |
| excess without its 12 best months | > 0 | **-0.93%** |

| | basket (net) | equal weight (net) | VN-Index (price only) |
|---|---|---|---|
| annual return | 8.3% | 9.4% | 8.3% |
| worst fall, month-end to month-end | -48% | -48% | -33% |

![Value of 1 unit from June 2019](results/chart_value.png)

![Basket minus equal weight by holding year](results/chart_by_year.png)

## Read this before the numbers
- **The sample is short, and a data hole is why.** CafeF lacks financial year 2015 for most firms, so May 2017 and May 2018
  cannot be scored (16% and 21% coverage) and the registered 90% rule starts in 2019, with 136 to 251 eligible stocks each May. Accounts are usable from the
  signal of May 2013 (73 scorable stocks then); May 2014 to 2016 score 82 to 129.
- **Eight annual picks is little evidence.** The interval above cannot tell zero from an edge of +0.5% a month.
- **A longer run also fails** (added after the results, `results/longer_sample.json`): from May 2013, holding the 2016 basket
  through 2017-18, excess -0.07% a month (t -0.31), all four marks fail.
- **The literal rules would give no sample at all.** CafeF writes a missing cash-flow statement as zeros, which the code
  accepted as values. Counting zeros as missing, coverage is 81-89% every May, under the 90% bar. Forced onto the same eight
  years that way: +0.02% a month (t 0.05), still a fail (`results/blank_cashflow.json`).
- **Not a fresh sample** (see RULES.md).

## The paper
Ho et al. (2022). More than the abstract was read: the method, signal table, variable appendix and main results table. Its
"30%+ a year" is high score minus low score **among the cheapest 30% of non-financial stocks** (HOSE and HNX, 2009-2019, no
costs). High score beat all cheap stocks by about 12% a year. It shorts the low scorers, which you cannot.

The nearest thing here, cheap stocks with score 7+ against all eligible, made **+1.02% a month, t 1.54**, but +2.67% in the
first half and -0.59% in the second, and -0.85% without its 12 best months. It was listed in the rules as information only.

## Variants (none passes; `results/variants.csv`)
| variant | excess %/month | t |
|---|---|---|
| 30 bp (ACBS) / 40 bp | -0.06 / -0.06 | -0.17 / -0.19 |
| same-day reuse, paying 12.5% a year on the advance | -0.02 | -0.07 |
| 10 / 30 stocks | +0.06 / -0.14 | 0.12 / -0.54 |
| every stock with score >= 7 / <= 2 | -0.24 / -0.18 | -1.09 / -0.34 |
| banks, insurers, brokers left out | +0.00 | 0.01 |
| size terciles: small / mid / large | -0.02 / -0.24 / -0.01 | -0.06 / -1.01 / -0.05 |

About half of 1,000 random 20-stock baskets did at least as well (49%).
By calendar year: `results/by_year.csv`. By holding year: `results/by_holding_year.csv`.

## At VND 50 million with 100-share lots
A median 12 to 13 of the 20 stocks can be bought (range 8 to 17). An account starting with VND 50m in June 2019 ended near
**VND 72m** (5.0% a year, against 8.3% without the lot limit).

## Checks
- **Separate rebuild** from RULES.md: excess -0.06% (t -0.18), same verdict.
- **Look-ahead and restatement review:** nothing that could flip the verdict.
- **Two code bugs fixed after results**, both found by the checkers: direct-method cash flows read as zero, and lots rounded
  down twice. Run 1 is in `results/variants_run1.csv`; the headline moved from -0.049% to -0.050%.

## What is questionable
- **Restated accounts.** CafeF's values are as shown on 2026-12-30, not as first published. The review found 30 of 155
  non-bank pick-years differ from Vietcap in at least one input, changing 4 of 160 pick scores. Using quarterly sums instead
  of annual figures gave a worse result (-0.22%), so this does not look like it hides an edge. (Reviewer's runs; their
  scripts are not in the repo.)
- **One real look-ahead, not in any pick:** SBT and LSS label financial years by the starting year (July to June), so their
  accounts were treated as public a year early. The year-end detection in the rules cannot see this.
- **The year-end rule misfires** for FPT (a December year-end read as March), leaving it scored on year-old accounts.
- Brokers mostly have no cash flow in CafeF, so their scores are unreliable. Financials are about 1% of picks.
- 21 codes have no price data. Industry codes are as of 2026. No market-impact test, no dividend tax.

## Reproduce
Price snapshot as in PR #9. Then `fetch_statements.py`, `fetch_quarters.py`, `run.py`, `longer_sample.py`,
`blank_cashflow.py`, `charts.py`. Statements are vendor data and are not committed.
