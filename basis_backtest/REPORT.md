# Does the VN30F basis predict next week's VN30F return?

**Verdict: KILL.** The net return is not distinguishable from zero: t_net = 1.18 at 3.3 bp, under the pre-set 1.5. It is 1.30 even at zero cost, so costs are not the reason.

## Result
- **Weeks:** 451 valid (2018-03-02 to 2026-12-18), from 484 sampling weeks.
- **Slope rule passed, weakly:** negative in both halves, but neither is close to significant.
- **Net-return rule failed:** 1.18 < 1.5.

| Slope of next-week return on z | bp per 1 z | Newey-West t |
|---|---|---|
| Full sample (451) | -16.2 | -0.97 |
| First half (to 2022-07-22) | -22.7 | -0.86 |
| Second half (from 2022-07-29) | -10.3 | -0.54 |

The full-sample 95% interval is roughly -49 to +17 bp. The data cannot tell a useful effect from none; KILL does not show the effect is zero.

## Returns (456 weekly holding periods)
| | Gross | Net of 3.3 bp | Buy-and-hold, net |
|---|---|---|---|
| Total, compounded | 91.3% | 76.9% | 52.0% |
| Mean, annualised | 9.5% | 8.6% | 6.9% |
| Sharpe | 0.46 | 0.42 | 0.33 |
| HAC t of weekly mean | 1.30 | 1.18 | 0.95 |

- **Break-even round-trip cost:** 35 bp.
- **Cost sensitivity:**

| Round trip, bp | 0 | 2.3 | 3.3 | 5.3 |
|---|---|---|---|---|
| Net, % a year | 9.55 | 8.92 | 8.65 | 8.10 |
| t_net | 1.30 | 1.22 | 1.18 | 1.11 |

- **Path:** the strategy peaked in mid-2020 at about +140% and ended at +77%.
- **By year:** the slope was negative in 2018-2021 and 2024-2025, positive in 2022, 2023 and 2026.

## Robustness (does not decide the verdict)
| Variant | Weeks | Slope full / H1 / H2, bp | t (full) | Net % a year | t_net |
|---|---|---|---|---|---|
| Baseline | 451 | -16 / -23 / -10 | -0.97 | 8.6 | 1.18 |
| Raw basis instead of carry | 451 | -17 / -31 / -4 | -1.15 | 1.3 | 0.18 |
| Continuous position | 451 | (same regression) | -0.97 | 2.7 | 0.77 |
| Without Mar-May 2020 | 440 | -4 / **+3** / -11 | -0.26 | 7.2 | 1.02 |
| Without roll weeks | 347 | -38 / -50 / -21 | -1.39 | 11.3 | 1.32 |
| Without weeks before 2018-11-21 | 413 | -16 / -12 / -25 | -0.90 | 6.4 | 0.85 |

- **COVID matters:** without Mar-May 2020 the first-half slope turns positive, so the slope rule would also fail. Most of the full-sample slope comes from those 11 weeks.
- **Placebo (1,000 shuffles of z):** 10.4% of shuffles had a slope at least as negative; 6.5% had a t_net at least as high (one-sided). Neither is below 5%.

## Choices where the rules were silent
All were coded before the price download except the two marked. None changes the verdict.

| Choice (baseline) | Alternative | t_net |
|---|---|---|
| Week with no signal or return is flat, exit cost booked | Use valid weeks only | 1.18 |
| Expiry-day carry left out of later z windows | Keep it | 1.09 |
| "Expiry inside holding period" = (s, next s] | [s, next s) | 1.18 |
| Second month screened as specified | No screen | 1.27 |
| Repo prices first, vendor only outside repo dates | Vendor for VN30 and F1M throughout (added after results) | 1.18 |
| A missing futures day makes the week missing | Bridge 2021-04-29 (added after results) | 1.24 |

## Independent check
A second agent recomputed from the same inputs without seeing my script, and also got KILL. It kept expiry-day carry in the z history and got 452 weeks, slope -16.38 (halves -22.47 / -10.82), t_net 1.09. Those match my sensitivity run with that choice for weeks, slopes and t_net. Break-even differs slightly (33.3 vs 32.8 bp) because it booked costs differently.

## Data
- **Source:** VN30, VN30F1M and VN30F2M downloaded by code from dchart-api.vndirect.com.vn; nothing retyped. Raw files are in `raw/`, last bar 2026-12-25.
- **Agreement with the repo:** F1M differs by more than 0.1% on 1 of 2,314 days (2022-11-09). VN30 differs on 6 of 1,993 days, at most 0.35%. All 14 inserted roll-gap rows agree within 0.1%.
- **Expiries:** built from the trading calendar; three moved off Thursday (2018-02-13, 2024-04-17, 2026-02-13). They include every expiry in `futures_roll_days.csv`.
- **Three weeks have no return:**
  - 2020-04-10: the 3% screen removed the second-month close on expiry 2020-04-16.
  - 2020-05-15: the front close on expiry 2020-05-21 is the bad print.
  - 2021-04-28: neither source has a futures bar on 2021-04-29, a day VN30 traded.
- **Three weeks have no signal** because s was an expiry day.
- **Second-month screen:** 10 closes removed. The vendor has apparent bad prints (2018-06-25, 2024-06-03, 2026-10-19). The April 2020 removals look like real discounts, so the rule also drops some good data.

## Limits and what I could not verify
- **Second-month prices** have one source. I did not check them against the exchange.
- **Holidays and expiry dates** are inferred from the price data, not from an exchange calendar.
- **No dividends** in carry, so it mixes dividend timing with sentiment.
- **Execution:** the signal uses the same close it trades at. In practice you would have to estimate it just before the closing auction. Slippage beyond the stated cost, margin and interest are ignored.
- **HAC t** uses no small-sample correction.

## Reproduce
From the repo root: `pip install -r basis_backtest/requirements.txt && python3 basis_backtest/basis_backtest.py`. Tables are written to `results/`, charts to `charts/`. With `raw/` present it makes no network calls. Without it, it downloads again and the vendor may have revised values; this run used files with SHA-256 starting b3dcb635113e48a3 (VN30), 927b3d1037387346 (F1M), b5bcecc36e2e0b66 (F2M).
