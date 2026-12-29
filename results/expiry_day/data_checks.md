# Expiry-day test: data checks

Verdict of the run: KILL. Expiry mean sits at percentile 1.9 of the random-Thursday placebo.

Expiries: 53, traded 53. Missing inputs: none.
Expiry days moved off Thursday by a holiday: 2024-04-17 (Wednesday), 2026-02-13 (Friday).
Next sessions more than 4 calendar days later: 2023-01-19 -> 2023-01-27, 2026-02-13 -> 2026-02-23.
F2M volume next session / F2M volume on expiry day: below 0.2 on 47 of 47 expiries (confirms the series had switched contracts).
Expiry days using 5-minute index bars: 0.

## VN30 14:45 bar vs daily closes (test days)
| against | days | within 0.5 bp | largest gap bp |
| --- | --- | --- | --- |
| vci daily | 222 | 99.1% | 34.7 |
| vnd daily | 222 | 99.1% | 34.7 |
| dnse daily | 222 | 100.0% | 0.0 |

VCI 1-minute index bars in common: 179154 from 2023-09-11; within 0.5 bp on 99.62%.
