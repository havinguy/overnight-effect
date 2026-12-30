# Pre-registered rules: buying new HOSE listings after they start trading

Written, committed and pushed before any return was computed. Later changes: dated, at the bottom, saying whether returns
had been seen.

## Question
The source list says Vietnamese IPOs were underpriced by 38 to 49% (2005-2012; not read, unverified). A small investor
rarely gets the offer price, so: does buying the stock **after it starts trading on HOSE** beat the market?

## Already seen on this sample (not fresh)
Earlier projects on the same universe and prices: equal weight about 8% a year; liquid losers lagged; cheap stocks trailed;
limit-up-heavy stocks lagged a little the next month (not significant), which leans against buying hot new listings. New
listings themselves have not been looked at.

## Trades
- **Listing:** every code whose first HOSE session (HOSE's own trading record) is on or after 2012-01-01. Moves from HNX or
  UPCoM count. Delisted names included.
- **Session n** = the n-th market session counting the first HOSE session as 1.
- **Liquidity:** median over sessions 1-5 of HOSE's matched trading value (unadjusted, from HOSE; a day with no record is 0)
  >= VND 1 billion.
- **Entry:** close of session 5. If it closes at its ceiling (adjusted return >= +6.5% and close at the day's high; 4.5% before
  2013-01-15) or does not trade, try the next, up to 5 more sessions (6 to 10). Otherwise no trade.
- **Exit:** close 120 market sessions after entry. If it closes at its floor (<= -6.5% at the low) or does not trade, sell at
  the next session that allows it. After it has left HOSE, sell at the next traded close. Never traded again: -100%.
- A trade whose 120-session exit date falls after 2026-11-17 is left out, whatever happened to the stock.

## Benchmark
At the entry session, buy in equal weight the standard liquid universe of the last month-end before it (HOSE member, 252
sessions of history, traded 40 of the last 60, median value >= VND 1 billion), hold to the trade's exit session, sell. It
pays the same costs. The universe exists from the end of June 2012, so earlier entries are left out.

## Cost
2.7 bp on buys, 12.7 bp on sales. Stress: 40 bp round trip (20 / 20). Both sides of the comparison pay.

## Pass (all four), otherwise KILL
Net excess per trade = stock's net return - benchmark's net return.
1. Mean > 0 with t >= 2, standard error clustered by entry quarter.
2. Positive in both halves (trades ordered by entry date, split at the middle trade).
3. Positive at 40 bp.
4. Positive without the best 5% of trades (rounded up).
Fewer than 30 trades: **NO VERDICT**. No tuning after a fail.

## Information only
Holding 20, 60 and 250 sessions; first-time listings against moves from another exchange (a move = the price series starts
more than 30 days before the first HOSE session); average gain from the first open to the 5th close (what a later buyer
misses); by entry year; mean against median.
