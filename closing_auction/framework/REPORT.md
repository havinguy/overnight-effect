# Closing-auction timing at VND 50 million: **FAIL**

Rules and pass marks: `RULES.md`, committed before these numbers. Data 2024-01 to 2026-11-17.
Every figure below assumes you see the **final** auction price before ordering. Nobody does, so these are upper limits.

## Verdict
The rule's own gain is about **VND 99,000 a year on 50 million (0.20%)**. The mark was 250,000 (0.5%).
It is too small to matter at this size, even with information you cannot have.

| Mark | Result | |
|---|---|---|
| 1. Own gain at least VND 250,000 a year | 99,000 | **fail** |
| 2. At least 80% of portfolios positive | 82% | pass |
| 3. Positive every year and both sides of KRX | yes | pass |

## Which side survives
Stock-level, bp per trigger (95% CI):

| | raw | market-adjusted | |
|---|---|---|---|
| Pushed **down** (kept): buy now, or delay a sale | 25.3 (18.9 to 30.6) | 10.1 (7.5 to 12.8) | passes |
| Pushed **up** (dropped): sell now, or delay a buy | 3.5 (-2.2 to 9.4) | 18.6 (12.8 to 23.2) | raw fails |

Of the 25.3 raw, about 15 is the market rising overnight in this sample.

## Portfolio backtest (1,000 random 5-stock portfolios, monthly)
| Per year | 50 m | 40 m |
|---|---|---|
| Trades | 114 | 114 |
| Times the rule fires | 10.8 | 10.9 |
| Decisions it changes (one default) | about 5 | about 5 |
| Own gain, VND (10th to 90th percentile) | 99,000 (-39,000 to 236,000) | 78,000 (-19,000 to 177,000) |
| Own gain from buys / sales | 55,000 / 44,000 | 40,000 / 38,000 |
| Raw, against always auction | 104,000 | 86,000 |
| Raw, against always next open | 113,000 | 87,000 |
| Commission and sales tax paid | 1,916,000 | 1,502,000 |

- **If you only change one side of your habit, expect about half**: the own-gain figure counts triggered buys and
  sales together.
- **Always auction against always next open** differs by -44,000 on average, with a range of about -545,000 to
  +454,000. That is market drift and luck, not a rule.
- Own gain by year (50 m): 2024 93,000; 2025 53,000; 2026 158,000. Before / after KRX: 112,000 / 87,000.
- Why so small: about 11 triggers a year x about VND 9 million x about 10 bp. Reaching the mark would take roughly
  290 trades a year, a turnover this account does not have.

![Portfolios](results/portfolios.png)

## Would a VND 40-50 million order fill?
Share of the auction on triggered stock-days:

| One order | median share | days over 5% |
|---|---|---|
| VND 5 m | 0.07% | 0.1% |
| VND 10 m | 0.14% | 0.3% |
| VND 40 m | 0.54% | 3.6% |
| VND 50 m | 0.68% | 5.5% |

At these sizes volume is rarely the problem. Locked ceiling or floor prices are (about 1% of trades in the
backtest). **Splitting one stock into several orders inside the same auction changes nothing**: they match at one
price, and ATC orders cannot be amended. Price impact cannot be measured from trade history.

## How accurate would the live expected price need to be? (simulation)
Random error added to the signal. This is not evidence about the real indicative price.

| Error (standard deviation) | 0 | 10 | 20 | 50 | 75 | 150 bp |
|---|---|---|---|---|---|---|
| Own gain, thousand VND a year | 99 | 79 | 74 | 61 | 36 | 7 |
| Share of the right stocks picked | 100% | 80% | 70% | 40% | 30% | 20% |

No level of accuracy reaches the mark. To keep even 60% of the upper limit, the error would have to be about
50 bp or less, which is about one or two price ticks on many stocks.

![Noise](results/noise.png)

## Checks
- **Independent rebuild from the rules:** matched the cells (25.3 / 10.2 raw/adjusted). It found that my first
  portfolio code kept dropped-out holdings and blocked new buys (86 trades a year instead of 114). Fixed; the own
  gain moved from 71,000 to 99,000 and mark 2 from fail (77%) to pass. The verdict did not change.
- **Attack (post hoc, its own numbers on the first version):** wider triggers raise the gain but none reached the
  mark (best about 236,000, when every negative signal fires). Raw money can exceed 250,000 that way, but only by
  counting market drift. Delaying a sale delays your cash one day; if you borrow against it, that cost could be
  similar to the gain.

## Still departures from the rules
- The draw pool uses stock-days that already passed the data exclusions, some of which are known only next day.
- A sale missed at a floor-locked open counts as zero gain instead of being priced at the next close.
- The universe's average move is taken over that same filtered set.

## What only a live session can settle
1. Which price-board field holds the expected matching price (**unverified**).
2. Whether the 14:40 or 14:44 list resembles the final one, and what it earns.
3. Whether the recorder runs cleanly end to end; `record`, `ask` and `settle` have not run in a live auction.
4. Your own price impact and ATC queue position: only real orders would show it.
