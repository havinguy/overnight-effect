# Pre-registered rules: low-turnover, near-52-week-high basket (HOSE)

Written and committed before any return was computed. Changes after results are not allowed; a later
clarification must be dated, listed at the bottom, and must say whether returns had already been seen.

## Question
Does a long-only monthly basket of HOSE stocks with low turnover and prices near their 52-week high beat an
equal-weight basket of the same eligible stocks, net of costs? (Background: Huang 2023 long-short, gross, weekly.)

## Data (all downloaded 2026-12-29 into `data/snapshot_20261229/`, not committed)
| item | source | used for |
|---|---|---|
| list of stocks: currently listed + every delisting record | HOSE `api.hsx.vn` | candidate codes |
| daily raw close, matched volume/value per stock (sampled: last <=20 sessions of each half-year from 2012, plus first day) | HOSE | HOSE membership dates, raw/adjusted price factor |
| daily OHLCV, prices adjusted for splits and cash dividends, volume unadjusted | Vietcap (VCI) | prices, returns, volume |
| quarterly balance sheets (paid-in capital) | Vietcap 2018+; CafeF if reachable for earlier years | shares issued |
| VN-Index daily | VCI | benchmark, trading calendar |

**Data end: 2026-11-17** (project `DATA_CAP`). Nothing after it enters any result.

## Universe at signal date s (the last session of a month)
1. **HOSE member**: HOSE's record shows the code trading on HOSE on or before s, and its HOSE record has not ended before s.
2. **History**: at least 252 sessions since its first price, and it traded on at least 40 of the last 60 sessions.
3. **Liquidity floor**: median over the last 60 sessions of daily matched value (raw price x volume, zero on no-trade days) >= **VND 1 billion**.
   Raw price = adjusted close x k, where k = HOSE raw close / VCI close on the latest half-year sample dated <= s. No sample dated <= s: not eligible.
4. **Shares known**: shares issued = paid-in capital / VND 10,000 from the latest balance sheet public on or before s
   (publication date; if the source gives none, or it is before period end, period end + 90 days for quarters, + 120 for years),
   with period end no older than 450 days. No current share count is ever used.

## Signals and basket
- **Turnover** = mean over the last 60 sessions of (matched volume / shares issued), zero-volume days included. Low is good.
- **Closeness to high** = adjusted close(s) / highest adjusted daily close in the last 252 sessions. High is good.
- Percentile-rank each among eligible stocks, average the two ranks, hold the **top 20** equally weighted (1/20 each).
  Ties: higher median value first, then code.

## Trading
- Trade at the close of the **next session** after s (or later, see below). Weights are reset to 1/20 each month;
  only the difference between current and target weights is traded.
- **Price limits** (+/-7%): no buy on a day the stock closes at its high with a return >= +6.5%; no sale on a day it closes
  at its low with a return <= -6.5%. No trade on a day with zero volume.
- An unfilled buy is retried each session for 5 sessions, then left as cash at 0%. An unfilled sale is retried every session until done.
- **T+2**: shares bought at session t cannot be sold before t+2. Sale proceeds may fund buys the same day (brokers advance
  unsettled proceeds; advance fees are not modelled). Robustness: buys 2 sessions after sales.
- **Suspension**: the position is carried at its last price.
- **Delisting from HOSE**: sell at the first available close (other exchange if it moved). If it has not traded for 60 sessions
  and never trades again before the data end, write it off at -100%.
- **Cost**: 40 bp round trip = 20 bp on each side of the value actually traded. Also 20 and 60 bp.

## Benchmarks
- **EW**: equal weight in every eligible stock, same trade day, same limit/suspension rules, same cost on its own traded value.
- **VN-Index**: price index close on the same trade dates, no cost. It omits dividends (about 2%/yr), which favours the
  basket; the Sharpe comparison is also shown with 2%/yr added to the index (sensitivity, not part of the test).

## Sample
Monthly periods from one trade date to the next. First signal: the first month-end, not earlier than December 2012, from which
every later month-end has shares known for at least 90% of the stocks passing rules 1-3. Last period: the last one ending on or before 2026-11-17.

## Verdict (at 40 bp). **KILL unless all four hold**
1. Mean monthly (basket net - EW net) > 0 with Newey-West t >= 2 (lag = floor(4 (T/100)^(2/9))).
2. Mean excess > 0 in both halves of the sample (split at the middle month).
3. Annualised monthly Sharpe (rf = 0) of the net basket above the VN-Index's.
4. Mean excess still > 0 after removing its 12 highest months.

A single primary test, so no multiplicity adjustment to it. Intervals: Newey-West, plus a 6-month block bootstrap.

## Robustness only (cannot rescue a fail; every run is logged in `results/variants.csv`)
Low turnover alone; near-high alone; 10 and 30 stocks; quarterly trading (signals end of Mar/Jun/Sep/Dec); within size
terciles (shares x raw price); by calendar year; 20 and 60 bp; 2-session cash settlement; trade at s+2; and 1,000 random-basket
placebos of 20 stocks that keep each holding with the strategy's own average monthly retention rate (matched turnover).
No parameter is changed after a fail.

## Look-ahead guards
Share counts by publication date; membership from HOSE's own trading record; adjusted-price ratios are unaffected by later
corporate actions; raw/adjusted factor from a sample dated <= s; every filter uses data up to s; delisted names are included.

## Dated clarifications
**2026-12-29, before any return was computed** (no backtest code had been run):
- CafeF's `apiweb.cafef.vn` became reachable and gives quarterly paid-in capital back to 2006, delisted codes included. It is used
  for every quarter; where Vietcap has the same quarter-end (2018+) Vietcap's value and publication date replace it. Annual Vietcap
  statements are used with their publication date. CafeF rows have no publication date, so period end + 90 days.
- Bad capital values are cleaned using past values only: zero/missing rows are dropped; a value below half the previous accepted
  one is replaced by the previous one.
- Shares in the turnover ratio are the count known at s, applied to the whole 60-session window.
- Before 2013-01-15 HOSE's limit was +/-5%, so the blocking threshold is 4.5% there.
- The raw/adjusted factor k at s is applied to the whole liquidity window. Half-year samples are dated by their last session.

**2026-12-29, later the same day, still before any return was computed** (only `check_data.py` had run):
- Vietcap has no series for 36 of the 566 codes with HOSE history. 20 of them never cleared VND 1bn median value in any HOSE
  half-year sample from 2012, so they cannot be selected. For the other 16, CafeF's daily history is used (its adjusted close,
  matched volume, and open/high/low scaled by that day's adjusted/raw ratio). Any still without data are listed in REPORT.md.

**2026-12-29, AFTER a first set of returns had been seen** (run 1: KILL, kept in `results/variants_run1_prefix.csv`). Two code bugs,
no parameter or rule changed:
- Vietcap has placeholder rows with close = 0 (mostly 2016-08-12 and 2018-07-23). They made -100% and +infinity daily returns. Rows with
  no positive close are now treated as no data (the position is carried at its last price).
- The quarterly robustness variant reported quarterly periods as monthly ones. It now trades quarterly and is measured monthly.
