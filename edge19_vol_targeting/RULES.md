# Edge 19: volatility targeting on VN30F1M: rules

Written and pushed before any result of this rule was computed. No tuning after a fail.

**Question:** is volatility targeting a useful risk tool on VN30F? The source list cites Cederburg et al. (Journal of Financial Economics, 2020), as finding that real-time volatility targeting does not beat plain holding, and calls it a risk tool, not a source of profit (claims not verified here). Test it against that prior.

## Data and returns (cut-off 2026-11-17), same as edge 1
- Front month open and close: `results/level_c_equity_curves.csv` plus `results/futures_roll_gap_inserted_rows.csv` (from 2017-08-11). The front close of 2020-05-21 is a bad print, treated as missing.
- Second-month close (rolls): VNDirect `VN30F2M` in git-ignored `raw/`; missing if more than 3% from the front close or if its daily return differs from the front's by more than 3 points.
- Expiry: third Thursday, or the session before if it is not a session. Roll day: first session after expiry.
- Close-to-close return C(d)/C(d-1) - 1; on a roll day C(d) / second-month close on the expiry day - 1. A day is night (previous same-contract close to open) and session (open to close); a part with a missing price is 0 for every rule.

## Rule
- At each close: vol = standard deviation (ddof 1) of the last 20 close-to-close returns (missing ones skipped within the 20).
- Target = median of all vol values up to that day. The first decision is when there are 250 vol values.
- Wanted weight = min(1, target / vol). The held weight changes only if wanted differs from it by 0.1 or more (the first decision sets it). Trade at the next session's open. Weight held at the expiry close is rolled there.

## Benchmarks
- Constant long, weight 1.
- Constant weight equal to the rule's average session weight over the sample (known only afterwards; a yardstick, not a rule).

## Costs
- 1.6 bp per side on the change in weight; a roll costs 3.2 bp times the weight. VND 100,000 margin fee on the first session of each month, as a fraction of contract value (100,000 x previous close), for every rule. Double cost doubles all of these.

## Pass marks (all needed, else KILL)
1. Alpha of the rule's daily net return against constant long is above 0 with Newey-West (10 lags) t of at least 2.
2. The rule's largest drawdown (compounded) is at most 0.75 of the average-weight benchmark's.
3. Net Sharpe (daily, x sqrt(252)) is above constant long's in both halves (days split by count).
4. Net Sharpe is above constant long's at double cost, full sample.

## Information only (never decides)
- Vol over 10 and over 60 sessions.
- One contract (the form a VND 40-50 million account can trade): held when vol(20) is at or below its expanding median, none otherwise; same timing and costs. Yearly VND profit, worst fall in VND, days below a 17% initial margin, against always holding one contract.

## Already seen on this sample
- Edge 1 (trend rule, same data): constant long made about 11% a year, Sharpe 0.50, largest drawdown -51%; the big falls were in 2018 and 2022; trend rules that went flat cut drawdown.
- Weekly basis signals and a post-weekend short: KILL.
- Overnight returns about 5-7 bp a night (C13).
So the drawdown periods are known to me, and this is not a fresh sample.
