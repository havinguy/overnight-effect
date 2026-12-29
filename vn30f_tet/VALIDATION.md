# Is the VN30F pre-Tet result concrete? **No, not by the bar fixed beforehand.** (2026-12-29)

A pre-Tet rise shows up repeatedly in Vietnam, and it looks specific to Tet. It still **failed the
registered selection test**: allowing for 50 holiday/window combinations, the 5-session Tet result on
VN-Index 2001-2026 has **adjusted p = 0.14** (needed <= 0.05 to support; > 0.10 counts against).
Under the rule in [VALIDATION_PLAN.md](VALIDATION_PLAN.md), committed first, one "against" means
**not concrete**. That is not the same as "false". It means history cannot yet separate it from
a good pick among many tries. "Not provable yet" is the honest reading.

**Correction after review:** my registered test reused the same random draws for before- and after-holiday
cells, which made it too lenient. Drawn independently, adjusted p is **0.33** on VN-Index (still against)
and **0.061** on VN30F (no longer "would support"). The verdict is unchanged but depends on the statistic:
scaling each window by its year's volatility gives 0.083 on VN-Index, which would read "partly".
Both are post-hoc (`q3_diagnostic_posthoc.csv`) and do not replace the registered figures.

## Scorecard
| Question | Result | Reading |
|---|---|---|
| Q1 VN-Index Tets 2001-2012 (before Truong's sample) | excess +243 bp, p = 0.052, n=12 | supports |
| Q1 Tet 2025-26 only | VN30F +210 bp excess, p = 0.13, n=2 | unanswerable |
| Q2 Five other Asian markets | pooled +91 bp (CI +28 to +155); 2 of 5 markets at p <= 0.10 (Hong Kong 0.106, a near miss) | inconclusive |
| Q3 Selection, VN-Index 2001-2026 | adjusted p = 0.14 (corrected: 0.33) | **against** |
| Q3 Selection, VN30F 2018-2026 (secondary) | adjusted p = 0.023 (corrected: 0.061) | borderline |
| Q4a Tet vs other long holidays | +181 bp over their average, p = 0.008 | supports |
| Q4b Same calendar weeks, other years | +271 vs +62 bp, p = 0.003 (20 of 26 years testable) | supports |
| Q4c Control for prior 20-day return | Tet +217 bp, t = 3.7 | supports |
| Q6 Closures known before entry | no counterexample in 2018-2026; 2018-2023 not checked at source | supports, weakly sourced |

## What supports it
- Positive on VN-Index before 2012, 2013-2024 (+205 bp, p = 0.002) and 2025-26. In 2001 the index traded
  three days a week with a 2% limit; post-hoc, 2002-2012 alone gives +190 bp, p = 0.07 (reviewer's run).
- Unlike 30 April (+69 bp excess), New Year (+53) or Hung Kings (-109). 2 September is the
  nearest (+151, p = 0.03 unadjusted).
- Present after both rising (+180) and falling (+283) months, so it is not momentum.
- Not a January effect (REPORT.md, post-hoc placebo).

## What weakens it
- **Selection (Q3).** The strongest of 50 cells on VN-Index is Tet with 3 sessions (adjusted p = 0.12),
  so even the best cell does not clear the bar. Volatility differs a lot between years, which this
  statistic ignores; that is why the year-scaled version above reads differently.
- **Shrinkage.** On VN-Index the 50 cells differ no more than noise would produce, so empirical-Bayes
  shrinkage pulls Tet all the way to the grid average: **+49 bp**, not +224. This may be partly an
  artefact: the method assumes independent cells, and these overlap, which understates how much they differ. On VN30F it gives +162 bp
  (95% +27 to +296). After published anomaly decay (26% out of sample, 58% after publication):
  +20 to +120 bp. These are rough.
- **Fading elsewhere.** Other markets: +132 bp pooled to 2012, **+15 bp since 2013** (CI -68 to +94).
  Since 2013 no market is individually distinguishable from zero.
- Vietnam has not faded so far, but its recent years are the ones the idea was drawn from.

## Loss risk (one contract; VND at a round 1,850 points, about 185m notional)
| Case | Loss | VND |
|---|---|---|
| Worst close / low during a past pre-Tet trade | -2.0% / -4.6% | -3.8m / -8.5m |
| Worst 5 sessions of 2022 (from 4 Oct) | -10.3% | -19m |
| Worst 5 sessions of 2020 and overall (from 5 Mar) | -17.0% | -31m |
| Limit-down (-7%) 2 / 3 / 5 sessions running | -14% / -20% / -30% | -25m / -36m / -56m |

No pre-Tet window has contained a crash. That is a small sample, not protection. About 1 in 18
of all 5-session windows lost 5% or more (1 in 9 in 2020 and in 2022). At 17% margin, a 2020-type
week would take the whole posted margin.

## Closure dates
Every 2018-2026 Tet closure was fixed by a government or exchange notice dated before the entry day
([table](results/validation/q6_announcements.csv)). 2024-2026 are confirmed on the exchange's site;
2018-2023 come from press and legal-site summaries. Closest call: 2022.
**2027 is official:** HOSE's notice, posted 2026-12-11, closes **4-10 February 2027**
([api.hsx.vn item 2520608](https://api.hsx.vn/n/api/v1/1/news/2520608)). The planned dates
(27 January, 3 February) match it.

## Literature
- **Truong, Friday & Nguyen (2025)**, full text read
  ([JRFM 18(8):448](https://www.mdpi.com/1911-8074/18/8/448)): VN30 2012-02-06 to 2024-12-31;
  EGARCH excess +0.22% per day in the last 5 sessions, +0.26% in the last 2; also significant in the
  post-futures subsample (2017-08-10 to 2024). That is a split of the same sample, not new evidence.
  No costs, no multiple-testing adjustment.
- Read as **abstract or summary only**:
  - Yuan & Gupta 2014 (six Asian markets, 1999-2012, gains before Lunar New Year);
    Yen et al. 2001 (six markets, 1991-2000); McGuinness 2005 and McGuinness & Harris 2011
    (Hong Kong, China); Teng & Liu 2013 (Taiwan).
  - Fading: Yang & Lee 2016 (Taiwan, shrinking); Tan & Wong 1998 and Wong et al. 2006 (Singapore,
    calendar effects weakened or gone); Chong et al. 2005 (title: decline and reversal of pre-holiday
    effects).
  - General decay after publication: McLean & Pontiff (2016; about 26% out of sample, 58% after
    publication). Jacobs & Muller (2017) find clear post-publication decline only in the US, which
    cuts the other way.
- Vietnamese work overlapping the "early" years: Le 2015; Tran 2020; Pham et al. 2020. So Q1 is outside
  Truong's sample, not outside everyone's.

## What history cannot settle
- Whether it persists, especially once traded and published.
- Why it happens. Nothing here tests a cause.
- How it behaves if a crash lands in the window.

## What live evidence would settle it
Judge each forward Tet by VN30F 5-session net return minus that year's ordinary-window average.
Tets needed to detect it (one-sided 5%, 80% power, normal approximation, so optimistic at very small n;
`results/validation/forward_sample_size.csv`):

| True excess | Noise: VN-Index 2013-2026 | VN30F 2018-2026 | VN-Index 2001-2026 |
|---|---|---|---|
| 313 bp (the headline) | 2 | 3 | 8 |
| 160 bp (shrunk VN30F) | 7 | 11 | 27 |
| 50 bp (shrunk VN-Index) | 69 | 105 | 277 |

So only a large effect in calm years could be judged soon: after 2-3 Tets (2028-2029), or about 7-11
(2033-2037) if the true excess is near 160 bp. A small one never will be, on one trade a year. Tet 2027
alone settles nothing, whichever way it goes.

## Every cut run
`results/validation/`: `q1_out_of_sample`, `q2_markets` (all / to 2012 / 2013 on), `q2_pooled`,
`q2_excess_by_year_bp`, `q3_grid_vnindex`, `q3_grid_vn30f` (all 50 cells each), `q3_shrink_*`,
`q3_diagnostic_posthoc`, `q4a_*`, `q4b_same_weeks`, `q4c_ols`, `q4c_split`, `q5_*`, `q6_announcements`, `forward_sample_size`.
Code: `validate.py`. Departures from the plan: Q4b could not test 6 of 26 years (no same-date window
free of a Tet period), and its
candidates are few and repeated (some years have 1-2), so its p = 0.003 is less precise than it looks. Other markets are Yahoo daily closes, single source, not cross-checked.
