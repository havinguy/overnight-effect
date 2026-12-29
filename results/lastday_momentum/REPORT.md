# Late-day momentum on VN30 futures: **KILL**

On big-move days, following the direction from 14:00 to the 14:45 close earned **+7.3 bp per trade after a 4.3 bp cost**,
with **t = 1.956 against a required 2.0**. Three of the four conditions hold; the t condition fails. The rule was fixed before
any return was computed (`RULES.md`), so this is a kill. No paper-trading script was built.

## Main test (2019-08-22 to 2026-11-17)

| Condition | Result | Met |
|---|---|---|
| Mean net return > 0 | +7.30 bp (block-bootstrap 95% interval -0.04 to +14.87) | yes |
| Newey-West t >= 2.0 | 1.956 (plain t 1.84) | **no** |
| Both halves > 0 (split 2023-04-10) | +11.64 bp (n 254, t 2.27) and +2.21 bp (n 217, t 0.41) | yes |
| At least 100 trades | 471 | yes |

Win rate 53.7%. Gross of cost: +11.6 bp (t 3.11).

![Cumulative return](chart_cumulative.png)

Most of the net gain came in 2020 and 2021. From 2022 to mid-2025 the cumulative net line went roughly nowhere.

## Robustness (fixed in advance; none can change the verdict)

| Variant | n | Mean net bp | NW t |
|---|---|---|---|
| Cost 2.3 bp | 471 | 9.30 | 2.49 |
| Cost 6.3 bp | 471 | 5.30 | 1.42 |
| Exit 14:30 | 474 | 5.59 | 1.62 |
| Entry 14:15 | 471 | 5.28 | 1.56 |
| Longs | 272 | 4.37 | 1.06 |
| Shorts | 199 | 11.30 | 1.78 |
| Expiry days removed | 452 | 6.88 | 1.81 |
| Placebo: smaller-move days, net | 1306 | 0.81 | 0.51 |
| Placebo: smaller-move days, gross | 1306 | 5.11 | 3.21 |

![Robustness](chart_robustness.png)

![By year](chart_by_year.png)

By year (mean net bp, n): 2019 +3.0 (12), 2020 +19.8 (92), 2021 +15.2 (55), 2022 +4.9 (83), 2023 0.0 (38),
2024 -6.0 (59), 2025 +6.9 (79), 2026 +2.5 (53). Only 2020 has t above 2.

The placebo is near zero net but clearly positive gross. Following the day's direction also paid before cost on quiet days,
so the gross effect is not specific to big-move days. The difference between the two groups was not tested.

## Independent rebuild

A separate agent rebuilt the main test from `RULES.md` and the data alone, without seeing the code or results. It got the
same 471 trades, mean, t, halves and verdict, and found no look-ahead that affects the decision.

It also showed the verdict is close to the line. These are **post hoc** and do not count:

| Reading | NW t | Why it is not the result |
|---|---|---|
| Ignore the 5-minute fill (n 433) | 2.26 | breaks the data rule; changes the threshold window |
| Previous close from `VN30F1M` on roll days | 2.03 | compares two different contracts |
| Treat bar stamps as bar ends | 2.03 | the data support start stamps (a 13:00 bar exists, last heavy minute 14:29) |
| Enter at the 14:01 open | 1.89 | slower, more realistic fill |
| Enter at the 14:05 open | 1.80 | slower fill; second half +0.2 bp |

## Data

- DNSE 1-minute bars, 2018-08-13 to 2026-11-17 (frozen boundary). **August 2017 to August 2018 was not available**, and the
  250-day warm-up moves the first trade to late 2019.
- 1-minute bars are missing for most of 22 Mar to 21 Sep 2023 and a few other days. DNSE 5-minute bars fill 126 days; where
  both exist, the close matches on 99.96% of bars. Four days have no intraday bar.
- 14:45 closes match VNDirect daily closes on 100% of 2,049 days and VCI daily on 99.95% (within 0.05 point).
- VCI 1-minute (2023-09 onward) matches DNSE closes on 99.1% of common bars.
- The continuous series moves to the next contract the day after expiry (volume test, 91 of 92 rolls); those days use the
  second-month previous close. 27 trades fall on such days.
- Session on the bars: 09:00-11:30 and 13:00-14:45 Vietnam time, unchanged in 2018-2026 apart from one stray bar.
- 3 signal days dropped for a missing 14:45 bar; 14 days had no signal. Full checks: `data_qc.md`.

## Limits

- Fills are assumed at the 14:00 bar's open and the auction price, with a flat 4.3 bp. Slippage and auction size were not
  measured.
- Trade returns are summed, not compounded, with one unit per signal. No margin or drawdown sizing.
- One market, about seven years, one primary test. The second half alone cannot be told apart from zero.
- Price vendors are unofficial public chart feeds. No exchange tick data.

## Reproduce

```
python3 src/fetch_intraday_lastday.py     # paced download into data/raw_intraday/ (gitignored)
python3 src/lastday_momentum_qc.py
python3 src/lastday_momentum.py           # needs matplotlib
```
