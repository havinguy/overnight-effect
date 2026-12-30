# 4. Closing-auction push: **DROP**

**Condition:** sell the morning after a ceiling close if the stock reached the ceiling only in the closing auction
(its 14:00-14:29 price was lower); keep if it was already there.

| | value |
|---|---|
| Usable triggers, 2023-09-11 to 2026-10 | 1,015 (113 sell, 902 keep) |
| Gain over always keeping (**decides**) | **+10 bp, t 0.59** |
| First / second half | +30 bp / -4 bp |
| At 30 and 40 bp round trip | +10 bp |
| Against always selling | -8 bp, t -0.1 |

**Dropped cases:** 49 (no 14:45 bar, no 14:00-14:29 bar, or both), as the source's rule requires. They behave
differently from the rest, but counting them as keep (+9.5 bp, t 0.59) or as sell (-3.8 bp, t -0.17) still drops
the combination (rebuild's figures).

**Checks.** Blind rebuild: identical main figures, DROP. No look-ahead: day t's bars, sale the next morning.
Numbers: `results/auction.csv`.
