# 5. Insider purchase notices: **DROP**

**Condition:** keep a stock that hits its ceiling if a matched insider purchase notice is open that day (public, and
within the source's 20-session holding period); otherwise sell the next morning.

| | value |
|---|---|
| Triggered positions, 2011-01 to 2026-10 | 4,070 (3,671 sell, 399 keep) |
| Gain over always keeping (**decides**) | **-36 bp, t -0.54** |
| First / second half | +49 bp / -61 bp |
| At 30 and 40 bp round trip | -36 bp |
| Against always selling | +5 bp, t 0.5 |

Notices were rebuilt with the source's own code: 7,350 of 13,228 purchase plans matched to a dated HOSE notice.

**Checks.** Blind rebuild: identical, DROP. No notice counted as open was published after the fact. The source's
matching does prefer the latest headline up to a day after the planned start, so a later one can displace an
earlier one; counting all of them flips 9 cases (-35 bp, t -0.5).

**Limits.** CafeF records are as they stand today; later revisions cannot be seen. History already seen.
Numbers: `results/insider.csv`.
