# Edge 22, turn of the month: **KILL**

Buy at the close of the second-to-last session of the month, sell at the close of the third session of the
next. 2009 to 2026-11-17. Of 214 month turns **133 were kept**; 26 dropped for Tet, 55 for a holiday
closure.

| Condition | Result | |
|---|---|---|
| 1. VN-Index excess > 0, t >= 2 | +8.9 bp a day, **t = 1.40** (532 window days) | fail |
| 2. Both halves | 2009-17 +2.2; 2018-26 +15.7 bp | pass |
| 3. VN30F net per window > 0 at both costs | +50 bp; stress +47 bp (69 windows, 54% winners) | pass |
| 4. Without the best 5% of windows | **VN-Index excess -0.8 bp**; VN30F +8.5 bp | fail |

## Information only
| Variant | VN-Index excess, bp a day (t) | VN30F net per window, bp |
|---|---|---|
| Holiday windows left in (188) | +14.8 (2.67) | +73 |
| Last session only | -3.3 (-0.38) | -16 |
| First three sessions only | +11.9 (1.57) | +55 |
| Since 2023 (29 windows) | -7.5 (-0.69) | -12 |

**One VN30F contract, VND million:** 2017 -0.3, 2018 +9.6, 2019 -1.9, 2020 +12.4, 2021 +12.4, 2022 +5.1,
2023 +5.3, 2024 -9.3, 2025 -0.5, 2026 -1.1. Total +31.7; the last three years lost.

**Futures prices:** no window without one.

## What is questionable
- **The source's claim fits, loosely.** With holiday windows left in, t is 2.67; without them 1.40. The
  difference between the two was not tested, and the version with holidays is not a second chance at a pass.
- **The positive VN30F mean rests on a few windows:** +50 bp falls to +8.5 without the best 4 of 69.
- **Not fully blind:** January and post-New-Year returns had been seen (RULES.md).
- Condition 2 is fragile (first half +2 bp). Shifting entry or exit by one session changes condition 4;
  the rebuild tested that, and doing it here would be tuning.
- Closures are taken from the calendar as it happened; fills at the close are assumed.

## Checks
A subagent rebuilt it from RULES.md alone: same window counts, VN30F figures and verdict (VN-Index excess
8.88 against 8.90 bp). Condition 1 failed in every alternative it tried. It found no look-ahead on kept
windows, assuming closures were announced before entry.

Reproduce: `python3 fetch.py && python3 run.py`. Vendor prices stay in the gitignored `data/`.
