# Closing-auction reversal: pre-registered rules

Written 2026-12-29, before any next-open return was computed. Probes done before writing:
endpoint coverage, bar labels, field contents. No auction move or next-open return was computed.

## Data
- VCI chart endpoint `OHLCChart/gap-chart`, `ONE_MINUTE` bars (bar-start labels, VN time). History starts 2023-09-11.
- **Cut-off: 2026-11-17** (DATA_CAP). Nothing after it is requested or used.
- Full pull into a new dated, gitignored snapshot `data/raw_closeauction_20261229/`. `data/raw/` is not touched.
- Prices are VCI back-adjusted. `accumulatedValue` (million VND, unadjusted) is used for traded value.
- Ex-dates: VCI events API, codes DIV and ISS, `exrightDate`.
- Market cap (size split only): VCI quarterly `statistics-financial`.

## Universe (point in time)
- Symbol pool: every 3-letter STOCK in the VCI symbol list, boards HSX, HNX, UPCOM, DELISTED.
- Download candidates: any symbol ever in the month-end top 200 by trailing 60-day median (close x volume, daily bars).
- Re-selected monthly, using only the 60 trading days before the month:
  - on HOSE: no 1-minute bar before 09:15 or after 14:45 in the window;
  - traded on at least 40 of the 60 days;
  - median daily traded value at least VND 10 bn (liquidity floor);
  - top 100 by that median.
- A stock-day with a bar before 09:15 or after 14:45 (day t or t+1) is dropped.

## Prices
- P1430: close of the last bar labelled 14:00 to 14:29 on day t.
- Auction close C: close of the 14:45 bar on day t.
- Next open O: open of the first bar on the next trading day.
- Auction move a = ln(C / P1430). Overnight ON = ln(O / C).

## Exclusions
- Missing P1430, C or O: stock-day dropped (no fill-forward). Counts reported.
- t+1 is an ex-date for the stock: dropped.
- |ON| > 7.5% (beyond the HOSE band: unrecorded corporate action or bad data): dropped.
- Days with fewer than 50 eligible stocks: dropped.
- Ceiling and floor closes **stay in the main test** (the trade tested is on the fillable side: selling at a ceiling, buying at a floor).

## Main test
- Each day t, n = round(10% of eligible). Up group: n largest a. Down group: n smallest a. Ties at the cut-off share weight equally.
  Ranking by a is identical to ranking by a minus the market's auction move.
- Market overnight move m = equal-weighted mean ON of that day's eligible stocks.
- Seller's gain (up group) = -(ON - m). Buyer's gain (down group) = ON - m.
- Daily gain g = (mean up-group gain + mean down-group gain) / 2.
- t-statistic: Newey-West, 5 lags, on the daily series g (one observation per date). Plain date-level t and a
  block-bootstrap 95% CI are also reported.
- Halves: first and second half of the sample's trading dates.

## Decision
**PASS only if all hold; otherwise KILL:**
1. mean g > 10 bp;
2. NW t >= 2.0;
3. mean g > 0 in each half;
4. mean up-group gain > 0 and mean down-group gain > 0.

## Costs
Order timing for a trade that will happen anyway: commission and the 0.1% sale tax are paid either way, and both
alternatives are single-price auctions. **Cost difference taken as zero.** Not modelled: price impact of the order,
and one night of financing (opposite sign for buyer and seller).

## Robustness (reported; cannot turn a KILL into a PASS)
1. Size: market-cap terciles within each day (latest quarter ended before the month), sorted within tercile.
2. By calendar year.
3. Removing auction dates that are: VN30F expiry (third Thursday, or the prior trading day); third Friday of Mar/Jun/Sep/Dec
   (ETF rebalancing); last trading day of Jan/Jul (VN30 review takes effect), Apr/Oct (VNDiamond/VNFinLead), and
   Feb/May/Aug/Nov (MSCI). These are calendar approximations.
4. Next close instead of next open (market = equal-weighted close-to-next-close).
5. Removing ceiling and floor closes (close-to-previous-close move of 6.5% or more in absolute value, at the day's high or low).
6. Placebo: sort on ln(P1430 / P1415) instead of a (P1415 = close of last bar before 14:15); same gain.

## Bid-ask bounce checks (reported)
1. Sort on ln(C / VWAP 14:15-14:29) instead of a.
2. Drop stock-days where |C - P1430| is at most one price tick.
3. Average auction move of each group, in bp and ticks, and the share of it reversed by the next open.

## Known limit, stated up front
The sort uses the final auction price. A live trader only sees the indicative price before 14:45, and ATC orders
move it. A PASS therefore means the reversal exists, not that it can be captured at the backtested size.
