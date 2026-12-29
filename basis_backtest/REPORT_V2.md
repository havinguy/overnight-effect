# VN30F basis test v2: extreme readings only

**Verdict: KILL.** Trading only when |z| > 1 earns a t_net of 0.66, far below the 2.0 bar. It is also below v1's always-in 1.18. Zero cost does not rescue it (0.79).

| Kill test | Result | Pass? |
|---|---|---|
| K1: mean gross on active weeks positive in both halves | +23.3 bp and +21.5 bp | yes |
| K2: t_net at 3.3 bp at least 2.0 | 0.66 | **no** |
| K3: at least 60 active weeks | 111 | yes |

No signal script, paper-trading log or plan was built, since those were for a pass.

## Result
451 valid weeks (2018-03-02 to 2026-12-18), 111 active (59 long, 52 short). The second half starts 2022-07-29.

| Over the same 451 weeks, net of 3.3 bp | v2 | v1 | Buy-and-hold |
|---|---|---|---|
| Total, compounded | 16.8% | 76.9% | 52.0% |
| Mean, % a year | 2.4 | 8.7 | 7.0 |
| Sharpe | 0.22 | 0.42 | 0.34 |
| HAC t | 0.66 | 1.18 | 0.94 |
| Max drawdown | -34.5% | -49.4% | -46.0% |

(v1's figures differ slightly from `REPORT.md`, which also counts the flat weeks with no signal or return.)

- **Gross:** 21.6% total, 2.9% a year, Sharpe 0.26. Mean per active week: +22.3 bp.
- **Slope on active weeks:** -14.8 bp per 1 z, t -0.74. The sign is as expected, but it is not distinguishable from zero.
- **Break-even cost:** 20 bp round trip.

| Round-trip cost, bp | 0 | 2.3 | 3.3 | 5.3 |
|---|---|---|---|---|
| Net, % a year | 2.85 | 2.53 | 2.39 | 2.10 |
| t_net | 0.79 | 0.70 | 0.66 | 0.58 |

## Reported, not decisive
| Variant | Active | Mean active gross, bp: all / H1 / H2 | t_net | Verdict on same tests |
|---|---|---|---|---|
| Baseline, threshold 1.0 | 111 | 22 / 23 / 21 | 0.66 | KILL (K2) |
| Threshold 0.5 | 239 | 3 / 11 / **-6** | 0.01 | KILL (K1, K2) |
| Threshold 1.5 | 53 | 28 / 17 / 39 | 0.49 | KILL (K2, K3) |
| Without Mar-May 2020 | 105 | 11 / **-2** / 21 | 0.28 | KILL (K1, K2) |
| Without roll weeks | 63 | 40 / 39 / 40 | 0.82 | KILL (K2) |

- **COVID:** six active weeks in Mar-May 2020 supply the whole first-half profit.
- **Placebo (1,000 shuffles, seed 20261229):** 24% of shuffles had a t_net at least as high, so the result looks like chance.

| Year | Active weeks | Mean active gross, bp | Net, % |
|---|---|---|---|
| 2018 | 9 | 34 | 2.3 |
| 2019 | 14 | 144 | 21.1 |
| 2020 | 14 | 28 | 2.1 |
| 2021 | 5 | 30 | 1.0 |
| 2022 | 15 | -94 | -14.4 |
| 2023 | 7 | -46 | -3.7 |
| 2024 | 20 | 11 | 1.4 |
| 2025 | 13 | 23 | 1.8 |
| 2026 | 14 | 59 | 7.5 |

2019 alone gives more than the whole period's compounded return.

## Process and checks
- **Order:** the rules were committed and pushed in `PREREG_V2.md` (commit 328fd25) before the v2 script existed. Nothing changed afterwards.
- **Code:** `basis_v2.py` imports v1's data, signal, returns, costs and HAC; only the position rule and the v2 reporting are new. v1's files are unchanged.
- **Independent rebuild:** a second agent, working from the rules without my v2 code or results, got the same verdict and the same figures: 451 / 111 weeks, 22.30 / 23.30 / 21.45 bp, t_net 0.66, break-even 20.1 bp, max drawdown -34.5%, placebo 0.24. It had done the v1 check, so it already knew v1's numbers.
- **Cost of dropped weeks:** booking them as separate weeks, as v1 did, gives t_net 0.67.

## Limits
- The data was used for v1, whose results were known when these rules were written.
- The limits in `REPORT.md` still apply: one source for second-month prices, inferred holidays, no dividends, and a signal computed from the same close it trades at.

## Reproduce
`python3 basis_backtest/basis_v2.py` from the repo root. It downloads prices if `basis_backtest/raw/` is missing (see `README.md`), then writes `results_v2/` and `charts_v2/`.
