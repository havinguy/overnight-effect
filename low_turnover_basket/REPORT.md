# Low-turnover, near-52-week-high basket on HOSE

## Verdict: KILL

The long-only basket does not pass the test fixed in [RULES.md](RULES.md) before any return was computed.
**No paper-trading script, log or plan was built**, because those were conditional on a pass.

166 months (first trade January 2013, last period ends 2026-11-02), top 20 names, 40 bp round trip.

| gate | needed | result | |
|---|---|---|---|
| 1. monthly excess over equal weight, Newey-West t | >= 2 | +0.52%, **t 1.31** (95% CI -0.25 to +1.29) | fail |
| 2. excess positive in both halves | both > 0 | +1.14% to late 2019, **-0.10%** after | fail |
| 3. net Sharpe above VN-Index | higher | 1.04 vs 0.61 (0.71 with 2%/yr dividends added) | pass |
| 4. excess without its 12 best months | > 0 | **-0.16%** | fail |

| | basket (net) | equal weight (net) | VN-Index (price only) |
|---|---|---|---|
| annual return | 17.0% | 8.4% | 10.7% |
| Sharpe (rf = 0) | 1.04 | 0.46 | 0.61 |
| worst fall, month-end to month-end | -27% | -49% | -43% |

The Sharpe pass is narrow once dividends are counted: the 95% interval for basket minus index is 0.10 to 0.78 against the
price index, and -0.00 to 0.67 with 2%/yr added.

## Why it fails, although the basket's own numbers look good
*(Worked out after the verdict; it explains the result and does not change it.)*
The basket moves about half as much as the equal-weight list (beta 0.55). It gained 3.0% a month on it in falling months
and lost 1.4% a month in rising ones. It trailed badly in 2020, 2021 and 2023, and its summed excess over the whole sample
(86 points) leans heavily on 2022 (53 points). Since late 2019 there is no detectable excess over holding every liquid stock (-0.10%/month, 95% interval -1.36 to +1.16).

## What a long-only basket keeps, compared with the paper
The Huang (2023) spreads you quoted are weekly long-short and before costs. Here, monthly, long-only and net:
low turnover alone +0.38%/month (t 1.13), near-high alone +1.04% (t 2.93), combined +0.52% (t 1.31).
One-way turnover of the combined basket is 32% a month, about 0.13% a month of cost at 40 bp.

## Robustness (none of it can overturn the verdict; all of it is in `results/`)
| variant | excess %/month | t |
|---|---|---|
| 20 bp / 60 bp | +0.57 / +0.47 | 1.45 / 1.18 |
| 10 / 30 stocks | +0.38 / +0.50 | 0.83 / 1.40 |
| quarterly trading | +0.58 | 1.49 |
| buys 2 sessions late (cash T+2) / trade at s+2 | +0.49 / +0.55 | 1.24 / 1.45 |
| size terciles: small / mid / large | +1.11 / +0.40 / +0.24 | 4.14 / 1.46 / 0.99 |
| turnover only / near-high only | +0.38 / +1.04 | 1.13 / 2.93 |

- **Random baskets:** none of 1,000 matched-turnover random 20-stock baskets reached the basket's excess (their mean -0.18%,
  95th percentile +0.12%). The basket ranks above random picks. This does **not** show its excess differs from zero: random
  baskets vary far less than the strategy's excess does over time, and they do not share its low beta.
- **Liquidity floor** (the rebuild's runs, `results/variants_rebuild.csv`): no floor -0.17% (t -0.41); VND 0.5bn and 3bn
  still fail; VND 10bn passes all four gates (t 2.14) but on a shorter sample, 147 months.
- **Do not rescue it with these.** Near-high alone, small stocks and the VND 10bn floor all look better. Each was seen after the fail, among many tries. Acting on one would need new pre-registered rules
  and data not yet seen.
- By calendar year: `results/by_year.csv`.

## Data and checks
- **Universe:** 566 codes with HOSE trading history, delisted ones included; 48 to 282 eligible a month (median 148).
  Membership comes from HOSE's own daily trading record, so later exchange moves do not leak backwards.
- **Prices:** Vietcap, adjusted for splits and cash dividends; CafeF for 13 codes Vietcap lacks and that had been liquid.
  Against HOSE's unadjusted record, daily returns agree on 98.6% of sampled days and volume on 97%.
- **Shares:** quarterly paid-in capital from CafeF and Vietcap, used only after publication (or 90 days after quarter end).
  One Vietcap "shares" field did look ahead (ROS, early 2018) and is not used.
- **Separate rebuild:** an agent given only the rules, the raw files and their format reached the same verdict
  (+0.54%, t 1.38; monthly basket returns correlate 0.999). The rules it was given included the two bug notes below, with
  the first run's outcome removed.
- **Two bugs fixed after a first run** (dated in RULES.md): zero-price vendor rows, and the quarterly variant's periods.
  The primary numbers were identical before and after.

## What I could not verify
- **Mergers are treated as total losses.** RULES.md writes off a delisted name that never trades again at -100%, which also hits
  share-for-share mergers. It touches the equal-weight benchmark and some variants (small stocks most), not the main basket.
  It flatters the excess slightly: without any write-off it is +0.50% (t 1.32), still a KILL (`results/posthoc.json`).
- **23 codes have no usable prices** (`results/data_check.json` lists 21; KTB and PTK also, their fallback data starts after they
  left HOSE). Only SBC, KTB and PTK ever cleared the liquidity floor in a sample. All three left HOSE by early 2016, so they
  can move the first half and the full-sample t, but not the failed second-half gate.
- **Delisting list completeness** was checked one way: none of 942 other delisted, UPCOM or HNX symbols has HOSE trading since 2012.
  A code missing from both HOSE's lists and Vietcap's symbol list would not be caught.
- The raw/adjusted price factor is sampled twice a year. Between samples a stock dividend or split can overstate traded value and
  let a name over the floor. Not testable with what was downloaded.
- CafeF capital figures carry no publication date and may have been restated by the vendor. Against the project's VN30 index
  files, 70% of share counts agree within 1%; the higher ones I inspected fit treasury shares (paid-in capital includes them).
- No market impact or capacity test. Fills are assumed at the close. Dividend tax is not modelled. The VN-Index has no dividends.
- I did not read Huang (2023), and did not replicate its weekly long-short design.
- I did not review the data sites' terms of service. The endpoints are undocumented. Requests were paced (Vietcap's price host 10 s as its
  robots.txt asks, its company-data host 3 s, CafeF 2 to 3 s, HOSE 0.3 s with up to three at once) and sent a browser User-Agent, as this repo's fetcher already does.
  VNDirect's data API refused the request and was not pursued.
- The downloaded data exists only in this cloud session and is not committed. A new download will be back-adjusted differently,
  so figures may move slightly.

## Reproduce
From `src/`: `fetch_universe.py`, then `fetch_hose.py`, `fetch_prices.py`, `fetch_shares.py`, `fetch_cdkt.py`, `check_data.py`,
`fetch_fallback.py`, `check_data.py`, `run.py`, `posthoc.py`, `check_completeness.py`. Fetching takes several hours.
`apiweb.cafef.vn` must be allowed by the network policy. Claims: [CLAIMS.md](CLAIMS.md).
