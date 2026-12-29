# VN30F basis test, version 2: extreme readings only

Committed before any v2 number was computed. Nothing here changes after results are seen.

## Rules (as sent by Harry; bar raised to 2.0 because the data is reused)
- Same as v1: data, cutoff 2026-12-26, exclusions, weekly sampling s to s', signal z (annualised carry z-scored on the prior 52 weeks, min 26), within-contract weekly return R, cost c x (|dpos|/2 + roll when pos is not 0), c = 3.3 bp, HAC(4) t, Sharpe = mean/sd x sqrt(52).
- Rule: pos = -sign(z) if |z| > 1.0, else 0. Threshold fixed at 1.0.
- t_net: HAC(4) t of the mean weekly net return over all valid weeks (flat weeks = 0) at 3.3 bp.
- KILL if any: K1 mean gross pos x R over active weeks is not positive in both halves (valid weeks split by count); K2 t_net below 2.0; K3 fewer than 60 active weeks. Otherwise PASS.
- Report, not decisive: thresholds 0.5 and 1.5; costs 0, 2.3, 3.3, 5.3 bp; ex-COVID (Mar-May 2020); excluding roll weeks; 1,000-permutation placebo (seed 20261229); per-year results; slope t on active weeks; break-even cost; max drawdown.
- Charts: cumulative net vs buy-and-hold and v1; z with +/-1 bands and active weeks marked; t_net by threshold with the 2.0 line.

## Definitions fixed now, where the rules are silent
- **v1 definitions** are those of `basis_backtest.py` at commit 9e6733a, including its baseline choices (expiry-day carry left out of later windows; roll inside the hold means s < expiry <= s'; repo prices first).
- **Valid week:** z and R both exist. **Active week:** valid with pos not 0. **Halves:** first n//2 valid weeks and the rest.
- **Invalid weeks** (no z or no R) hold nothing. A cost booked in one (closing a position) is added to the next valid week, so t_net runs over valid weeks only and no cost is lost. Sensitivity: v1's path, with invalid weeks kept as their own observations.
- **Slope t:** regress R on z over active weeks only, in time order.
- **Ex-COVID and ex-roll:** drop those weeks (by s) from evaluation; positions and costs come from the full path. They are reported with the same statistics.
- **Placebo:** shuffle z among valid weeks, rebuild positions and costs, report the share with t_net and net return at least as high as actual.
- **Break-even cost:** total gross / total cost units. **Max drawdown:** on compounded weekly net equity starting at 1.
- **Comparisons:** buy-and-hold and v1 are shown over the same valid weeks.

## What was already known
The v1 results, including its z-against-return scatter, were seen before these rules were written. The same data is used again, so a PASS is weak evidence.
