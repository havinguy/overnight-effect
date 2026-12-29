# Rules: jump-model regime filter on VN-Index

Frozen before any strategy result was computed. The script reads the settings from the JSON block
below and writes this file's SHA-256 and the freeze time into its results. Do not edit after a run.

Source method: Shu, Yu, Mulvey (2024), arXiv 2402.05272v3 (read in full for sections 2-4).
Fitting code: the first author's package `jumpmodels==0.1.1`.

```json
{
  "features": {"dd_halflife": 10, "sortino_halflives": [20, 60], "warmup_returns": 120},
  "n_states": 2,
  "n_init": 10,
  "seed": 0,
  "train_days": 1000,
  "online_lookback_days": 1000,
  "validation_days": 667,
  "refit_months": [1, 7],
  "penalty_grid": [0, 5, 15, 35, 50, 70, 100, 150],
  "delay_days": 1,
  "cost_round_trip_bp": 40,
  "fut_cost_round_trip_bp": 3.3,
  "ma_window": 200,
  "annualisation": 252,
  "delay_variants": [2, 5],
  "cost_variants_bp": [20, 60],
  "bootstrap": {"block_days": [20, 60], "reps": 10000, "seed": 0}
}
```

## Method (as in the paper)
- Features from daily close-to-close returns r: downside deviation DD = sqrt(EWM mean of min(r,0)^2),
  halflife 10; Sortino = EWM mean of r / DD (both at the same halflife), halflives 20 and 60.
- Two-state jump model: loss 0.5*||x - theta||^2 plus penalty lambda per state change; 10 k-means++ starts,
  keep the lowest objective.
- The state with the higher cumulative return in the training window is Bull.
- Centroids refit every six months (first trading day of January and July) on the latest training window.
- Online state for day t: best state path over the last `online_lookback_days` ending at t, take the last state.
- Penalty reselected monthly: for each grid value, run the 0/1 strategy (with the delay and costs) on the
  online states of the trailing validation window; take the highest Sharpe.

## Changes to the paper and why
| Item | Paper | Here | Why |
|---|---|---|---|
| Training window and online lookback | 3000 days | 1000 | VN-Index file has 3,884 days. Paper needs 5,000 before the first test day. |
| Validation window | 8 years (~2016 days) | 667 | Same one-third scaling as training. |
| Return input | excess over 3-month T-bill | raw return | User's rule: cash earns zero. No T-bill series used. |
| Cost | 10 bp one way | 20 bp one way (40 round trip) | User's rule. |
| Penalty grid | not stated | 0,5,15,35,50,70,100,150 | All values the paper names (Table 3, "typical" 50-100). |
| Feature warm-up | not stated | drop first 120 returns | Two halflives of the slowest feature. |
| Feature scaling | "standardized", window not stated | mean/sd of the training window only | No look-ahead. No clipping (paper does not process outliers). |
| First fit | calendar schedule | first day with 1000 feature days, then Jan/Jul | Avoids losing up to six months. |
| Refit data cut | "latest training window" | ends at the previous day's close | Strictly causal. |
| Penalty timing | chosen at day t applies to t+2 | chosen on data up to the last close of the previous month; used for this month's signals, then the normal delay | Same effect, one step simpler. |

Choices the paper does not cover: ties in validation Sharpe go to the largest penalty; a validation run
that never invests scores Sharpe 0.

## Trading
- State from data up to close t; trade at close t+1. So the position earning the close(t-1)->close(t)
  return is the state of day t-2 (delay d: state of day t-1-d).
- Bull: 100% index. Bear: cash, zero return.
- Cost 20 bp per switch (one way), including the first entry. Buy-and-hold pays the entry too.
- Test starts at the first day whose position comes from a walk-forward state, and ends 2026-11-17.
  All strategies use exactly those days.
- Moving-average benchmark: Bull if close > 200-day simple average at close t; same delay and cost.

## VN30F1M
- Same VN-Index positions on the same days. Prices: `level_c_equity_curves.csv` plus
  `futures_roll_gap_inserted_rows.csv` (front-month close).
- Expiry E = third Thursday, or the last VN-Index trading day before it. R = next trading day.
  Return on R = F1M close(R) / F2M close(E) - 1 (both the new contract). F2M from VCI,
  `data/VN30F2M_vci.csv`. The contract jump is never a return.
- 1x notional. 1.65 bp per switch; plus 3.3 bp on R if the position is held over from E.
  Buy-and-hold pays the same.
- A day missing from the futures file takes no return; the next return spans it.

## Measures
- Sharpe: mean/sd of daily returns * sqrt(252), cash rate zero.
- Worst drawdown: from the running peak of equity that starts at 1.
- Halves: the test days split into two equal halves; drawdown measured afresh in each.

## Verdict (all on unrounded numbers, base settings)
PASS only if all four hold; otherwise KILL.
1. VN-Index strategy Sharpe > buy-and-hold Sharpe.
2. |worst drawdown| <= 0.75 * buy-and-hold's.
3. |worst drawdown| < buy-and-hold's in the first half and in the second half.
4. On VN30F1M: |worst drawdown| < buy-and-hold's and Sharpe >= buy-and-hold's.

## Reported, not deciding
Comparison with the 200-day filter; block-bootstrap 95% interval for the Sharpe difference; number of
switches and time in cash; results by calendar year; delays of 2 and 5 days (penalty reselected with that
delay, as the paper does); costs of 20 and 60 bp round trip (same base signal); each fixed penalty in the
grid; the VN-Index signal applied to the VN30 index. Every variant run is logged in `results/variant_log.csv`.
