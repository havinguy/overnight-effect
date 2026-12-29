# Closing-auction reversal on HOSE

## Verdict: PASS on the pre-registered rules. Not shown to be capturable.

**Read `VALIDATION.md` first:** a later stress test rates the result *partly* concrete and narrows several statements below.

When the 14:30-14:45 auction pushes a stock away from the market, part of the move is gone by the next open.
The rule sorts on the **final** auction price, which you cannot know before you have to send an ATC order.
Treat it as a timing tilt to paper-test, not a measured saving.

## Main numbers
2024-01-02 to 2026-11-16, 714 days, about 99 stocks a day, 151 stocks in total. bp per trade, against the market.

| | gain, bp | 95% CI | t (NW 5) |
|---|---|---|---|
| **Average of the two groups** | **15.0** | 12.7 to 17.3 | 13.7 |
| Seller (pushed up most) | 20.1 | 16.8 to 23.4 | 13.4 |
| Buyer (pushed down most) | 9.9 | 7.4 to 12.5 | 7.7 |
| First half / second half | 10.1 / 20.0 | 7.8 to 12.2 / 16.6 to 23.4 | 9.5 / 11.9 |

All four conditions hold (above 10 bp; t at least 2; both halves positive; both groups positive).
The first half clears 10 bp by only 0.07, although the rule asked only for halves above zero.

- Auction move, market-adjusted: +90 bp (up group), -80 bp (down group).
- Share gone by the next open: **22%** of an up move, **12%** of a down move.

**What you actually earn differs by side.** The market rose 15.4 bp overnight on average in this sample.
The average of the two groups is unaffected, but each side is:

| Raw, not market-adjusted | gain, bp | 95% CI |
|---|---|---|
| Sell in the auction instead of at the next open | 4.7 (first half -2.2, second 11.5) | -1.6 to 11.5 |
| Buy in the auction instead of at the next open | 25.4 | 18.9 to 30.7 |

So the seller side shows no reliable raw saving.

![Deciles](results/deciles.png)
![Cumulative](results/cumulative.png)

## Robustness (fixed in advance)
![Robustness](results/robustness.png)

| Test | gain, bp | t |
|---|---|---|
| Size: small / mid / large | 15.6 / 18.8 / 13.7 | 11.4 / 12.9 / 8.8 |
| 2024 / 2025 / 2026 | 11.0 / 11.9 / 23.3 | 9.6 / 6.3 / 11.8 |
| Rebalance and expiry days removed | 14.4 | 13.4 |
| Exit at next close | 25.7 | 14.2 |
| Ceiling and floor closes removed | 15.4 | 12.9 |
| **Placebo: sort on the 14:15-14:30 move** | **7.1** | 8.2 |

**The placebo is not zero.** A late move in continuous trading also partly reverses overnight. The auction's
excess over it is mostly a 2025-26 result (see `VALIDATION.md`, section 4).

## Bid-ask bounce
The gain runs from one single-price auction (close) to another (open), so bounce cannot create it directly.
It can only add noise to the sort, through the 14:30 price.

| Check | gain, bp |
|---|---|
| Sort against the 14:15-14:29 average price | 17.9 |
| Drop moves of one tick or less | 22.9 |

Both are above the main number, so bounce does not explain the result. 39% of stock-days have no auction move.

## Independent rebuild
A separate agent rebuilt the main test from `RULES.md` before reading the code: 15.02 bp, t 13.71, same halves,
groups and days. It found no look-ahead in universe or size.

- Fixed after review: ex-dates on non-trading days were not rolled to the next session (1 stock-day; no change at 2 decimals).
- Its checks: the top-200 download filter never dropped a qualifying name; excluding bars stamped 14:30 gives 15.2;
  using only fresh 14:28+ prices gives 15.0; exiting at the 09:15-09:29 average instead of the open gives 25.3.

## Limits
1. **Timing of information.** HOSE shows expected prices during the auction, but no history of them was available.
   Real selection happens before the final price, on a noisier signal.
2. **Your own order moves the auction price.** Not modelled. The rule trades against the push, which helps the
   price you move against, by less as size grows.
3. **Orders cannot be amended or cancelled** during the closing auction (HOSE regulation), and ATC orders have no price limit.
4. **Short, single sample.** About 3 years (1-minute data starts 2023-09-11), mostly a rising market.
5. **Survivorship.** Delisted and transferred names are in the pool, but 35 symbols marked delisted return no data;
   whether any belonged in the top 100 cannot be checked. Only 3 of the 151 stocks used are off HOSE today.
6. **HOSE membership is inferred** from trading hours in the bars, not from an exchange list.
7. **Vendor data.** VCI prices are back-adjusted; the opening 1-minute bar differs from the daily open on 0.3% of stock-days.
8. Costs are taken as zero difference (same commission and tax either way). One night of financing is not netted.
9. The rebalance calendar is an approximation by rule, not the published event list.

## Use on paper
Only for a trade you were going to make anyway. Never a reason to open a position: T+2 rules out the round trip.

1. First run of each month: `python3 closing_auction/paper.py universe` (about 30 minutes).
2. About 14:40-14:44 VN time: `python3 closing_auction/paper.py signal`.
3. After the next day's open: `python3 closing_auction/paper.py settle YYYY-MM-DD`.

`settle` appends to `paper_log.csv`: the backtest list (`final`) and, if step 2 ran, the list you could act on (`signal`).
The gap between the two is the number that decides whether this is usable.

**Unverified:** which price-board field carries the indicative price during a live auction (the market was closed
while this was built). `signal` refuses to make a list if the field does not move; then type prices in with
`--prices file.csv`. `universe`, `signal` and `settle` have not been run live; `check` reproduces backtest dates.

Suggested stop rule, to fix before the first entry: after 60 logged days, drop it if the `signal` gain is below 10 bp.

## Reproduce
`python3 closing_auction/fetch.py` then `python3 closing_auction/analyze.py`. Data is not committed. A re-pull can
differ slightly, because VCI re-adjusts history after corporate actions.
