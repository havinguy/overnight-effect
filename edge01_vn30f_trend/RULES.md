# Edge 1: short-term trend following on VN30F1M: rules

Written and pushed before any strategy return was computed. No tuning after a fail.

**Question:** does a short-term trend rule on VN30F1M beat simply being long, after costs? Starting point: Nguyen, Sensoy, Vo and von Mettenheim (2020, Borsa Istanbul Review): modest gains on the VN30 index at 25 bp a trade, long-only better than long-short.

## Data (cut-off 2026-11-17)
- Front month open and close: `results/level_c_equity_curves.csv` plus `results/futures_roll_gap_inserted_rows.csv` (from 2017-08-11). The front close of 2020-05-21 is a bad print and is treated as missing.
- Second-month close (for rolls): VNDirect `VN30F2M`, kept in git-ignored `raw/`. Treated as missing if more than 3% from the front close, or if its daily return differs from the front's by more than 3 points.
- Expiry: third Thursday, or the session before if it is not a session. Roll day: first session after expiry.

## Returns within one contract
- Close-to-close return: C(d)/C(d-1) - 1; on a roll day C(d) / second-month close on the expiry day - 1.
- A day is split into night (previous same-contract close to open) and session (open to close). If a price needed for a part is missing, that part is 0 for every strategy, and the days are listed.

## Signal and trade
- At the close of day t, for L in 5, 10, 20, 40, 60: vote yes if the mean of the last L close-to-close returns (missing ones skipped) is above 0.
- **Main rule:** long one contract if at least 3 of 5 vote yes, otherwise flat.
- Change position at the next session's open (day t+1). The first signal is at the 60th return.
- A position held at the expiry close is rolled there.
- **Benchmark:** always long, over the same days, same rolls and fees.

## Costs
- 1.6 bp per side (3.2 bp a round trip, includes a tick of slippage a side). A roll while long costs 3.2 bp.
- Margin fee VND 100,000, charged on the first session of each month to strategy and benchmark, as a fraction of contract value (100,000 x previous close).
- Returns are on contract value (1x). Double costs means all of the above doubled.

## Pass marks (all needed)
1. Alpha of the daily net strategy return against the daily net benchmark return is above 0 with Newey-West (10 lags) t of at least 2.
2. Alpha is above 0 in both halves (days split by count).
3. Net Sharpe (daily, x sqrt(252)) is above the benchmark's.
4. Alpha is still above 0 at double costs.
5. The sum of net trade returns is above 0 after removing the best 5% of trades (rounded up). A trade is one unbroken long spell, costs and rolls included.

## Design notes, fixed before results
- The suggested design is kept. The verdict uses the full futures history although the repo calls opens before 2022-11-03 unverified: opens matter here only on days the position changes and in the night/session split. So two checks are reported (not deciding): trading at the next close, which uses no opens to fill, and the sample from 2022-11-03.
- Information only: long-short (short when fewer than 3 vote yes), each single lookback, by year.
- Separate older check, not part of the verdict: the same rule on the VN30 index before 2017-08-10, filled at the next close, 25 bp a side, against holding the index.
- One contract on VND 40 and 50 million: initial margin taken as 17% of contract value; worst fall in VND; sessions where equity was below margin.

## What earlier projects already showed on this sample
- Futures overnight return about 5-7 bp a night (C13); Monday overnight candidate (C17).
- Weekly basis signal: KILL twice (t_net 1.18 and 0.66). Buy-and-hold weekly was about +52% net, 2018-2026.
- Post-weekend short: KILL (t 1.42). Intraday, Tuesday and Wednesday sessions rose and Monday fell.
- No trend or momentum rule had been run on these futures in this repo.
