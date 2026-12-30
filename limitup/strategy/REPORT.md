# Buying at the ceiling: **NOT SHOWN**

This is not a strategy to trade. Whether it makes money depends on which buy orders get filled, and daily price
data cannot show that. Under the fill assumption that decides ([RULES.md](RULES.md), written before any result) it
**lost money**. Same answer at VND 40m and 50m.

**The strategy:** buy a liquid HOSE stock at its ceiling price in the closing auction, sell at the first open T+2
allows (three sessions later). 5 slots, 1,000 random draws, 2011 to 17 Nov 2026, delisted names included.

## Results (VND 50m)

| | harsh fills (**decides**) | all orders filled (upper case) |
|---|---|---|
| Filled trades tested | 5,957 | 8,801 |
| Average net return per trade | **-0.13%** (t -0.8) | +1.50% (t 8.4) |
| 2011-2018 / 2019-2026 / since KRX (May 2025) | -0.41% / -0.02% / +0.06% | +0.81% / +1.72% / +1.56% |
| Against a random liquid stock bought at the same close | +0.14% | +1.73% |
| Against VN-Index | -0.32% | +1.26% |
| Draws ending with less than 50m | **999 of 1,000** | none |
| Median yearly result, compounded | **-6.8%** (about -VND 2.1m a year) | not believable, see below |
| Median worst fall | **73%** | 31% |
| Pass marks met | 0 of 4 | 4 of 4 |

- **Harsh fills** means: every stock that touched the ceiling and fell back is yours; a stock that closed there
  after trading lower fills 1 time in 4; a stock locked there all day never fills.
- **All filled** also uses the close to pick the stock, which you cannot do when you place the order.
- The compounded all-filled figure (50m into billions) lets positions grow without limit, which a ceiling queue
  would never supply. With each position capped at VND 10m (**post hoc**): +VND 18m a year all-filled (5th to 95th
  percentile 17m to 19m), **-VND 2.8m a year** with harsh fills (-3.2m to -1.0m; 99% of 200 draws lose).

## How the answer moves with the fill rate

![fill rate](chart_fill_rate.png)

| share of unlocked ceiling closes that fill | 0% | **25%** | 50% | 100% |
|---|---|---|---|---|
| average net per trade | -0.81% | **-0.13%** | +0.26% | +0.62% |
| draws ending with less than 50m (of 1,000) | all | 999 | 365 | none |

**Post hoc:** all four marks are met only from about **80%**, and only if the orders that fill are a random lot.
They are unlikely to be: a buy at the ceiling fills when sellers turn up. If the 25% that fill were the worst
quarter, the average would be -2.9% a trade. That is a floor, not an estimate.

## Why it turns on fills

| what happened on the ceiling day (all orders filled where possible) | net per trade |
|---|---|
| Touched the ceiling, closed below (you always get these) | **-0.81%** |
| Closed there after trading lower (you sometimes get these) | +1.28% |
| Locked there all day (you almost never get these) | about +6% |

The best returns are on the orders least likely to fill.

## By year

![by year](chart_by_year.png)

With harsh fills only 6 of 16 years are positive. With all orders filled, 15 of 16.

## Checks

- **Independent rebuild** from the rules alone: NOT SHOWN; trade counts within 3 and averages within 0.05% (the
  random-stock comparison differs more, +0.01% against +0.14%, because it used the average of all stocks).
- **Attack:** nothing material. The harsh result stays near zero or below under leave-one-year-out (-0.27% to
  -0.01%), but its sign turns on a few names and days (without the worst 10 names, +0.09%).
- No sale before the third session; dividends checked on a few trades; 10 logic tests on made-up prices.

## Unproven or not modelled

- **Fills**, above all. Only order-level or intraday queue data, or small real orders, could settle it.
- **The signal time.** Daily bars do not show whether a stock was at the ceiling at 14:30.
- **Settlement before 2016** was slower than b+3. Using b+4 for those years (**post hoc**) changes little
  (harsh -0.10%, all-filled +1.52%). Between 2016 and August 2022 shares are assumed sellable from the b+3 open.
  These dates are from general knowledge, not checked against an official source.
- No out-of-sample period: all of this history had been seen.
- Data: a VCI snapshot; two dates with corrupt ceilings produce no signals.

Files: [results_50m.csv](results_50m.csv), [results_40m.csv](results_40m.csv),
[posthoc_capped.csv](posthoc_capped.csv), [posthoc_fill_rate.csv](posthoc_fill_rate.csv),
[posthoc_checks.csv](posthoc_checks.csv), [LUCK.md](LUCK.md).
