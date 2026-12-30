# Numbers in post.md and where each comes from

Paths are under `limitup/`. bp = basis points (100 bp = 1%).

| in the post | value in file | file, row |
|---|---|---|
| 22,838 cases, 466 stocks | 22838, 466 | diagnostics.csv: events, symbols_with_events |
| about 2.2% / 2.20% | 219.67 bp | results.csv: main, all events |
| CI 2.12% to 2.28% | 211.72, 227.63 bp | results.csv: main, all events |
| median 1.85% | 185.35 bp | diagnostics.csv: median_x_bp |
| 81% ahead | 0.8130 | diagnostics.csv: share_x_positive |
| 1.75% and 2.56% | 175.25, 256.47 bp | results.csv: main halves |
| every year positive; 1.3% (2011) to 3.2% (2021) | 125.62 to 318.03 bp | results.csv: year |
| placebo 0.03% | 3.39 bp | results.csv: placebo up days |
| 1 in 20 worse by 1.5%+ | -150.82 bp | diagnostics.csv: x_p05_bp |
| 1 in 100 worse by 4.0%+ | -397.91 bp (rounds to 4.0%) | diagnostics.csv: x_p01_bp |
| nothing picks out losers reliably | worst-5% share by group, 1.5% to 10% | validation_cuts.csv: Q5 |
| 3,339 cases since September 2023 | 3339 | validation_q1.csv: events |
| 63%, 31%, 20%, 4% | 0.6277, 0.3115, 0.2040, 0.0404 | validation_q1.csv: order_*_le_10pct |
| 90% pass mark | fixed beforehand | VALIDATION_PLAN.md: Q1 |
| 1.99% vs 2.10% | 198.69, 210.49 bp | validation_cuts.csv: Q2 |
| 85% over 15 minutes (post hoc) | 0.8541 | validation_posthoc.csv: all, 09:15-09:29, 0.1 |
| 24 delisted codes; average to 2.19% | 218.62 bp | validation_cuts.csv: Q7 pooled |
| 275 cases from 10 codes, 1.31% | 131.14 bp, 275, 10 | validation_cuts.csv: Q7 CafeF events alone |
| second program passed on daily prices | 220.05 bp | REPORT.md "Independent rebuild"; validation_cuts.csv: Q6 |
| 7% band, 5% before 15 January 2013 | rule | RULES.md: Exchange and ceiling |
| VND 1 billion floor; 0.25% costs; end date | rule | RULES.md: Event, Costs, Data |
| T+2: shares arrive two trading days later | press and broker pages, not the rulebook | VALIDATION.md: HOSE rules |

Cited papers were read as abstracts only (VALIDATION.md, Literature).

Chart files: 1 is a drawing; 2 and 3 use results.csv; 4 uses validation_q1.csv
(`python3 src/limitup_medium_charts.py`).

Before publishing: the project link points at the working branch. If the pull request is merged and the branch
deleted, change it to `.../tree/main/limitup`.
