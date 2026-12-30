# Edge 15: avoid lottery stocks, as a filter (HOSE)

## Verdict: KILL

Dropping stocks with 3+ limit-up closes in the last 21 sessions added **+0.014% a month** (t 0.34). That is nothing.

172 months (July 2012 to 2026-11-02), median 147 liquid stocks, equal weight, monthly, 15.4 bp.

| pass mark | result | |
|---|---|---|
| monthly net gain > 0 with t >= 2 | +0.014%, t 0.34 (95% CI -0.06 to +0.09) | fail |
| positive in both halves | +0.067% / -0.040% | fail |
| positive at 40 bp | +0.002% | pass, barely |
| positive without its best 5 months | -0.021% | fail |

| rule (15.4 bp) | gain %/month (t) | halves | without best 5 | a year, filtered vs 7.7% full |
|---|---|---|---|---|
| **limit-up (main)** | +0.014 (0.34) | +0.07 / -0.04 | -0.02 | 8.0% |
| low price only, information | +0.130 (1.11) | +0.30 / -0.04 | +0.06 | 9.8% |
| both, information | +0.145 (1.14) | +0.35 / -0.06 | +0.06 | 10.1% |

- **Dropped stocks:** limit-up names lagged the universe by 1.49% the next month (t -1.84), low-price names by 0.47% (t -1.00),
  before costs. Neither is clear.
- **How often:** the limit-up rule drops 5.7% of stocks in an average month (303 names at some point; TTF, OGC, DRH, QCG most).
  The price rule drops a fifth by construction.
- **Too small to matter:** even a real -1.5% on 6% of the list moves the whole basket by under 0.1% a month, and the filtered
  basket trades more (12% of it a month against 8%).
- **Your limit-up selling rule:** its definition was not given here. 29% of stocks the filter keeps still hit a limit-up in
  the following month, so such a rule would still act often. The filter only acts at month-end; no direct conflict is visible.

## Checks
- **Blind rebuild** from RULES.md: +0.014% (t 0.36), halves +0.061 / -0.032, KILL.
- **Look-ahead check:** none found.

## What is questionable
- **The low-price claim looks backwards at source.** The abstract of Hoang et al. (2020), the only part seen, says cheaper
  HOSE stocks earned *higher* later returns. Here they did slightly worse, not significantly. The 0.69% limit-up figure and
  the older study were not read.
- **Low price is not tested properly.** Unadjusted month-end prices are not stored, so it uses adjusted price x a half-yearly
  factor and is information only.
- **Limit-up flags are imperfect.** Against raw half-year samples the reviewer found about 3% false and 14% missed. With a 6.8%
  threshold the second-half and best-5 marks turn positive, though t stays under 2. Do not treat those signs as solid.
- Not a fresh sample; 22 codes have no prices; no slippage (earlier basket studies used none); no market-impact test.

Code and numbers: `src/run.py`, `results/variants.csv`, `results/verdict.json`, `results/monthly_returns.csv`. Price snapshot
as in PR #9; no vendor prices are committed.
