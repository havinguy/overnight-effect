# Vietnam slow reaction to overnight news (VN30F1M): **KILL**

The S&P 500 close and Bitcoin's overnight move do **not** predict VN30F from the 09:00 open to the 14:45 close.
The test failed both kill criteria. No paper-trading tools were built.

## What failed, and by how much
| Criterion | Needed | Result |
|---|---|---|
| Slope, first half (2018-08 to 2022-10) | > 0 | **-10.9 bp** per 1.0 of signal (t -1.14) |
| Slope, second half (2022-10 to 2026-12) | > 0 | +3.5 bp (t 0.76) |
| t-stat of mean net return per trade, 3.3 bp cost | >= 1.5 | **-0.84** (mean -6.0 bp; about +10.8 bp was needed) |

It loses before costs too: gross -2.7 bp per trade.

## Headline numbers
| | VN30F1M futures | VN30 index (not tradable) |
|---|---|---|
| Days with a signal | 2,093 | 1,992 |
| Slope, full sample, bp (t) | -4.2 (-0.71) | +12.0 (2.34) |
| Slope, first half (t) | -10.9 (-1.14) | +12.2 (1.45) |
| Slope, second half (t) | +3.5 (0.76) | +11.7 (2.54) |
| Trades | 487 (about 66 a year) | 476 |
| Net per trade at 2.3 / 3.3 / 5.3 bp | -5.0 / -6.0 / -8.0 | +14.7 / +13.7 / +11.7 |
| t-stat of net per trade at 3.3 bp | -0.84 | 1.98 |
| Hit rate | 43% | 49% |
| Sharpe (3.3 bp) | -0.33 | 0.79 |
| Sum of net trade returns | -29% | +65% |
| Max drawdown (sum of returns) | -38% | -20% |

Futures, one contract: about -459 index points after cost (-45.9 million VND at 100,000 VND a point).
Worst day -65.7 points (2026-03-03). Worst trade in percent -6.7%.

## The index passes. That is not an edge.
By the rule fixed in advance, an effect in the index but not the futures means stale index opens.
You cannot trade at the index's opening value.
- It is not only the known bad opens of 2019 to mid-2021. From July 2021 the index slope is still +11.5 bp (t 2.95).
  The trading rule on the index is weak there, though: +3.0 bp net per trade (t 0.46).
- My explanation, **not tested with intraday data**: the cash opening value is built partly from stocks that have not yet
  traded on the news, so it catches up during the day. The futures do not have this lag.

## Why the futures fail (post-hoc, does not affect the verdict)
| Signal predicts (same days) | Futures slope, bp (t) | Index slope, bp (t) |
|---|---|---|
| Previous close to open (the gap) | **+35.4 (11.1)** | +23.2 (7.2) |
| Open to close (the trade) | -4.9 (-0.80) | +11.9 (2.33) |
| Previous close to close | +30.5 (4.3) | +35.3 (6.9) |

Vietnam does react to overnight news. The futures have already done it by the opening price.
The gap effect is about the same in 2018-2022 (+34) and 2022-2026 (+37).
This is not a trade: you only know the full signal at 08:45, after the previous close you would have had to buy at.

## Robustness (none of it decides the verdict)
| Futures variant, 3.3 bp cost | Trades | Net per trade, bp | t |
|---|---|---|---|
| Base | 487 | -6.0 | -0.84 |
| S&P only | 495 | -12.7 | -2.14 |
| Bitcoin only | 474 | +9.0 | 1.44 |
| Trade every day | 1,853 | -0.2 | -0.08 |
| Without Mar-May 2020 | 460 | -3.7 | -0.52 |
| Without expiry days | 456 | -5.5 | -0.73 |
| Expiry days only | 31 | -13.8 | -0.86 |
| Entry one tick worse | 487 | -6.8 | -0.95 |
| Long only | 276 | -10.5 | -1.14 |
| Short only | 211 | -0.2 | -0.02 |

| Year | 2019 (from Jul) | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| Net per trade, bp | -30.6 | -34.1 | +18.1 | -3.3 | +19.6 | +14.4 | -37.7 | -19.9 |

- **Placebo:** 67% of 1,000 shuffles did as well or better than the real signal.
- **Bitcoin only** is the best variant. It is still under the 1.5 bar, and picking it now would be tuning after the result.
- **S&P only** is significantly negative on the futures. It was not the expected sign and I would not flip it into a new strategy on this sample.
- All variants, including the index ones: `out/tables.md` and `out/variant_log.csv`.

## Look-ahead checks
- Vietnam time is UTC+7 all year. US closes use New York time, so daylight saving is handled.
- A US session is used only if dated before the Vietnamese trading day. The tightest margin was 4.75 hours before 08:45.
- Holidays: all US sessions since the previous Vietnamese close are compounded; none means a zero S&P return.
- Bitcoin uses only 15-minute bars that had ended by 08:45 (and by 14:45 for the base).
- On 100 random days, the signal was rebuilt with all later data deleted and matched.
- Timestamps for every day: `out/lookahead_audit.csv`.

## How it was checked
- Rules were written before any result. One clarification (how to treat missing Bitcoin days) was added before
  S&P data was downloaded. `out/RULES.sha256` holds the final hash.
- Before the real run, the code was smoke-tested on random fake S&P data.
- A second agent re-implemented the test from the rules alone and got the same slopes, trade counts and t-stats.
- The hand-written Newey-West t-stat matches statsmodels.

## Data limits and what I could not verify
- **The futures "open" was not checked against tick data.** I assumed the daily open is the 09:00 auction price.
- **Vendor differences:** your file and VNDirect differ on some opens. Using VNDirect for every date gives the same verdict
  (-6.2 bp, t -0.87).
- **Missing day:** 2021-04-29 is in the index data but not the futures data.
- **Continuous front-month series:** fine for open-to-close. The gap rows above drop the day after expiry.
- **S&P:** FRED closes; same dates as Yahoo, largest difference 0.12%.
- **Bitcoin:** Binance BTCUSDT (priced in USDT, not USD), from 2017-08-17. A few outages leave 2018-02-09,
  2018-02-12 and 2018-07-05 without a signal.
- **Late start:** 250 days to scale the signal plus 250 to set the threshold, so the first trade is 2019-07-26.
- **Sample end:** 2026-12-28. The index file stops at 2026-11-17. After 2026-11-17 the futures prices are VNDirect only.
- **Expiry days** are computed as the third Thursday (or the trading day before), not taken from an exchange list.
- **Costs** are your 3.3 bp assumption; slippage in the opening auction was not measured.

## Reproduce
`pip install -r requirements.txt`, then `python3 backtest.py` inside `vn30f_overnight/`, with your repo's `results/`
folder one level up. Downloaded market data is not committed to git; run `python3 backtest.py --fetch` once (later data may differ slightly).
The zip sent in chat holds the saved inputs.
FRED only serves the last 10 years, so keep the saved copy.

Charts: `out/equity.png`, `out/deciles.png`, `out/by_year.png`, `out/placebo.png`.
