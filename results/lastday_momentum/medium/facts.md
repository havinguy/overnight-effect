# Source of every number in post.md

Paths are relative to `results/lastday_momentum/`.

**Before publishing**
- The repo link in the post points at `main`. It works only after PR #8 is merged (or change it to the branch).
- It is written in your name. Check the description of you, "I wrote down" and "my written rules" (Claude Code drafted them from your brief), and open the paper's abstract yourself before keeping "I rely on its abstract".
- Your project instructions say publication is frozen until the project formally concludes. Decide that before posting.

| Number or statement in the post | File |
|---|---|
| Score 1.956 against 2.0; 471 trades; +7.3 bp after costs; fail | summary.csv (MAIN), REPORT.md |
| 30 stocks in VN30 | definition of the index |
| Paper: more than 60 futures, 1974-2020, last 30 minutes, hedging | excerpt of the abstract of Baltussen et al. (2021), read on SciSpace; includes the reversal finding; full text not read |
| Paper title, authors, year, DOI | OpenAlex record for 10.1016/j.jfineco.2021.04.029 |
| "University student from Ho Chi Minh City" | as described in your request; not checked |
| "A score of 2 is a common bar" | general statistical convention |
| Exit 14:30 1.62, entry 14:15 1.56, no expiry days 1.81 | summary.csv |
| Futures began trading August 2017 | your brief; not checked against an exchange source |
| 2 p.m., 2:45 p.m., top quarter of 250 days, 4.3 bp, four conditions, 100 trades | RULES.md |
| "About one time in twenty" for a score of 2 | standard normal approximation, not a result of this study |
| August 2019 to November 2026 | REPORT.md |
| Gross 11.6 bp, score 3.11 | summary.csv (gross) |
| Chart 1: about 55% and 34% | extra_numbers.csv (total_gross_pct, total_net_pct) |
| 147 trades, 77% of net gain, 2.4 bp in other years | extra_numbers.csv |
| Halves 11.6 bp and 2.2 bp after costs | summary.csv (first half, second half) |
| Chart 2 yearly values | summary.csv (year rows) |
| Smaller-move days: 5.1 bp gross (3.21), 0.8 bp net | summary.csv (placebo rows) |
| Rebuild got the same trades and score | REPORT.md, "Independent rebuild" |
| 2.26, 2.03, 2.03 (13:59), 1.89, 1.80; the three above 2.0 also meet the other conditions | alt_readings.csv (post hoc; half means and n) |
| Cost 2.3 bp: 2.49; 6.3 bp: 1.42 | summary.csv |
| Range about 0 to 15 bp | summary.csv (MAIN ci_lo -0.04, ci_hi 14.87) |
| None usable for August 2017 to August 2018 | REPORT.md, "Data" |
| Data from August 2018; 126 days filled; 99.96%; missing period; days with no data | data_qc.md |
| Price source is a broker chart feed (DNSE) | data_qc.md, RULES.md |

Charts are computed from trade returns by `src/lastday_momentum_medium.py`. None shows a price series.
