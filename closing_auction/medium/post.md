# The Last 15 Minutes on Vietnam's Stock Market Partly Undo Themselves

*When the closing auction pushes a stock, some of the push is gone by morning. That still isn't a strategy.*

When the last 15 minutes of trading push a stock on the Ho Chi Minh Stock Exchange (HOSE) away from the rest of the market, part of that move is usually gone by the next morning. I measured it on about 100 of the most traded stocks from January 2024 to November 2026. It is real enough to measure, and much harder to use than the headline number suggests.

I'm Harry, a university student from Ho Chi Minh City, and I research Vietnamese markets.

## What a closing auction is

For most of the day, HOSE matches buy and sell orders one at a time, as they arrive. From 14:30 to 14:45 it does something different. It collects orders for 15 minutes and then matches them all at a single price. That is the closing auction, and the price it produces is the day's closing price.

A lot of money cares about that one price. Funds that track an index, for example, are judged against it. So some orders arrive at the close because they must, not because someone has news. If they lean heavily one way, they can push the price further than the news justifies. If so, the price should drift back.

Others have looked at this elsewhere. A study of US closing auctions by Jegadeesh and Wu (I read an excerpt of its introduction) found that about a quarter of the auction's price impact reversed by the next open. A study of European markets by Comerton-Forde and Rindi (I read only the abstract) found the opposite for large, liquid stocks: the auction move stayed. So it was not obvious what Vietnam would show.

![Timeline of the HOSE close: last continuous price at 14:30, one auction price at 14:45, opening price next morning](1_timeline.png)

*The comparison: trade at price A today, or at price B tomorrow morning.*

## Why this is about timing, not trading

In Vietnam you cannot buy shares in the auction and sell them the next morning. Shares take two trading days to arrive (called T+2 settlement). So I asked a narrower question. Suppose you have already decided to buy or sell. Is it better to do it in today's closing auction, or wait for tomorrow's opening price?

## The test, with rules set first

Each day I ranked stocks by how far the auction moved them: from the last price before 14:30 to the closing price. I took the tenth pushed up most and the tenth pushed down most.

For the first group, I measured what a seller gained by selling in the auction instead of next morning. For the second, what a buyer gained by buying in the auction. I compared each stock with the average stock that night, then averaged the two groups.

I count the gain in basis points. One basis point is 0.01%, so 15 basis points is 15,000 dong on a 10 million dong order.

Before computing any next-morning result, I wrote the rules down and saved them with a timestamp. To pass, the average gain had to be above 10 basis points. It had to be too large to be plausibly luck (a t-statistic of at least 2, a standard yardstick). It had to be positive in both halves of the period, and in both groups.

## What happened

It passed. The average gain was 15.0 basis points over 714 trading days. The likely range (95% confidence) was 12.7 to 17.3. The two halves gave 10.1 and 20.0.

The pattern is orderly. The harder the auction pushed a stock up, the more it lagged the market overnight. The harder it pushed a stock down, the better it did.

![Bar chart: next overnight move against the market falls steadily from stocks pushed down most to stocks pushed up most](2_deciles.png)

*Stocks sorted into ten groups by auction move, from most pushed down to most pushed up.*

Not all of the move comes back. About 22% of an upward push and 12% of a downward push was gone by the next open.

A second program, written separately from the same rules, got the same number. The result also held after stretches when the market had been falling, and after removing the ten stocks that contributed most.

## The catch

The test ranks stocks using the final auction price. Nobody knows that price when placing an order.

HOSE does show an expected price while the auction is running. But I could not find any history of those expected prices, so I could not test what a real trader would have got. And under HOSE rules, an order in the closing auction cannot be changed or cancelled.

I also tried ranking stocks only on information available by 14:30. None of my four attempts met the bar I had set.

## Three more reasons for caution

**Part of it is not about the auction.** As a check, I ran the same test ranking stocks on their move from 14:15 to 14:30, ordinary trading just before the auction. That also "worked", earning 7.1 basis points. In 2024 the auction ranking was barely better than this. The clear gap appears in 2025 and especially 2026.

![Bar chart by year: ranking on the auction move beats ranking on the earlier move by little in 2024 and by a lot in 2026](3_by_year.png)

*Blue ranks on the auction move. Gray ranks on the 15 minutes before it.*

**Part of it is the stocks' own habits.** Some stocks tend to do better or worse overnight than others, month after month. When I adjust for that, about 12 to 14 basis points remain. I added this check after seeing the main result, so treat it as weaker evidence.

**The selling side is weak.** The numbers above compare each stock with the market. A real person gets the actual price change. In this period the average stock opened about 15 basis points higher than it had closed the day before. So buyers who used the auction saved 25.4 basis points on average, but sellers saved only 4.7, with a likely range from a loss of 1.6 to a gain of 11.5. I cannot say sellers saved anything.

![Bar chart: buying in the auction saved 25.4 basis points, selling saved 4.7 with a range that includes zero](4_sides.png)

*Actual savings for the two groups, without comparing with the market.*

## What I cannot know from history

- What you would get ranking on the expected price shown during the auction.
- How far your own order would move the price. In the stocks selected, a 100 million dong order was typically about 1.5% of the money traded in the auction. A 500 million dong order was about 7%, enough that I would not assume the same price.
- How this behaves in a long falling market. The period is under three years.
- Whether my data misses anything. It comes from a broker's public feed, and some delisted companies return no data at all.

The way to find out is to record the expected prices live, every day, before knowing the outcome.

## What you can take from it

If you have already decided to trade, a sharp move in the closing auction is a small clue that waiting until morning may cost you, especially if you are buying a stock the auction just pushed down. It is a small average over thousands of cases. On any single day the stock can easily go the other way by far more.

It is not a reason to trade. And a result that depends on a price you cannot see yet is a measurement, not a method.

The rules, code and full results are in the [project folder on GitHub](https://github.com/havinguy/overnight-effect/tree/claude/fervent-curie-70l7ej/closing_auction).

*This is research, not investment advice.*

*How this was made: the code and this draft were written with Claude Code, and the main result was checked by a separate rebuild from the written rules.*
