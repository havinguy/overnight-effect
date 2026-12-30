# Edge 1: short-term trend following on VN30F1M

**Verdict: KILL.** The rule has a higher Sharpe than being long, but its alpha is not significant (t 1.20, needs 2) and it loses money without its best 5% of trades.

Sample: 2,253 sessions, 2017-11-07 to 2026-11-17. Rules: `RULES.md` (commit 6a1f980, pushed before any strategy return).

| Pass mark | Result | Pass? |
|---|---|---|
| Alpha against always-long, Newey-West t at least 2 | 4.6% a year, t 1.20 | **no** |
| Alpha positive in both halves | +2.5 and +1.2 bp a day | yes |
| Sharpe above always-long | 0.63 vs 0.50 | yes |
| Alpha positive at double costs | 3.6% a year, t 0.94 | yes |
| Positive without the best 5% of trades | 6 of 103 removed: -39% (all trades +108%, summed) | **no** |

| Net of costs | Trend rule | Always long |
|---|---|---|
| Mean, % a year | 9.8 | 11.4 |
| Total, compounded | 116% | 119% |
| Max drawdown | -24% | -51% |
| Time long | 61% | 100% |

The rule earns **less** than holding; its gain is lower risk, mostly from 2018 (-3% vs -17%) and 2022 (-12% vs -31%). It trailed in 2019, 2021, 2023, 2024 and 2025.

## One contract (VND millions)
| | Trend rule | Always long |
|---|---|---|
| Profit over the sample | 97 | 100 |
| Worst peak-to-trough fall | -41 | -62 |
| Worst day | -11 | -13 |

Initial margin (17%) ranged from 14 to 36 million. With VND 40 million the trend rule never fell below margin; always-long did on 5 sessions. A broker's higher margin would leave less room: the 41 million fall is as large as the account.

## Information only
| Variant | Alpha, % a year | t | Sharpe |
|---|---|---|---|
| Fill at next close instead of next open | 1.7 | 0.42 | 0.45 |
| From 2022-11-03 (verified opens) | 1.3 | 0.29 | 0.67 (long 0.82) |
| Long-short | 8.8 | 1.15 | 0.34 |
| 5-day alone | 10.5 | 2.98 | 1.05 |
| 10-day alone | 8.6 | 2.35 | 0.91 |
| 20 / 40 / 60-day alone | 1.9 / 0.5 / 4.3 | 0.49 / 0.13 / 1.07 | 0.46 / 0.38 / 0.62 |

**VN30 index before futures** (2012-05 to 2017-08, next-close fill, 25 bp a side): -0.7% a year against +7.2% for holding, alpha t -1.08. No support there.

## Questionable
- **The open price carries much of the result.** Filling at the next close cuts alpha from 4.6% to 1.7% a year. Opens before 2022-11-03 are unverified in this repo.
- **The 5-day and 10-day lookbacks look strong.** They are two of seven variants seen after the fact, and were not the rule. Picking them now would be tuning after a fail.
- **Always-long is a weak benchmark in falling years**, so most of the Sharpe gain rests on 2018 and 2022.
- Second-month prices come from one vendor. One night (2020-04-17) and one session (2020-05-21) lack a price and count as zero for every strategy.

## Checks
A second agent rebuilt the result from `RULES.md` and got the same days, alpha, halves, Sharpe, double-cost figure and trade count. A third agent changed future prices and found past positions and returns unchanged: no look-ahead that changes the verdict. Two minor points: excluding the 2020-05-21 bad print was a hindsight choice (keeping it gives t 1.28), and dropping the second-month screen gives t 1.22.

No signal script or paper test was built, since the rule failed. Reproduce: `python3 edge01_vn30f_trend/trend.py` (downloads vendor files into git-ignored `raw/`).
