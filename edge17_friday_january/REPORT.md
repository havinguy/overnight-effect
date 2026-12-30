# Edge 17, the Friday effect: **KILL**

Buying at Thursday's close and selling at Friday's did not beat other sessions. All four conditions
failed, and t is nowhere near the 2.6 bar for five weekday tries. Fridays 2009 to 2026-11-17, without
Tet periods and pre-holiday sessions.

| Condition (3.2 bp + margin fee unless said) | Result | |
|---|---|---|
| 1. VN-Index excess > 0, t >= 2 | **-3.6 bp**, t = -0.82 (n=782; net -1.3 against +2.3) | fail |
| 2. Both halves | 2009-17 +3.0; 2018-26 **-10.4** bp | fail |
| 3. VN30F net > 0 at both costs | -0.3 bp; at 6.4: -3.5 (n=408) | fail |
| 4. Without the best 5% | VN-Index excess -17.8; VN30F net -15.4 bp | fail |

Cost is not the whole story: before any cost Friday is only +3.3 bp over other sessions (t = 0.75).

## Information only
| Weekday (VN-Index) | Gross, bp | Excess after cost, bp | t |
|---|---|---|---|
| Monday | -11.6 | -25.0 | -4.6 |
| Tuesday | +4.0 | -5.7 | -1.2 |
| Wednesday | +13.5 | +6.3 | 1.3 |
| Thursday | +3.1 | -6.7 | -1.5 |
| Friday | +5.7 | -3.6 | -0.8 |

- **Friday open to close:** -0.2 bp gross.
- **Since 2023:** excess -27 bp (t = -3.0); VN30F net -12.6 bp.
- **January** (18 Januaries, 219 sessions): +14.5 bp a day against +2.3 in other months, t = 1.2; 11 of 18
  Januaries rose. Not distinguishable from other months.
- **One VN30F contract, VND million:** 2017 +2.8, 2018 +9.9, 2019 +1.1, 2020 +6.8, 2021 +10.4, 2022 -16.9,
  2023 -4.1, 2024 -5.2, 2025 -18.5, 2026 -8.4. Total about **-22m**.
- **The source's claim:** the gross Friday gap was +11 bp before 2018 (t = 1.8, short of significant) and
  -5 bp since. That fits a fade; it does not show that futures listing caused it.

## What is questionable
- **Not blind:** overnight weekday results in this repo and published Friday results had been seen.
- **Changed after the first result:** the first run silently dropped 13 post-expiry Fridays with no
  front-month bar. The rebuild caught it; the repo's roll-gap audit says the second-month row is the new
  front contract on those days. Using it moved VN30F net from +1.8 to -0.3 bp. Still KILL either way.
- The margin fee on the VN-Index sample uses the index level as the price (about 3.7 bp of the 6.9 bp
  cost). Without the fee, excess is +0.1 bp (rebuild's test): still a fail.
- Calendar is as it happened; fills at the close are assumed. The Monday figure was not pre-registered as
  a test and is not a trade recommendation.

## Checks
A subagent rebuilt it from RULES.md alone: same VN-Index figures, weekdays, January and verdict, and after
the gap fix the same VN30F figures. No look-ahead found. No alternative it tried (fee, exclusions,
ordinary-session definition) passes.

Reproduce: `python3 fetch.py && python3 run.py`. Vendor prices stay in the gitignored `data/`.
