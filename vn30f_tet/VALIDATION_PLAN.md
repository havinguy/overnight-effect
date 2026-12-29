# Validation plan for the VN30F pre-Tet PASS (dated 2026-12-29)

Committed before any new number. A stress test of the **fixed 5-session rule** in RULES.md:
no new window is chosen, no tuning, every cut run is reported. Data cap stays 2026-11-17.
Trading plan work is out of scope.

## Already seen (so not blind)
Every result in REPORT.md, including Tet 2025-26, VN-Index by year from 2001 (`results/by_year_VNINDEX.csv`)
and the January-March placebo. Abstracts reporting Lunar New Year gains in Vietnam (some using 2000-2019)
and other Asian markets. Not computed yet: other markets, other Vietnamese holidays, other window
lengths beyond 2 and 5, momentum controls.

Common method: "excess" = mean pre-holiday return minus mean ordinary h-session window of the same
year (no daily return inside sessions L-9..L+10 of that holiday or of Tet). Placebo p = one-sided, 10,000
sets, one window per year, seed 20270206. Gross returns unless stated (costs cancel in excess).

## Q1. Does it hold outside the sample that suggested it?
- VN-Index Tets 2001-2012 (before Truong's VN30 start, 2012-02-06). Caveat: other published Vietnamese
  studies overlap these years, so this is outside Truong's sample, not untouched.
  **Supports:** excess > 0 and p <= 0.10. **Against:** excess <= 0. Otherwise inconclusive.
- Tet 2025 and 2026 alone (VN30F and VN-Index): reported; two events are **unanswerable** by design.

## Q2. Other markets (independent evidence)
Same rule before Lunar New Year on: Shanghai Composite, TAIEX, Hang Seng, KOSPI, Straits Times.
Each market's own calendar from its index bars; all years the free source gives, to 2026.
Per market: n, excess, p; also the split before/after 2013.
Pooled: per year, the average excess across markets; 95% bootstrap CI over years.
**Supports:** pooled CI above 0 and >= 3 of 5 markets with p <= 0.10. **Against:** pooled excess <= 0.
Otherwise inconclusive. If data is unreachable: unanswerable.

## Q3. Selection
Family a researcher could plausibly have tried: holidays {Tet, 30 April, 2 September, New Year, Hung Kings}
x sessions h in {1,2,3,5,10} x {before, after} = 50 cells.
Max-statistic test: z = (mean - placebo mean)/placebo sd in each cell; adjusted p = share of placebo
draws whose largest z over all 50 cells >= the observed z of the Tet 5-session pre cell.
Run on VN-Index 2001-2026 (main) and VN30F 2018-2026.
**Supports:** adjusted p <= 0.05 on VN-Index. **Against:** > 0.10. Otherwise inconclusive.
Shrinkage: (a) empirical-Bayes shrink of the Tet estimate toward the 50-cell grand mean; (b) the published
post-sample and post-publication declines of anomalies applied to it. Both reported as ranges, no verdict.

## Q4. Is it Tet, or something else?
- a. Other long closures (the four holidays above), 5 sessions before: Tet excess minus their average,
  permutation p over holiday labels within year. **Supports:** difference > 0, p <= 0.10. **Against:** <= 0.
- b. Same calendar weeks: for each Tet year, windows ending on the same month and day (+/- 3 days) in other
  years, outside Tet periods. **Supports:** Tet mean above the 90th percentile of 10,000 such draws.
- c. Trend or momentum going in: OLS of all ordinary and pre-Tet 5-session returns (VN-Index, non-overlapping
  not required, Newey-West 10 lags) on a Tet dummy and the prior 20-session return; also Tets split by the
  sign of that prior return. **Supports:** Tet coefficient > 0 with p < 0.05.

## Q5. Loss risk (description, not a verdict)
Worst close and low while holding in each trade; worst 5-session VN30F windows of 2020 and 2022 and overall;
the same in VND for one contract; consecutive daily-limit (-7%) arithmetic.

## Q6. Were closure dates known before entry?
For each Tet 2018-2026, the date the closure was announced, with source; and the official 2027 notice.
**Supports:** all nine announced before entry. Years not found are listed as **unverified**.

## Overall answer (fixed now)
"Concrete" means the historical pattern is real and not an artefact of selection. It never means it will
pay in 2027.
- **Concrete:** Q1 VN-Index, Q2, Q3, Q4a and Q4c all "supports", and Q6 has no counterexample.
- **Not concrete:** any of: Q3 "against"; Q1 VN-Index "against"; Q2 "against"; Q4a "against"; a Q6 counterexample.
- **Partly:** everything else.
