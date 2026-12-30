# Edge 24: machine-learning stock selection on HOSE

## Verdict: KILL under the registered trading rules

The model **does rank stocks** (weekly rank correlation 0.067, t 9.2), but the top fifth **lost 0.11% a week** against the
whole liquid universe after costs and the wait for sale money.

561 weeks (January 2016 to November 2026), about 147 stocks, 15.4 bp.

| pass mark | result | |
|---|---|---|
| weekly net excess > 0 with t >= 2 | **-0.11%**, t -1.91 (95% CI -0.22 to +0.00) | fail |
| positive in both halves | -0.03% / -0.18% | fail |
| positive at 40 bp | -0.22% | fail |
| positive without the best 5% of weeks | -0.29% | fail |

Annual return: model 1.7%, universe 6.3%. Half the portfolio is replaced each week, against almost none of the universe.
**Break-even cost: none** (it loses even at zero cost under these rules).

| information only | excess %/week | t |
|---|---|---|
| ridge regression | -0.09 | -1.18 |
| boosted trees at zero cost | -0.04 | -0.71 |

## Why ranking skill did not pay
Sale money is reused only once settled, so new names are bought two sessions late. In the reviewer's rerun the universe's
gain sits in exactly those two sessions, and half the portfolio is in cash then. **Added after the results** (information
only, `results/diagnostic.json`), buying the same day instead:

| same-day reuse | excess %/week | t | 40 bp | without best 5% |
|---|---|---|---|---|
| advance not charged | +0.14 | 2.73 | | |
| 12.5% a year charged on the advance | +0.10 | 2.04 | -0.02 | -0.04 |

So it **still fails** with the advance: negative at 40 bp and without its best weeks. It is not a route to retest on this data.

## Checks
- **Blind rebuild:** -0.15% a week (t -2.55), KILL; -0.12% after adding the fallback price files it had missed.
- **Look-ahead check:** none material. Features, target and the training cut use past data only.

## What is questionable
- The two builds correlate only 0.87 week to week; about half the gap is picks and half execution.
- Whether your broker lets you buy with unsettled sale money, and at what fee, decides much of this. Not confirmed.
- The feature list overlaps effects already seen on this sample, so it is not fresh. No slippage or market-impact test; weekly
  trading of 30 names at the close may not be achievable.

Code: `src/run.py`, `src/diagnostic.py` (scikit-learn 1.10.0). Numbers: `results/`. No vendor prices are committed.
