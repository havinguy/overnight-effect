# Numbers in post.md and where each comes from
Paths are relative to `closing_auction/`.

| In the post | Value | Source |
|---|---|---|
| about 100 stocks a day | 99.3 (151 distinct) | results/summary.json `names_per_day` |
| Jan 2024 to Nov 2026, 714 days | 2024-01-02..2026-11-16 | results/summary.json; results/main.csv |
| "a quarter" reversed in the US | about 24% by next open | Jegadeesh and Wu, introduction excerpt via search index (VALIDATION.md §8) |
| European liquid stocks: move stayed | abstract | Comerton-Forde and Rindi (scispace record) |
| 14:30 to 14:45, single price, no amend or cancel, expected prices shown | rule text | HOSE Decision 22/QĐ-HĐTV (VALIDATION.md §7) |
| T+2 | settlement rule | ../src/option_c_t2_equity.py header; ../results/option_c_summary.md |
| 15,000 dong on 10 million | arithmetic: 10,000,000 x 0.0015 | - |
| pass rule: >10 bp, t>=2, both halves, both groups | | RULES.md |
| 15.0 bp; range 12.7 to 17.3 | | results/main.csv `main` |
| halves 10.1 and 20.0 | | results/main.csv |
| 22% and 12% reversed | 0.224, 0.125 | results/summary.json `moves` |
| decile chart | | medium/deciles.csv |
| same number from a second program | 15.02 | REPORT.md, "Independent rebuild" |
| held when market falling (18.9), and after removing top ten stocks (13.1) | | results/validation.csv, Q5 |
| four pre-14:30 attempts, none passed | 7.1, 4.9, -28.0, 12.7 | results/validation.csv, Q1 |
| placebo 7.1 bp | | results/robustness.csv `placebo 14:15-14:30 sort` |
| by year, auction 11.0 / 11.9 / 23.3 | | results/robustness.csv `year ...` |
| by year, earlier move 9.9 / 5.4 / 5.9 | | results/posthoc.csv `registered placebo, ...` (post hoc) |
| habit-only ranking 23.1 bp | 23.14 | results/posthoc.csv (post hoc) |
| one pre-14:30 attempt 12.7, first half 7.8 | 12.72, 7.84 | results/validation.csv, Q1 |
| about 12 to 14 bp after stock habits | 11.9 to 13.9 | results/posthoc.csv (post hoc) |
| market about 15 bp higher at the open | 15.4 | results/summary.json `absolute.market_overnight_bp` |
| buyers 25.4; sellers 4.7, -1.6 to 11.5 | | results/validation.csv, Q2 |
| 100m order about 1.5%; 500m about 7% of auction value | 1.47%, 7.3% (median, selected stock-days) | results/validation.json `order_size` |
| under three years | 2.9 years | results/summary.json |
| delisted names without data | 35 symbols | REPORT.md, Limits (from the rebuild agent; not in a result file) |

**For Harry to confirm before publishing:** the self-description ("a university student from Ho Chi Minh City") was
given to Claude in the writing request, not taken from the repo.
**Repo link:** points at the branch `claude/fervent-curie-70l7ej`. Change it to `main` if the branch is merged.

**Voice:** the post is in the first person. Claude Code ran the tests and wrote the draft; adjust any "I" sentence that does not fit.
