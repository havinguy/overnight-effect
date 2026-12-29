# Claims (same conventions as ../CLAIMS_REGISTER.md; status: supported / undetermined / untestable / retired; CI = 95%)
Kept here rather than in the root register because this study was asked to live entirely in this folder. Figures are monthly,
net of 40 bp, 166 months (signals 2012-12 to 2026-09, last period ends 2026-11-02).

| # | Claim | Evidence | Status | CI / strength |
|---|---|---|---|---|
| C34 | The pre-registered basket beats the equal-weight eligible basket net of costs: +0.52%/month. **Verdict KILL.** | results/variants.csv, verdict.json | undetermined | NW t 1.31, CI -0.25..1.29; block bootstrap -0.28..1.33 |
| C35 | The excess is positive in both halves. First +1.14% (t 3.37); second (from 2019-12) -0.10% (t -0.16). | results/posthoc.json, variants.csv | undetermined; gate 2 fails | second-half CI -1.36..1.16 |
| C36 | The excess survives removing its 12 best months: -0.16%/month. | results/variants.csv | undetermined; gate 4 fails | [none] |
| C37 | Net Sharpe above VN-Index: 1.04 vs 0.61 (0.71 with 2%/yr dividends added to the index). | results/variants.csv, posthoc.json | supported vs the price index only; undetermined vs index + 2%/yr | difference CI 0.10..0.78; with dividends -0.00..0.67 |
| C38 | Its excess exceeds all 1,000 random 20-stock baskets with matched turnover (placebo mean -0.18%, 95th pct +0.12%). | results/placebo.csv, verdict.json | supported as a ranking against random picks only; not evidence the excess differs from 0 (C34) | [none]; 0 of 1,000 |
| C39 | Near-high signal alone: +1.04%/month (t 2.93). Small size tercile: +1.11% (t 4.14). | results/variants.csv | undetermined: robustness variants, picked after seeing results, no out-of-sample test | CI 0.34..1.73 and 0.59..1.64, unadjusted for 13+ variants |
| C40 | The excess comes with low market exposure: beta 0.55 to equal weight; +3.0%/month in down months, -1.4% in up months. | results/posthoc.json | supported as a description (post hoc) | beta CI in posthoc.json |
| C41 | A separate rebuild from RULES.md gives the same verdict: +0.54%/month, t 1.38; monthly basket returns correlate 0.999. | results/monthly_returns_rebuild.csv, variants_rebuild.csv | supported | [none] |
| C42 | Raising the liquidity floor to VND 10bn would pass all four gates (t 2.14), on a 147-month sample. | results/variants_rebuild.csv | undetermined: one of 4 alternative floors, chosen after a fail; not a result | do not use |
| C43 | Huang's long-short spreads carry over to a tradable long-only basket in this sample. | C34-C36 | undetermined | the weekly long-short design itself was not replicated |
