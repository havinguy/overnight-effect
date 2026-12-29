# My trading rule missed by a hair. I am still calling it a fail.

*A test of late-day momentum on Vietnam's VN30 futures, with the pass mark set before the results were in.*

I tested a simple rule on VN30 futures: when the market has already moved a lot by 2 p.m., follow it until the close. After costs it made money on average. It needed a test score of 2.0 to pass, and it scored 1.956. By the rules I wrote down beforehand, that is a fail.

I am a university student from Ho Chi Minh City, and I research Vietnamese markets. This post is about what happened and why I did not round 1.956 up.

## Why the idea seemed plausible

The VN30 is an index of 30 large stocks listed in Ho Chi Minh City. A VN30 future is a contract whose price tracks where traders expect that index to go. A buyer gains when the price rises, and a seller gains when it falls.

"Intraday momentum" means that a market's move earlier in the day tends to continue near the close. Baltussen, Da, Lammers and Martens studied this in a 2021 paper, [Hedging demand and market intraday momentum](https://doi.org/10.1016/j.jfineco.2021.04.029). I rely on its abstract (the paper's own summary) only. It reports the pattern in more than 60 futures markets between 1974 and 2020: the move from the previous day's close up to the last 30 minutes helps predict those last 30 minutes. It also reports that the effect reverses over the following days, which I did not test.

The explanation they give is hedging. Some market participants hold positions whose risk they can only offset by buying after prices rise and selling after prices fall. That extra trading can push the price further the same way.

My test is related but not the same. It covers the last 45 minutes, and only the days with a big move. A result here says nothing for or against their paper.

## The rule, written down first

Each day at 2 p.m. I compare the futures price with the previous day's close. The move counts as big if it is larger than three quarters of the moves over the previous 250 trading days.

On a big day, the rule buys if the market is up and sells if it is down, at the first price from 2 p.m. It exits at 2:45 p.m. in the closing auction, where orders are collected and matched at a single price.

Every trade is charged 4.3 basis points for buying and selling. A basis point is one hundredth of one percent.

Before computing any return, I fixed four conditions. All had to hold:

- The average trade makes money after costs.
- The test score is at least 2.0.
- It makes money in both the first and second half of the period.
- There are at least 100 trades.

The test score is called a t-statistic. It asks how large the average gain is compared with how much the trades bounce around. Higher means luck is a less convincing explanation. A score of 2 is a common bar: very roughly, pure chance gets that far from zero about one time in twenty.

## What happened

From August 2019 to November 2026 the rule made 471 trades. The average gain was 7.3 basis points per trade after costs. Both halves were positive and there were plenty of trades. The score was 1.956.

Three conditions passed. One did not.

Before costs the picture looks much stronger: 11.6 basis points per trade, with a score of 3.11. Costs make the difference between a clear result and a marginal one.

![Line chart of the sum of trade returns from 2019 to 2026. Before costs it ends near 55 percent, after costs near 34 percent. Both rise steeply in 2020 and 2021.](chart1_cumulative.png)

*Returns are simply added up, one unit per trade, with no compounding and no borrowed money.*

The timing is uneven too. The years 2020 and 2021 held 147 of the 471 trades and produced about 77% of the total gain after costs. In all the other years together, the average trade made about 2.4 basis points.

The first half of the period averaged 11.6 basis points after costs. The second half averaged 2.2, which on its own cannot be told apart from zero. (The first-half figure matches the before-cost average for the whole period by coincidence.)

![Bar chart of average return per trade by year after costs. 2020 is plus 20 and 2021 plus 15 basis points. Other years range from minus 6 to plus 7.](chart2_by_year.png)

*A single year has few trades, so each bar on its own is very uncertain.*

I also checked the ordinary days, where the move was not big. Following the day's direction made money there as well before costs: 5.1 basis points per trade, with a score of 3.21. After costs it was close to nothing, at 0.8. So the pattern also shows up on ordinary days. I did not test whether it is stronger on big-move days.

## The temptation to rescue it

A separate AI agent rebuilt the test from my written rules, without seeing my code or my results. It got the same 471 trades and the same score.

It also showed how easy it would be to pass. With the result already known, each of these changes one thing:

- Leave out the 5-minute bars that fill holes in the data: 2.26.
- Ignore that the futures contract changes after it expires each month: 2.03.
- Take the signal price one minute early, at 1:59: 2.03.

Each of these breaks a rule I had written. Comparing two different contracts is simply wrong.

Other changes go the opposite way. Entering one minute later, which may be closer to real life, gives 1.89. Five minutes later gives 1.80.

![Bar chart of test scores under six readings, against a pass mark of 2.0. The written rules score 1.956. Three alternatives score above 2.0 and two score below.](chart3_readings.png)

*Only the blue bar was chosen before the results were known.*

I had also listed some checks in advance that could not change the verdict. Exiting at 2:30 scored 1.62, entering at 2:15 scored 1.56, and removing expiry days scored 1.81. All are below 2.

Costs could be argued too. At 2.3 basis points the score would be 2.49. At 6.3 it would be 1.42. I chose 4.3 before seeing any of this.

Is 1.956 really different from 2.0? As evidence, hardly. The point of a line set in advance is that I do not get to move it after seeing which side I landed on. If I accept 1.956 today, the real bar was never 2.0.

## What cannot be known from this

A fail does not show that there is no effect. The average after costs was positive, and the plausible range for it runs from about zero to about 15 basis points. The data cannot settle it.

The data has limits:

- I wanted data from August 2017, when these futures began trading, but found none usable before August 2018 in the sources I tried. From there, the first 250 days of signals are used up as history.
- One-minute prices are missing for most of late March to late September 2023, and a few other days. I filled 126 days with 5-minute prices. Where both exist, their closing values agree on 99.96% of bars.
- A few days have no intraday data at all.
- The prices come from a broker's public chart feed, not from the exchange's own records.

The test also assumes I could trade at the recorded prices. It does not measure slippage, the gap between the price you expect and the price you get.

## What you can take from this

Decide what counts as success before you look. Then count costs, split the period, and ask what happens on the days your rule is supposed to ignore.

If a result only passes after you choose among several reasonable-looking options, treat that choice as part of the result.

The rules, code and full report are here: [results/lastday_momentum](https://github.com/havinguy/overnight-effect/tree/main/results/lastday_momentum).

*This is research, not investment advice.*

*How this was made: the code and the draft of this post were produced with Claude Code, and a separate agent rebuilt the main result from the written rules.*
