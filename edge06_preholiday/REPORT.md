# Edge 6, pre-holiday without Tet: **PASS, weakly**. Paper test at most

**Not a blind test:** this session had already seen these one-session returns (RULES.md). A pass is a
reason to paper-trade, not proof.

Trade: buy at the close two sessions before a New Year, Hung Kings, 30 April or 2 September closure,
sell at the next close. 69 events 2009 to 2026-11-17, about 4 a year.

| Condition | Result | |
|---|---|---|
| 1. VN-Index excess over ordinary sessions, t >= 2 | +28 bp net (31 vs 3), t = 2.26 | pass |
| 2. Positive in both halves | 2009-17 +49 bp; **2018-26 +6 bp** (t = 0.38) | pass |
| 3. VN30F net mean | +28 bp, 35 events, 66% winners | pass |
| 4. Double cost (6.4 bp) | index +25 bp (t = 2.00); VN30F +25 bp | pass |
| 5. Without the best 3 | index +15 bp; VN30F +15 bp | pass |

**One VN30F contract:** about VND 1.0m a year (9.0m over 2017-2026), net of 3.2 bp. 2020 made 4.6m of
it; **2024, 2025 and 2026 each lost** (-1.4m, -0.3m, -0.5m).

| Information only | VN-Index excess, bp | VN30F net, bp |
|---|---|---|
| 2 / 3 sessions before | +43 / +75 | +3 / +15 |
| First session after | -1 | -29 |
| New Year (n=17) | +25 | +26 |
| Hung Kings (n=19) | +3 | -7 |
| 30 April (n=19) | +38 | +59 |
| 2 September (n=18) | +30 | +32 |

## What is questionable
- **The effect has nearly gone on the index since 2018.** VN30F still shows +28 bp on a small sample,
  and lost money in the last three years.
- **The pass is close.** A plain pooled-variance t is 1.86 (fail); the rules fixed Newey-West.
  Counting only closures within 0-1 day of the holiday date, which drops substitute days, also fails.
- **Look-ahead:** dates come from the calendar as it happened. Fixed holidays are known ahead;
  government working-day swaps (some Aprils, 2024-2026) were **not checked** for announcement dates.
- **Calendar:** matches the exchange's 2026 notice as read earlier in this session; other years rest on
  VN-Index bars and fixed holiday dates. One unexplained closed weekday, 2009-12-07, is not traded.
- One futures event (2021-04-29) has no vendor bar. Per-holiday rows overlap where 30 April and Hung
  Kings are close. Fills at the close are assumed.
- Le (2015) was read as an abstract only.

## Checks
A subagent rebuilt it from RULES.md and the data: same 69 events, index figures, t and verdict. Its
VN30F mean was 24 bp, not 28, because it held the second-month contract on exits after that month's
expiry, against the rule; it passes either way. RULES.md did not spell out expiry: third Thursday, else
the previous session.

Reproduce: `python3 fetch.py && python3 run.py`. Vendor prices stay in the gitignored `data/`.
