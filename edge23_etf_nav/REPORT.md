# Edge 23: buying E1VFVN30 below its net asset value

## Verdict: KILL
Buying after the ETF closed 0.50% or more below its NAV did not beat the NAV. All four marks fail.

| Monthly net excess over NAV, 2016-01 to 2026-11 | 15.4 bp | 30 bp | 40 bp |
|---|---|---|---|
| Mean per month | -0.09% | -0.25% | -0.36% |
| Newey-West t | -1.19 | -3.07 | -4.14 |
| First half; second half | -0.25%; +0.07% | -0.44%; -0.06% | -0.58%; -0.15% |
| Mean per trade | -0.08% | -0.23% | -0.33% |

144 trades, 4.2 sessions held on average, median -0.07%, 44% positive. Without the best 5% of trades the mean
is -0.19%. Before costs a trade made about +0.07% over NAV, less than half the 0.154% cost.

**Why:** the NAV is public late. It was usable 2 sessions after its date in 61% of cases and 3 or more in 36%, so the
discount that triggered the buy is old news by the time you can act.

## How often the gap occurs (closing price against that day's NAV)
| Gap | Below NAV | Above NAV |
|---|---|---|
| 0.25% or more | 20% of days | 39% |
| 0.50% or more | 11% | 22% |
| 1.00% or more | 3% | 8% |

## Data
- NAV read by OCR from HOSE's scanned daily notices: 2,615 of 2,685 ETF sessions from 2016. Weekly reports
  excluded. VCI's ETF price starts in January 2016. No splits or distributions found.
- Four data rules were added after checking the NAV and **before any return** (RULES.md, amendments): Friday's
  NAV is dated Sunday; notices with a creation basket or another fund's report attached; headlines with the
  wrong date; a second reading of single-read values on possible buy dates.
- By eye: of 20 random notices 19 were exact and 1 had the wrong document.

## The blind rebuild and two bugs
A separate agent rebuilt the test from RULES.md with its own parser: 146 trades, -0.04% a month, t = -0.57,
**KILL** (compare my first run: 144 trades, -0.08%, t = -1.04, `results/run1_*`). It found two bugs, fixed after
the first result (amendments 5 and 6): previous-day reports passing the date check, and a filled value keeping an
earlier publication time. The verdict did not change. The remaining gap between the two builds comes from
reading choices on a few dozen days; I did not reconcile them, and did not re-run the agent on amendments 5-6.
Its figure before costs was +0.13% a month (t = 1.67), still short of 2.

## Doubts
- OCR errors can remain in values that were never cross-checked, mostly days without a signal.
- 23 notices are unread and 21 dropped for a wrong date.
- The result is sensitive to small NAV differences: the exit sits at a gap of exactly zero.
- A faster NAV source (the fund's own site or the intraday iNAV) was not tested and would be a different rule.
- Fills are at the close with no slippage; the ETF can be thin.
- "Excess over NAV" is not a return you can hold on its own: the trade carries the market's move.

