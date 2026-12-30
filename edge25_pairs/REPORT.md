# Edge 25: long-only pairs on HOSE

## Verdict: KILL

Tilting into the cheaper stock of a pair **lost 0.28% a month** against simply holding the same pair 50/50 (t -2.49).

166 months (January 2013 to 2026), 20 pairs re-picked each December, 15.4 bp.

| pass mark | result | |
|---|---|---|
| monthly net excess > 0 with t >= 2 | **-0.28%**, t -2.49 (95% CI -0.49 to -0.06) | fail |
| positive in both halves | -0.56% / +0.01% | fail |
| positive at 40 bp | -0.30% | fail |
| positive without the best 5% of months | -0.43% | fail |

Annual return: pairs tilt 9.2%, same pairs held 50/50 12.7%.

| information only | excess %/month | t |
|---|---|---|
| 10 pairs / 40 pairs | -0.37 / -0.32 | -2.96 / -3.06 |
| trigger 1.5 / 2.5 sigma | -0.27 / -0.26 | -2.38 / -2.61 |

The loss is not mainly cost: it is there at every trigger and pair count. The likely reading, not tested, is that on this market
the stock that fell behind tends to keep lagging, as the loser-basket study found.

## Checks
- **Blind rebuild:** all 280 pairs identical; -0.27% (t -2.34), KILL.
- **Look-ahead check:** none material; money accounting balances to rounding.

## What is questionable
- **Two bugs were fixed after output had been seen.** The first run never sold the old positions at year-end and was invalid
  (`results/variants_run1_bug.csv`). The -100% write-off in the rules was missing (`variants_run2_no_writeoff.csv`; effect
  about 0.002% a month).
- "No reset in January" was read as: the spread keeps its formation-year starting point. Another reading is possible.
- The second half is essentially zero and its sign differs between implementations. Do not read anything into it.
- Not a fresh sample. KTB, PTK and SBC lack prices for a few formation years. No slippage or market-impact test.

Code: `src/run.py`. Numbers: `results/`. No vendor prices are committed.
