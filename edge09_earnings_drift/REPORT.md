# Edge 9: drift after earnings reports on HOSE

## Verdict: KILL

Buying the fifth of liquid HOSE stocks with the biggest profit surprise and holding 40 sessions beat the universe by
**+2.21% a trade** after costs (t 2.36, 611 trades). But the second half is **-0.24%**, and without the best 5% of
trades it is **-0.44%**. The rules required all four conditions, so it fails.

## The four conditions

| Condition | Result | |
|---|---|---|
| 1. Above zero, t at least 2 (clustered by quarter) | +2.21%, t 2.36 | pass |
| 2. Positive in both halves | +4.58% / -0.24% | **fail** |
| 3. Positive at 40 bp cost | +2.07% | pass |
| 4. Positive without the best 5% of trades | -0.44% | **fail** |

## By year of entry (net excess per trade)

| 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| +2.13% | +5.58% | +4.57% | +5.04% | +2.67% | **-1.89%** | **-0.40%** | **-1.29%** |

The last three years are all negative. The typical trade is about flat (median -0.05%, half win): a few big
winners carry the whole average.

## For information only

| | net excess | t | second half | without best 5% |
|---|---|---|---|---|
| Hold 20 sessions | +1.46% | 2.12 | +0.47% | 0.00% |
| Hold 60 sessions | +2.29% | 2.02 | -0.24% | -0.98% |
| Bottom fifth, 40 sessions | -0.36% | -0.39 | -0.58% | -2.41% |
| Every report, 40 sessions | +0.02% | 0.07 | -0.48% | -2.20% |

## Blind rebuild
A separate agent rebuilt the test from `RULES.md` before reading the code: **+2.21%, t 2.36, KILL** (halves +4.68% /
-0.25%). The two share 610 trades; the small differences come from how ties and temporary absences from HOSE are
handled.

Its data findings, none of which changes the verdict (all post hoc):

| Finding | Effect when tried |
|---|---|
| HOSE shows a reference price of 0 for 391 stocks on 2025-05-05 and 14 on 2021-09-06. My code treats that day as no price move. | Using the prior close: +2.40%, t 2.44, halves +4.97% / -0.17%, without best 5% -0.35% |
| 17% of reports are dated more than 5 days past the deadline, perhaps revised versions | Keeping only on-time reports: +2.22%, halves +4.89% / -0.40% |
| Share counts ignore bonus issues and splits before the report date (4% of signals) | Corrected: +2.18%, second half -0.30% |
| Extreme surprises (size above 0.2) | Dropped: +2.10% |
| Restated figures | **Cannot be measured** from this data |

It found no look-ahead in the universe or signal threshold, and none of the 238 stocks ever in the top 100 missing
from the download list. Statements were missing for 15 of 3,100 sampled stock-quarters.

## What is questionable
- Profit figures are as Vietcap shows them today, so restatements may leak into past surprises.
- Only the publication date is known, not the time. Entry is the next session's close.
- The cost of 25.4 bp includes an assumed 5 bp slippage a side.
- The source paper (Ho, Nguyen and Tran, 2024) was not read; its size and method are unverified.
- About seven years, 29 quarters of entries.

## Data
HOSE daily quote report (unadjusted prices with reference price) 2018 to 2026-11-17; Vietcap quarterly statements.
Nothing downloaded is in git. Reproduce: `src/fetch.py quotes`, `src/fetch.py codes`, `src/fetch.py fin`, then
`src/analyze.py`.
