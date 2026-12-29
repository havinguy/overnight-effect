# Pre-registered rules: VN30F overnight-news test
Written before any return/signal result was computed. Not edited after.

## Data
- VN30F1M daily open/close: results/level_c_equity_curves.csv + the 14 rows of futures_roll_gap_inserted_rows.csv.
  After 2026-11-17: VNDirect dchart. No bar dated on or after the run date (may be in progress).
  Where VNDirect and the repo file overlap, the repo file wins.
- VN30 index: results/VN30_decomposed.csv (from 2018-11-21). Not extended.
- Vietnamese trading calendar: union of futures and index dates.
- S&P 500 daily close: FRED series SP500 (Yahoo ^GSPC / Stooq only if FRED cannot serve it).
- Bitcoin: Binance spot BTCUSDT 15-minute klines (public data archive; starts 2017-08-17).
- Excluded from all return statistics: 2020-05-21 (bad print).
- Expiry day = third Thursday of the month, or the trading day before if that is not a trading day.

## Timing (Vietnam = UTC+7, no DST; US via America/New_York)
For Vietnamese trading day t with previous trading day p:
- SPX_t = close(last US session dated < t) / close(last US session dated < p) - 1.
  US session dated d closes 16:00 New York = 03:00/04:00 Vietnam on d+1. No US session in window => 0.
- BTC_t = P(t 08:45 VN) / P(p 14:45 VN) - 1, P(T) = close of the last 15m bar that ENDS at or before T.
  If that bar ends more than 6 hours before T: missing.

## Signal and trade
- z_x = x_t / std(x over the 250 trading days BEFORE t), sample std (ddof=1), no demeaning of x_t.
- S_t = (z_SPX + z_BTC) / 2.
- Trade when |S_t| >= 75th percentile (linear interpolation) of |S| over the 250 trading days before t.
  Position = sign(S_t). Enter at day's open, exit at day's close, one contract. Expected sign: positive.
- Return r_t = close/open - 1. Net = position*r_t - cost. Cost per round trip 3.3 bp (also 2.3, 5.3).

## Statistics
- Slope: OLS r_t = a + b*S_t on all days with S_t, Newey-West 4 lags.
  Halves: the same days split into two equal counts in time order.
- Trade t-stat: mean net return per trade, Newey-West 4 lags over the sequence of trades.
- Sharpe: daily net series (0 on no-trade days, from first day a trade was possible), x sqrt(250).
- Drawdown: peak-to-trough of the running SUM of net returns (constant one-contract notional).

## Verdict (futures only)
KILL if b <= 0 in either half, OR mean net return per trade at 3.3 bp has Newey-West t < 1.5. Otherwise PASS.
Index: same code and same two criteria. If the index passes and the futures do not, report it as
stale index opens, not a tradable edge. Index opens are unreliable 2019 to mid-2021.

## Robustness (does not decide the verdict)
S&P only; Bitcoin only (each with its own threshold); trade every day (sign of S); without 2020-03-01..2020-05-31;
without expiry days; entry one tick (0.1 pt) worse; by year; long and short separately;
1,000 placebo shuffles (permute S-based positions across eligible days; seed 20261229).
Every variant run is written to out/variant_log.csv.

## Clarification added before any result (no S&P data downloaded yet)
- Missing values (exchange outage): that day has no signal; rolling std and threshold use the
  non-missing values among the previous 250 days and need at least 240 of them.
