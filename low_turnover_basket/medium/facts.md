# Every number in post.md and where it comes from (paths relative to low_turnover_basket/)
| number(s) | source |
|---|---|
| 20 stocks; VND 1 billion floor; next day's close; 0.40% round trip; the four tests; bar t = 2 | RULES.md |
| "about 14 years"; 166 months; January 2013 to early November 2026 | results/verdict.json (primary.months, first_signal, last_period_end) |
| +1.14% (t 3.37); -0.10% (t -0.16); late 2019 split | results/posthoc.json (first_half, second_half, first_half_t, second_half_t, second_half_starts) |
| second-half interval -1.36% to +1.16% | results/posthoc.json second_half.nw_ci95 |
| "last seven years" | results/posthoc.json second_half.from / to (2019-12 to 2026-11) |
| 17.0% / 8.4% / 10.7% a year | results/variants.csv PRIMARY: cagr, cagr_ew, cagr_index |
| worst fall 27% / 49% / 43% | results/variants.csv maxdd, maxdd_index; results/posthoc.json no_writeoff.maxdd_ew_under_rules |
| +0.52% a month, t 1.31, interval -0.25% to +1.29% | results/variants.csv PRIMARY: excess_pm, nw_t, nw_lo, nw_hi |
| without 12 best months -0.16% | results/variants.csv without_best12 |
| Sharpe 1.04 vs 0.61; 0.71 with 2%; gap range touches zero (-0.00 to 0.67) | results/variants.csv; results/verdict.json sharpe_index_plus_2pct; results/posthoc.json sharpe_minus_vnindex_plus_2pct_boot_ci95 |
| moves "about half as much" (beta 0.55) | results/posthoc.json beta_to_equal_weight |
| 73 falling months +3.0%; 93 rising months -1.4% | results/posthoc.json |
| 2020 14% vs 45%; 2021 37% vs 96%; 2022 -5% vs -48% | results/by_year.csv |
| two mistakes; primary unchanged | RULES.md dated clarification; results/variants_run1_prefix.csv |
| 23 of 566 stocks | results/data_check.json (21 missing, 566 codes) plus KTB and PTK (REPORT.md) |
| write-offs removed still fails | results/posthoc.json no_writeoff |
| "running total" chart: about 94 by late 2019, peak about 104 in early 2020, about 29 at the low in early 2022, ends near 86 | results/monthly_returns.csv (cumulative sum of excess) |
| separate rebuild, same verdict | results/variants_rebuild.csv, monthly_returns_rebuild.csv |
| "from 2013 ... 52 weeks" | definition, RULES.md |

Outside this repo: Huang, Liu and Shu (2023), Pacific-Basin Finance Journal, doi 10.1016/j.pacfin.2023.102176. **Abstract only was read**
(through the Consensus search service). The paper's weekly 0.27% / 0.33% spreads are not quoted in the post: they were not checked.

Added after review:
| number(s) | source |
|---|---|
| from late 2019 compounded 11.2% vs 9.6% a year | results/posthoc.json second_half.compound_a_year |
| difference between halves could be luck | results/posthoc.json second_minus_first |
| moves 0.55% per 1% of the mix; swings about two thirds | results/posthoc.json beta_to_equal_weight, basket_vol_over_ew_vol |
| 2023 0% vs 27%; 2022 more than half of the running lead | results/by_year.csv; posthoc.json excess_2022_sum / excess_all_sum |
| low turnover alone +0.38% (t 1.13); near-high alone +1.04% (t 2.93) | results/variants.csv |
| stricter floor passes on a shorter period | results/variants_rebuild.csv |
| "about a year of price history" | RULES.md universe rule 2 |
