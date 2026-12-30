# Edge 20, 12-month momentum on HOSE: **KILL**

Hold the top fifth by return from 12 months ago to 1 month ago, monthly, against equal weight of all eligible stocks.
180 months to 2026-11; median 145 eligible names. Rules: [RULES.md](RULES.md) (229b86a, before any return).

| pass gate (15.4 bp costs) | value | |
|---|---|---|
| 1. Mean monthly excess > 0, t >= 2 | +0.14% a month, t 0.56 | **fail** |
| 2. Positive in both halves | +0.60% / -0.31% | **fail** |
| 3. Positive at 40 bp | +0.09% | pass |
| 4. Positive without the best 5% of months | -0.15% | **fail** |

Yearly growth 7.7% against 6.2% for equal weight; worst fall 59% against 49%. Since 2023: +0.05% a month.

**Information only:** 6-month formation -0.05% (t -0.2); no skipped month +0.23% (t 0.8); top 10 +0.02% (t 0.1).
The bottom fifth lagged by 0.71% a month (t -2.8): past losers did badly, but holding past winners did not pay.

**By year** (basket minus universe, average per month): positive in 2011-2016, 2018, 2019, 2021 and 2024-2026;
negative in 2017, 2020, 2022 and 2023 ([by_year.csv](results/by_year.csv)).

## Checks
- **Blind rebuild from the rules:** KILL, +0.16% a month, t 0.62, halves +0.59% / -0.26%, 40 bp +0.11%, without the
  best 5% -0.13%. It used a stricter HOSE test than the first run, which exposed the bug below.
- **A bug in my data adapter, fixed after the first run:** cheap HNX stocks passed the HOSE test by price rounding
  (834 eligible stock-months). First run: -0.02% a month, t -0.07, KILL. Both are KILL.
- **Adjusted prices:** on Vietcap's own adjusted closes the excess is +0.46% (t 1.2), second half -0.32%: still KILL.
  Daily returns differ from mine by more than half a point on 0.7% of days.
- Look-ahead: none found in selection. The engine uses later last-trade dates only for exits and write-offs.

## Limits
History already seen by earlier projects. Prices begin 2010-10. Data is the limit-up snapshot, not edge 15's, so
levels are not comparable with that project. Files: `results/`; code: `src/` (`engine.py` is edge 15's, unchanged).
