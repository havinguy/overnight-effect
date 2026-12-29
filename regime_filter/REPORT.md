# Jump-model regime filter on VN-Index: **KILL**

Out of sample 2018-08-03 to 2026-11-17 (2,070 days), after costs, the filter earned about nothing and had a
slightly **deeper** worst drawdown than buy-and-hold. It failed conditions 1, 2, 3 and 4. No signal script,
paper-trade log or plan was built.

## The four conditions
| # | Condition | Jump model | Buy-and-hold | Result | Miss |
|---|---|---|---|---|---|
| 1 | VN-Index Sharpe higher | 0.06 | 0.47 | **Fail** | 0.41 short |
| 2 | Worst drawdown at least 25% smaller | -41.8% | -40.3% | **Fail** | needed -30.3% or better; 11.6 points short |
| 3a | Smaller drawdown, first half (to 2022-09-22) | -25.3% | -35.7% | Pass | |
| 3b | Smaller drawdown, second half | -25.0% | -24.9% | **Fail** | 0.08 points (a near tie) |
| 4a | VN30F: smaller drawdown | -39.4% | -39.7% | Pass | by 0.35 points (a near tie) |
| 4b | VN30F: Sharpe not lower | 0.15 | 0.62 | **Fail** | 0.47 short |

The verdict does not hang on the two near ties: conditions 1, 2 and 4b fail by wide margins.

## Against the 200-day average
The simple filter did much better than the jump model.

| | Sharpe | Worst drawdown | CAGR | Switches | Time in cash |
|---|---|---|---|---|---|
| VN-Index: jump model | 0.06 | -41.8% | -0.1% | 21 (10 round trips) | 51% |
| VN-Index: buy-and-hold | 0.47 | -40.3% | 7.5% | 0 | 0% |
| VN-Index: 200-day average | 0.55 | -16.6% | 6.8% | 54 (27) | 38% |
| VN30F: jump model | 0.15 | -39.4% | 1.1% | 21 | 51% |
| VN30F: buy-and-hold | 0.62 | -39.7% | 12.0% | 0 | 0% |
| VN30F: 200-day average | 0.78 | -17.8% | 11.3% | 54 | 38% |

The 200-day filter was a benchmark, not a pre-registered candidate. Its numbers are **not** a pass for it.
Testing it as a strategy needs its own rules and, ideally, data not already looked at.

**Block bootstrap, Sharpe difference (95% interval, 10,000 draws)**

| Jump model minus | 20-day blocks | 60-day blocks |
|---|---|---|
| Buy-and-hold: -0.41 | -0.99 to +0.21 | -0.95 to +0.17 |
| 200-day average: -0.49 | -0.94 to -0.06 | -0.96 to -0.01 |

So it is clearly worse than the 200-day filter. Against buy-and-hold the Sharpe gap is not statistically
distinguishable from zero, but nothing suggests an improvement.

## By year (VN-Index, after costs)
| Year | Jump model | Buy-and-hold | 200-day | Model time in cash |
|---|---|---|---|---|
| 2018 (from Aug) | 0.0% | -6.6% | 0.0% | 100% |
| 2019 | 0.0% | 7.7% | -5.9% | 100% |
| 2020 | 8.6% | 14.9% | 20.2% | 92% |
| 2021 | -1.0% | 35.7% | 35.7% | 43% |
| 2022 | -17.8% | -32.8% | -7.8% | 61% |
| 2023 | -11.1% | 12.2% | -3.8% | 50% |
| 2024 | 0.7% | 12.1% | 7.2% | 12% |
| 2025 | 29.1% | 40.9% | 30.5% | 19% |
| 2026 (to 17 Nov) | -3.2% | -3.2% | -10.0% | 0% |

Full table with drawdowns and futures returns: `results/by_year.csv`.

## What went wrong
Observed:
- In cash continuously from August 2018 until 2020-12-03. That avoided the 2020 crash (the source of the
  first-half pass) but also the recovery.
- Its worst drawdown ran from 2021-01-15 to 2025-04-09: more than four years of losses while invested,
  with rallies missed while in cash. Buy-and-hold's ran from 2022-01-06 to 2022-11-15.
- The Bull state had the higher training-window return at every refit and penalty, so this is not a
  swapped label.

