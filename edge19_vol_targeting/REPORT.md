# Edge 19: volatility targeting on VN30F1M

**Verdict: KILL.** All four marks fail. Targeting volatility earned less than holding, with a lower Sharpe, and barely reduced the worst fall beyond what a smaller constant position does.

Sample: 2,044 sessions, 2018-09-10 to 2026-11-17. Rules: `RULES.md` (commit abc41d8, pushed before any result).

| Pass mark | Result | Pass? |
|---|---|---|
| Alpha against constant long, t at least 2 | -3.1% a year, t -1.55 | **no** |
| Drawdown at most 0.75 of average-weight benchmark's | -34.9% vs -35.8% (ratio 0.97) | **no** |
| Sharpe above constant long in both halves | -0.02 vs 0.24; 0.65 vs 0.84 | **no** |
| Sharpe above constant long at double cost | 0.22 vs 0.46 | **no** |

| Net of costs | Vol target | Constant 0.85 | Constant long |
|---|---|---|---|
| Mean, % a year | 5.1 | 9.7 | 11.7 |
| Volatility, % a year | 16.6 | 19.0 | 22.4 |
| Sharpe | 0.31 | 0.51 | 0.52 |
| Total, compounded | 35% | 90% | 111% |
| Max drawdown | -34.9% | -35.8% | -40.8% |

It does lower volatility, but gives up more return than it saves in risk. This agrees with the prior that volatility targeting does not beat plain holding, and here it is not a good risk tool either. The weight changed 105 times.

## Information only
| Variant | Sharpe | Long, same days | Max drawdown | Alpha t |
|---|---|---|---|---|
| 10-session volatility | 0.37 | 0.52 | -33.5% | -0.77 |
| 60-session volatility | 0.36 | 0.56 | -37.0% | -2.24 |

**One contract (held only when volatility is at or below its median), VND millions**

| | Low-volatility only | Always one |
|---|---|---|
| Profit over the sample | -4 | 98 |
| Worst peak-to-trough fall | -36 | -62 |
| Days below 17% margin, VND 40m / 50m | 0 / 0 | 8 / 0 |
| Time held | 55% | 100% |

Losses of 30 (2022) and 22 (2026) million came in years it was meant to protect or sit out. Yearly figures: `results/one_contract_by_year.csv`.

## Questionable
- **Not a fresh sample:** the big falls were known from edge 1 before the rules were written.
- **The start date matters for drawdown.** This test starts in September 2018, after that year's peak, so constant long's worst fall is -41% here against -51% in edge 1.
- **The average-weight benchmark uses hindsight** (the rule's own average over the whole sample). It is a yardstick only.
- Fractional weights cannot be traded with one contract; the main rule is a test of the idea, not a plan for this account.
- Second-month prices come from one vendor; opens before 2022-11-03 are unverified in this repo.

## Checks
A second agent rebuilt the result from `RULES.md` and got the same days, alpha, drawdowns, Sharpe ratios and verdict. A third perturbed future prices and found no look-ahead that affects it.

Reproduce: `python3 edge19_vol_targeting/voltarget.py` (downloads the vendor file into git-ignored `raw/`).
