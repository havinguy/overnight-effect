# Shorting VN30F in the first session after a weekend

**Verdict: KILL.** From 2022-11-07 to 2026-11-16 the trade made 13.7 bp net per trade at 3.2 bp cost, but t is 1.42 and the bar is 2. Costs are not the reason: t is 1.75 even at zero cost.

| Pass mark (all needed) | Result | Pass? |
|---|---|---|
| Mean net above zero with t at least 2 | +13.7 bp, t 1.42 | **no** |
| Positive in both halves | +17.5 and +9.9 bp | yes |
| Positive at 5.3 bp | +11.6 bp | yes |
| At least 100 trades | 192 | yes |

No signal script or paper-trading plan was built, since those were for a pass.

**This sample is not fresh.** The idea came from the repo's post-hoc finding on the VN-Index (C30, C31), over the same dates and largely the same stocks.

## Trade
Sell one front-month contract in the opening auction on a Monday that follows a normal Friday, and buy it back in that day's closing auction. Full rules: `RULES.md`, pushed as commit 9f59d12 before any return was computed.

## Costs
192 trades; mean gross 16.9 bp.

| Round trip | Net bp | t | Total, compounded | Sharpe | Max drawdown |
|---|---|---|---|---|---|
| 0 bp | 16.9 | 1.75 | 36.2% | 0.93 | -11.0% |
| 3.2 bp (main) | 13.7 | 1.42 | 28.1% | 0.75 | -12.0% |
| 3.3 bp (DNSE) | 13.6 | 1.41 | 27.9% | 0.74 | -12.0% |
| 5.3 bp | 11.6 | 1.20 | 23.1% | 0.64 | -12.7% |
| Priced per trade (mean 3.9 bp) | 13.0 | 1.34 | 26.3% | 0.71 | -12.2% |

- **3.2 bp is today's price level.** At the lower index levels in the sample, the same items average 3.9 bp.
- **Margin-holding fee, not in the bp figures:** VND 100,000 a month is VND 4.9 million over 49 months.

## By year (3.2 bp)
| Year | Trades | Net bp | t | Counts toward verdict |
|---|---|---|---|---|
| 2017 | 19 | -35.6 | -1.66 | no |
| 2018 | 48 | 25.2 | 1.08 | no |
| 2019 | 47 | -5.8 | -0.46 | no |
| 2020 | 50 | 28.0 | 1.23 | no |
| 2021 | 48 | 17.8 | 0.82 | no |
| 2022 | 46 | 100.6 | 3.37 | from November only |
| 2023 | 48 | -11.0 | -0.76 | yes |
| 2024 | 49 | 22.4 | 1.93 | yes |
| 2025 | 47 | -15.8 | -0.72 | yes |
| 2026 | 40 | 38.5 | 2.30 | yes (to 17 Nov) |

## Other weekdays (same short, same period)
| Session | Trades | Gross bp | Net bp | t (net) |
|---|---|---|---|---|
| Weekend Monday | 192 | 16.9 | 13.7 | 1.42 |
| Tuesday | 197 | -11.7 | -14.9 | -2.12 |
| Wednesday | 199 | -28.7 | -31.9 | -4.67 |
| Thursday | 198 | 8.2 | 5.0 | 0.64 |
| Friday | 201 | 3.7 | 0.5 | 0.05 |

Weekend Monday beats Tuesday to Friday pooled by 24.0 bp (t 2.43). So Monday is weaker intraday than the other days, but shorting it alone is not reliably profitable. The Wednesday figure was not predicted and is one of several comparisons; it is not a finding to trade.

## Long holiday gaps (apart, not deciding)
| Sample | Trades | Net bp | t |
|---|---|---|---|
| Deciding period | 17 | 27.2 | 0.72 |
| Full history | 38 | 6.8 | 0.24 |

## One contract on VND 50 million (from November 2022)
| | Without margin fee | With VND 100,000 a month |
|---|---|---|
| End equity, VND million | 92.2 | 87.3 |
| Profit, VND million | 42.2 | 37.3 |
| Lowest equity, VND million | 50.0 | 49.7 |
| Max drawdown | -26.4% | -28.7% |

- **Worst trade:** VND -5.5 million, about 11% of the starting capital. Best: VND +10.7 million.
- **Margin:** equity never fell below 17% of contract value. A broker asking for more would leave less room.

## Questionable things
- **Earlier data would have passed.** Full history from 2017 gives 19.3 bp, t 2.59; the part before 2022-11-03 gives t 2.21. That rests on opens the repo calls unverifiable or mismatched, and 2022 alone is very large. The rules excluded it from the verdict beforehand.
- **The start date matters.** The look-ahead reviewer tried other starts after the fact: 2022-06-20 gives t 1.74, and 2023-01-01 gives t 0.82. All are still below 2.
- **"Verified" opens differ between vendors.** VNDirect's open differs from the repo's (VCI) on 52 of 192 deciding sessions, by up to 8 points; all closes match. The repo's verification compared VCI with VCI. Using VNDirect prices: 14.1 bp, t 1.45, same verdict.
- **Fills are assumed.** A daily bar's open and close are taken to be the auction prices you would get.
- **Cost inputs.** Income tax is 0.1% of (price x 100,000 x initial margin ratio / 2) per side under [Circular 87/2026/TT-BTC](https://english.luatvietnam.vn/circular-no-87-2026-tt-btc-dated-june-30-2026-of-the-ministry-of-finance-detailing-a-number-of-articles-of-the-law-on-personal-income-tax-and-the-go-439434-doc1.html), in force from July 2026. The 17% ratio is from brokerage pages, not from VSDC. Sources also disagree on the margin-holding fee's minimum (some say VND 110,000 or more), so check it with your broker.

## Checks
- **Blind rebuild:** a second agent, working from `RULES.md` and the two input files, got the same trades, means, t-values, verdict and one-contract figures.
- **Look-ahead review:** a third agent found no look-ahead or selection leakage that changes the verdict. Its two minor points are the vendor opens and the assumed fills.

## Not done
`CLAIMS_REGISTER.md` and `FINAL_REPORT.md` are not updated. The Monday overnight trade (C17) and its logger are untouched.

## Reproduce
From the repo root: `pip install -r post_weekend_short/requirements.txt && python3 post_weekend_short/short.py`. It uses committed CSVs; only the VNDirect comparison downloads, into the git-ignored `raw/`.