Likely but **not tested**: the signal reacts too slowly for VN-Index's sharp falls and rebounds. I did not
run experiments to isolate this from the shorter windows.

## Variants (all reported, none used for the verdict)
| Variant (VN-Index) | Sharpe | Worst drawdown |
|---|---|---|
| Delay 1 day (base) | 0.06 | -41.8% |
| Delay 2 days | 0.12 | -36.4% |
| Delay 5 days | -0.02 | -36.7% |
| Cost 20 bp | 0.08 | -40.8% |
| Cost 60 bp | 0.04 | -42.9% |
| Fixed penalty 0 / 5 / 15 / 35 | 0.01 / -0.16 / -0.07 / 0.13 | -26% / -38% / -27% / -29% |
| Fixed penalty 50 / 70 / 100 / 150 | 0.28 / 0.30 / 0.21 / 0.08 | -25% / -31% / -32% / -36% |

- No variant reaches buy-and-hold's Sharpe (0.47); the best is 0.30.
- Some fixed penalties cut the drawdown by more than 25%. Picking one now would be tuning on the test data.
- Monthly penalty choice did worse than most fixed values. It picked 5 to 100.
- Same signal on the VN30 index: Sharpe 0.13 against 0.55, drawdown -39.0% against -42.5%.
- On futures no variant reaches buy-and-hold's Sharpe either (best 0.45).

Every run is in `results/variant_log.csv`. No setting was changed after the first results.

## No look-ahead: what was checked
- **Cut and scramble:** at 7 dates (including both sides of a refit), the future was deleted or replaced
  with noise and the whole pipeline rerun. States and signals up to the cut were identical in all 14 runs.
- **Negative control:** a deliberately leaky version (scaling on the full sample) changed 287 past state
  values, so the test can detect a leak.
- **Position lag:** asserted that each day's position is the signal from two days earlier.
- **Decoder:** matched the package's own online prediction on sampled windows.
- **Independent review:** a fresh agent recomputed the VN-Index and VN30F headline numbers and the monthly
  penalty choices with its own code, with no mismatches. It did not rerun the look-ahead tests, bootstrap
  or VN30 index variant.
- **Rerun:** a second full run gave identical tables and verdict.

## Departures from Shu 2024
The table is in `RULES.md`. The main ones: training 3000 to 1000 days and validation 8 years to 667 days
(history is too short), raw returns in place of excess returns, 40 bp round trip in place of 20, and a
penalty grid I had to choose because the paper does not state one.

For scale, the paper's S&P 500 result (1990-2023) was Sharpe 0.48 to 0.68 and drawdown -55% to -27%.

One implementation detail not written in the rules: the first penalty choice waits for 5 extra days of
states, so that the delay variants start in the same month. Delay variants may sit in cash for up to 4
days at the start.

## Data limits
- 8.3 test years with few separate bear markets. This rejects this specification on this history; it does
  not show that no regime filter works in Vietnam.
- The shorter windows may be why it fails. That cannot be separated from "the method does not work here"
  with this data.
- Index level, price only: no dividends, ETF tracking error or taxes beyond the 40 bp.
- Cash earns zero, per your rule. Real VND deposit rates would help any strategy that holds cash; I did not
  estimate by how much.
- Trades assume the closing price is available at size; price limits and liquidity are ignored.
- Futures: no margin interest or slippage beyond the 3.3 bp.

## Could not verify
- **Second source for prices.** VN-Index and front-month closes match a fresh VCI pull, but that is the same
  vendor as your files. The second-month (F2M) closes used for the 111 rolls have no independent check.
- **Package versus paper code.** I used the first author's `jumpmodels` 0.1.1; I cannot tell whether the
  paper's results came from identical code.
- **Journal version.** I used arXiv v3, not the published Journal of Asset Management text.

## Files (in `regime-filter/`)
- `regime_filter.py`: the whole study. `python3 regime_filter.py` (about 6 minutes).
- `RULES.md`, `RULES.frozen` (freeze time and hash), `data/` (inputs with `SHA256SUMS`).
- `results/`: `verdict.json`, `variant_log.csv`, `by_year.csv`, `bootstrap.csv`, `lookahead_tests.csv`,
  `daily_signal.csv`, `penalty_choices.csv`, `equity_vnindex.png`, `equity_vn30f.png`, `penalty_path.png`,
  `run_log.txt`.
