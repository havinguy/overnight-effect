# Limit-up buy strategy: rules and pass marks (2026-12-29)

Committed before any result. **No price data has been loaded for this and no backtest has run.** It waits for a
data source that may lawfully be used. Paper only. Earlier verdicts stand; note that the earlier work tested
*exits* only, so nothing yet supports buying.

## The strategy

1. **Universe:** HOSE stocks; median matched value of the previous 20 sessions at least VND 10bn (day b excluded).
2. **Signal (day b):** the stock is at its ceiling near the close.
3. **Buy:** a limit order at the ceiling price into the closing auction. It fills at the auction close.
4. **Money:** VND 50m (40m as a check), 5 slots, each one fifth of current equity (compounded), whole lots of
   100. One position per stock. Orders are placed only for free slots; more candidates than free slots are
   chosen at random. An unfilled order leaves the slot in cash for that day.
5. **Sell:** ATO at the first sellable open, **b+3** (shares arrive in the afternoon of b+2). Locked at the floor
   all day (high <= floor) or no trade: repeat next session. Open at the floor but higher later: sold at the
   floor. On daily bars the sale fills at the open for up to 10% of that day's matched volume; the rest at that
   day's close.
6. **Sale money** can buy again at the same day's close.
7. **Costs:** 0.15% on buys and sales, 0.1% sales tax. Dividends and rights through the exchange reference price.
   A stock that never trades again is worth zero.

**Changed from the proposed structure:** the clause "if it closes at the ceiling on b+2 or later, wait for the
next open" is dropped. With the plain exit at b+3 it gives the same trade. b+3 is chosen as the plain exit
because it is the earliest possible, adds no parameter, and the framework found no evidence that holding after a
ceiling adds value.

## Fills

The close is not known when the order is placed, and daily bars do not show the price at 14:30 or the queue.

| case | ceiling touched, closed below it | closed at ceiling, traded below it during the day | closed at ceiling, locked all day |
|---|---|---|---|
| **all-filled** | no order | filled | filled |
| **pessimistic (decides)** | filled at the close | filled with probability 25% | never filled |

Also reported: the pessimistic case with 0%, 50% and 100% in the middle column.

- **all-filled** uses the close to pick the signal (look-ahead) and fills everything. It is an upper case.
- **pessimistic** takes every day that touched the ceiling as an order. It includes days that had already fallen
  away by 14:30, which the strategy would not order, so it is a harsh case, not an estimate.

## Data

Any source giving, per stock and day: raw open, high, low, close, reference, ceiling, floor, matched volume and
value; plus VN-Index open and close. Daily bars only. 2011-01 to 2026-11-17, delisted names included.

## Pass marks (pessimistic case)

Per filled trade: net return after costs. t-statistics clustered by buy date.

1. mean net return > 0 with t >= 2;
2. positive in 2011-2018, in 2019-2026, and from KRX (2025-05-05);
3. mean of (trade minus a random liquid stock bought at the same close, sold the same way) > 0 with t >= 2;
4. at least 95% of 1,000 draws end with more than the starting capital.

**PASS:** all four. **KILL:** the all-filled case also fails mark 1 or 3. **NOT SHOWN:** otherwise; the result
then depends on fills that daily data cannot settle. No tuning afterwards.

## Reported, no mark

Yearly gain in VND and percent; share of losing draws; worst fall; spread over draws; by year; fill counts;
each trade less VN-Index (close of b to close of b+2, because the index open is unreliable in 2021); 40m.
