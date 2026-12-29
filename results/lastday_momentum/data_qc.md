# Late-day momentum: data quality

Source: DNSE 1-minute VN30F1M/F2M (primary); VCI and VNDirect as checks.

## Coverage
| series | bars | days | first | last |
| --- | --- | --- | --- | --- |
| dnse F1M 1m | 468563 | 1934 | 2018-08-13 09:00:00 | 2026-11-17 14:45:00 |
| dnse F2M 1m | 292855 | 1934 | 2018-08-13 09:00:00 | 2026-11-17 14:45:00 |
| vci F1M 1m | 191109 | 791 | 2023-09-11 09:00:00 | 2026-11-17 14:45:00 |

Trading days (union of daily bars) since first DNSE bar: 2064. Days with no DNSE F1M minute bar: 130: 2018-10-19, 2020-07-16, 2020-07-17, 2020-07-20, 2023-03-22, 2023-03-23, 2023-03-24, 2023-03-27, 2023-03-28, 2023-03-29, 2023-03-30, 2023-04-03, 2023-04-04, 2023-04-05, 2023-04-06, 2023-04-07, 2023-04-10, 2023-04-11, 2023-04-12, 2023-04-13, 2023-04-14, 2023-04-17, 2023-04-18, 2023-04-19, 2023-04-20, 2023-04-21, 2023-04-24, 2023-04-25, 2023-04-26, 2023-04-27, 2023-04-28, 2023-05-04, 2023-05-05, 2023-05-08, 2023-05-09, 2023-05-10, 2023-05-11, 2023-05-12, 2023-05-15, 2023-05-16, 2023-05-17, 2023-05-18, 2023-05-19, 2023-05-22, 2023-05-23, 2023-05-24, 2023-05-25, 2023-05-26, 2023-05-29, 2023-05-30, 2023-06-01, 2023-06-02, 2023-06-05, 2023-06-06, 2023-06-07, 2023-06-08, 2023-06-09, 2023-06-12, 2023-06-13, 2023-06-14, 2023-06-15, 2023-06-16, 2023-06-19, 2023-06-20, 2023-06-21, 2023-06-22, 2023-06-23, 2023-06-26, 2023-06-27, 2023-06-28, 2023-06-29, 2023-06-30, 2023-07-03, 2023-07-04, 2023-07-05, 2023-07-06, 2023-07-07, 2023-07-10, 2023-07-11, 2023-07-12, 2023-07-13, 2023-07-14, 2023-07-17, 2023-07-18, 2023-07-19, 2023-07-20, 2023-07-21, 2023-07-24, 2023-07-25, 2023-07-26, 2023-07-27, 2023-07-28, 2023-07-31, 2023-08-01, 2023-08-02, 2023-08-03, 2023-08-04, 2023-08-07, 2023-08-08, 2023-08-09, 2023-08-10, 2023-08-11, 2023-08-14, 2023-08-15, 2023-08-16, 2023-08-17, 2023-08-18, 2023-08-21, 2023-08-22, 2023-08-23, 2023-08-24, 2023-08-25, 2023-08-28, 2023-08-29, 2023-09-05, 2023-09-06, 2023-09-07, 2023-09-08, 2023-09-11, 2023-09-12, 2023-09-13, 2023-09-14, 2023-09-15, 2023-09-18, 2023-09-19, 2023-09-20, 2023-09-21, 2024-03-05, 2024-03-11, 2024-03-14.

## Time zone and session hours (ICT)
| year | days | median_bars | min_bars | first_bar_mode | last_bar_mode | first_bar_min | last_bar_max |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2018 | 98 | 243.0 | 240 | 09:00 | 14:45 | 09:00 | 14:45 |
| 2019 | 250 | 243.0 | 92 | 09:00 | 14:45 | 09:00 | 14:45 |
| 2020 | 249 | 243.0 | 232 | 09:00 | 14:45 | 09:00 | 14:45 |
| 2021 | 250 | 243.0 | 197 | 09:00 | 14:45 | 09:00 | 14:45 |
| 2022 | 249 | 243.0 | 225 | 09:00 | 14:45 | 09:00 | 14:45 |
| 2023 | 126 | 243.0 | 241 | 09:00 | 14:45 | 09:00 | 14:45 |
| 2024 | 247 | 243.0 | 235 | 09:00 | 14:45 | 09:00 | 14:45 |
| 2025 | 249 | 241.0 | 132 | 09:00 | 14:45 | 09:00 | 14:45 |
| 2026 | 216 | 241.0 | 241 | 09:00 | 14:45 | 09:00 | 14:45 |

Bars outside 08:45-11:30 / 13:00-14:45: 1. Bars stamped 14:30-14:44: 1546. Bars stamped 11:30: 1534.

## Missing minutes (DNSE F1M, days that have any bar)
| window | minutes missing | days with none |
| --- | --- | --- |
| 13:00-13:59 | 0.07% | 0 |
| 14:00-14:29 | 0.06% | 0 |
| 14:45 (ATC) | 0.52% | 10 |
A minute with no trade has no bar, so a small missing share is not by itself an error.

Duplicate timestamps: 0. Bars with non-positive or inconsistent OHLC: 0.

## Contract rolls (volume test)
| days | n | median F2M/F1M volume |
| --- | --- | --- |
| expiry days | 92 | 0.215 |
| first day after expiry | 92 | 0.002 |
| all other days | 1747 | 0.004 |
F2M volume on the day after expiry / F2M volume on expiry day: median 0.013, share below 0.2: 0.99 (n 92).
A collapse on the day after expiry means VN30F1M then holds the old F2M contract, so that day's same-contract previous close is F2M's.

Roll days where F2M volume did NOT collapse: 2018-10-19.

## Second source: DNSE vs VCI minute bars
From 2023-09-11: bars in both 188144, DNSE only 1183, VCI only 2965.
| field | equal within 0.05 pt | largest gap (points) |
| --- | --- | --- |
| open | 99.612% | 17.5 |
| high | 99.792% | 17.5 |
| low | 99.796% | 10.4 |
| close | 99.134% | 10.0 |

## 5-minute fill
Overlap with 1-minute days: 97769 five-minute bars; open equal 99.989%, close equal 99.960%. Days filled from 5-minute bars: 126 (median 51 bars a day). Days still with no intraday bar: 2018-10-19, 2020-07-16, 2020-07-17, 2020-07-20.

Combined series: 2060 days, 2018-08-13 to 2026-11-17.

Dates with two daily rows (last kept): dnse 12, vci 0, vnd 0.

## Daily closes: DNSE 14:45 bar (combined series) vs daily bars
| against | days | equal within 0.05 pt | days off by > 1 pt | largest gap |
| --- | --- | --- | --- | --- |
| DNSE daily | 2032 | 99.56% | 7 | 36.9 |
| VCI daily | 2035 | 99.95% | 1 | 3.9 |
| VNDirect daily | 2049 | 100.00% | 0 | 0.0 |

Days off by more than 1 point against VCI daily: 2022-11-09.
