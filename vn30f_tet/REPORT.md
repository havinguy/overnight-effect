# VN30F before Tet: **PASS** on the pre-registered rule (paper trade only)

Buying VN30F at the close 5 sessions before the last pre-Tet session and selling at that close
made **+327 bp net on average over Tet 2018-2026**, against +15 bp for ordinary 5-day windows of
the same years. All 9 trades were positive. All four kill conditions were cleared.
**This is weak evidence despite the clean numbers**: see "What nine events can prove".

Next: [PLAN.md](PLAN.md). Entry **2027-01-27**, exit **2027-02-03**, VN30F2702.

## The four conditions (3.3 bp round trip)
| # | Condition | Result | |
|---|---|---|---|
| 1 | Mean net > 0 | +327.5 bp (95% bootstrap CI +207 to +446) | pass |
| 2 | Placebo p <= 0.10 | p = 0.0019 (10,000 sets) | pass |
| 3 | Positive with any one year left out | lowest +290 bp (without 2018) | pass |
| 4 | Index before VN30F launched agrees | VN30 2013-17: +156 vs +8 ordinary (n=5). VN-Index 2003-17: +215 vs +19 (n=15) | pass |

## By year
| Tet | Buy | Sell | Contract | Net bp | Worst close while held, bp |
|---|---|---|---|---|---|
| 2018 | 02-06 | 02-13 | 1803 | +624 | +29 |
| 2019 | 01-25 | 02-01 | 1902 | +4 | -33 |
| 2020 | 01-15 | 01-22 | 2002 | +289 | +93 |
| 2021 | 02-02 | 02-09 | 2102 | +347 | 0 |
| 2022 | 01-21 | 01-28 | 2202 | +191 | -205 |
| 2023 | 01-12 | 01-19 | 2302 | +573 | +48 |
| 2024 | 01-31 | 02-07 | 2402 | +407 | +53 |
| 2025 | 01-17 | 01-24 | 2502 | +172 | -2 |
| 2026 | 02-06 | 02-13 | 2603 | +341 | +2 |

Contract rule: always the earliest contract expiring **after** the exit date, so no roll inside a
trade and nothing held into expiry. In 2018, 2023 and 2026 expiry fell on the exit day, so the next
month was bought.

## The idea's source
Truong, Friday & Nguyen (2025), *JRFM* 18(8):448, [doi 10.3390/jrfm18080448](https://doi.org/10.3390/jrfm18080448).
VN30 index, **2012-02-06 to 2024-12-31**; higher returns in the last 2 and 5 days before Tet.
Only Tet 2025 and 2026 are after it: **+172 and +341 bp** (mean +256, placebo p = 0.14). Both
positive, but two events would not pass on their own.

## Robustness (cannot change the verdict)
| Variant | n | Mean net bp | Placebo p |
|---|---|---|---|
| Costs 2.3 / 5.3 bp | 9 | +328 / +325 | 0.002 / 0.002 |
| 2-day window | 9 | +118 (worst -88) | 0.038 |
| Front-month series, no roll handling | 9 | +306 | 0.003 |
| VN-Index 2003-2026, 5-day | 24 | +235 (79% positive, worst -175) | 0.010 |
| VN30 2013-2026, 5-day | 14 | +253 | <0.001 |
| Second price source (VNDirect), main trade | 9 | +327 | 0.002 |

Registered variants: `results/variants.csv`, `second_source.csv`, `power.csv`, `by_year_*.csv`. No variant was chosen or tuned after the result.

**Added after the verdict (post-hoc, labelled as such):**
- Is it just a January effect? Against placebo windows from January-March only, the gap stays
  (ordinary -42 bp, p < 0.001).
- Two bad VN-Index bars (2007-07-23; a Saturday 2008-08-16) and one odd VN30F1M bar (2020-05-21):
  removing them changes no condition (`results/posthoc_badbars.csv`).
- Expiry moved to the *next* session on holidays instead of the previous one (rebuild agent's
  test, printed by `rebuild/rebuild.py`): mean +313, still passes.

## What nine events can prove
- **Not much.** 7 of the 9 sit inside the sample that produced the idea, and other published work
  had already reported a pre-Tet rise. The placebo p does not correct for that selection.
- 9 wins of 9 is compatible with a true win rate as low as about 66% (95% exact interval).
- With this noise, only an excess of roughly 217 bp or more would be detected reliably (80% power
  at p = 0.10; `results/power.csv`). The measured +313 is probably an overstatement of what comes next.
- The data cannot say why it happens, or whether it survives being widely known.
- One bad Tet can erase several good ones: ordinary 5-day windows lost 533 bp or more one time
  in 20, and 1,702 bp at worst.

## Checks
- **Independent rebuild** by a separate agent from RULES.md and the data only: same nine trades,
  same mean, same p, same verdict (`rebuild/rebuild.py`).
- **Look-ahead:** the trade uses only the calendar and prices up to the entry close. The test takes
  entry dates from the calendar as it actually happened, which assumes each closure was known at
  entry. See the next section.
- **Data:** fresh VCI closes match the repo's committed VN-Index, VN30 and VN30F1M closes exactly
  (to 5 bp). No VCI/VNDirect close difference falls on a futures contract inside a trade.

## Not verified
- **Tet closure notices.** Exchange-notice reporting seen for 2021, 2024, 2025; press consistent
  with the data for 2018, 2020, 2022, 2023; 2026 from government and broker dates; 2019 and
  2001-2017 from the data only. I read no original exchange notice in full.
- **When each closure was announced** before its entry date, year by year.
- **Tet 2027 dates.** Government schedule (4-10 Feb) from press; no HOSE/HNX notice found.
- **Truong 2025:** abstract only; the full text was not reachable.
- **Fills** at the daily close; no slippage, market impact or margin financing.
- **Derivatives tax** and current broker margin; see PLAN.md.
- **Early data:** VN-Index before 2004 is from CafeF (single source); nothing before August 2017 has a
  second source, including the January 2017 Tet. The 2003 Tet closure is 8 weekdays long, which may be missing bars.
- Rules were not blind: published pre-Tet results had been seen before writing them (RULES.md).

## Proposed claims (not added to CLAIMS_REGISTER.md)
| Claim | Estimate, 95% CI | Status |
|---|---|---|
| VN30F 5-day pre-Tet mean net return > 0, 2018-2026 | +327 bp [+207, +446], n=9 | supported in-sample; small n |
| Same, after Truong's sample (2025-26) | +256 bp, n=2 | undetermined |
| It will pay in 2027 and later | none | untestable today |

## Reproduce
```
python3 vn30f_tet/fetch_data.py    # downloads to vn30f_tet/data/ (gitignored)
python3 vn30f_tet/crosscheck.py
python3 vn30f_tet/run.py
python3 vn30f_tet/risk.py
```
