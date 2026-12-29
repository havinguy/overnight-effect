# A quiet-stock strategy in Vietnam led until late 2019. After that I could not find an edge.

*Twenty little-traded stocks near their one-year high, about 14 years of data, and a pass mark set before I looked.*

The idea was simple: every month, buy 20 Vietnamese stocks that are traded unusually little and sit close to their highest price of the past year. From 2013 to late 2019, this basket beat an even mix of all the comparable stocks by 1.14% a month after trading costs. From late 2019 to late 2026, the average monthly gap was -0.10%. Over the whole period the strategy failed the test I had set for it.

I am a university student in Ho Chi Minh City and I research Vietnamese markets.

## Why it seemed worth testing

A 2023 paper by Huang, Liu and Shu in the Pacific-Basin Finance Journal studied unusual return patterns in Vietnam. I have read only its abstract. It says that their model with an added factor based on twelve-month turnover explains most of the patterns they observed. **Turnover** means the share of a company's stock that changes hands in a given period.

So low turnover looked like something to test. I measured it over the past three months, so this is not a test of their model, and the abstract does not say how a buy-only basket would do. I paired it with a second signal: how close a stock is to its **52-week high**, the highest price it reached in the past year. One possible story is that investors hesitate to pay up for a stock near its old peak, so good news takes a while to show in the price. My test cannot confirm that.

Academic studies often buy one group and bet against another, ignoring costs. For most investors in Vietnam, betting against single stocks is not practical and trading costs money. I wanted to know what is left.

## How the test worked

I used stocks listed on **HOSE**, the Ho Chi Minh Stock Exchange, including companies that later left it. Leaving them out would flatter the results, because many that leave did badly. This error is called **survivorship bias**.

A stock qualified only if it was liquid enough to trade, with typical daily trading of at least VND 1 billion and about a year of price history. At the end of each month I ranked the qualifying stocks on both signals, averaged the two ranks and bought the top 20 in equal amounts, at the next day's closing price. I charged 0.40% for each round trip (a buy and later a sell). I also respected Vietnam's daily price limits and the wait before newly bought shares can be sold.

The main comparison was an **equal-weight mix**: the same amount in every qualifying stock. I also compared with the **VN-Index**, the market's headline index.

## The rules I set first

Before computing any return, I wrote the rules down and saved them with a timestamp. The strategy had to pass all four of these:

1. Beat the equal-weight mix by enough that luck is an unlikely explanation. I measured this with a **t-statistic**: the average lead divided by how much that average could vary by luck. Higher is harder to explain by luck. The bar was 2.
2. Beat the mix in both the first and second half of the period.
3. Have a better **Sharpe ratio** than the VN-Index. That is average return divided by how much returns bounce around (ignoring what a bank deposit would pay).
4. Still lead the mix after removing its 12 best months.

This matters because, after seeing results, it is easy to decide the failed version was not quite the right one.

## What happened

The test covers 166 months, from January 2013 to early November 2026.

At first sight the basket looks excellent. It returned 17.0% a year, against 8.4% for the equal-weight mix and 10.7% for the VN-Index (the index figure leaves out dividends). Its worst fall, measured at month ends, was 27%, against 49% for the mix and 43% for the index.

Then comes the test. The average lead over the mix was 0.52% a month, with a t-statistic of 1.31. The **95% confidence interval**, a range of values for the true average that fit the data reasonably well, runs from -0.25% to +1.29%. It includes zero.

![Line chart of the basket's running total lead over the equal-weight mix, 2013 to 2026. It climbs to about 94 points by late 2019, peaks near 104 in early 2020, falls to about 30 in early 2022, recovers and ends near 86.](1_running_lead.png)

*The lead was built before late 2019. Afterwards it fell, recovered and ended slightly lower.*

Splitting the period in the middle shows the contrast. The first half averaged +1.14% a month (t-statistic 3.37). The second averaged -0.10% (t-statistic -0.16). The split point was fixed by the rules as the middle month, so I did not pick it to make a point.

That average is not the same as money lost against the mix. Compounded from late 2019, the basket still grew slightly faster (11.2% a year against 9.6%), because it swung less.

![Bar chart of average monthly lead: plus 1.14 percent from 2013 to late 2019, minus 0.10 percent from late 2019 to 2026, with a wide confidence interval around the second.](2_two_halves.png)

*The second half's interval is wide, from -1.36% to +1.16%, so wide that even the difference between the two halves could be luck.*

Without its 12 best months, the basket trailed the mix by 0.16% a month.

It did pass the Sharpe test, 1.04 against 0.61 for the index. That pass is weaker than it looks. If I add 2% a year to the index to stand in for dividends, the index reaches 0.71 and the uncertainty range around the gap just touches zero.

Three of the four tests failed, so by my own rules the strategy is rejected.

## Why the lead may have faded

One thing is visible in the numbers, although I only looked for it after the verdict. When the mix moved 1%, the basket tended to move about 0.55% the same way, and its overall swings were about two thirds as large. In the 73 months when the mix fell, the basket did 3.0% better on average. In the 93 months when it rose, the basket did 1.4% worse.

![Bar chart: in 73 falling months the basket led the mix by 3.0 percent on average; in 93 rising months it trailed by 1.4 percent.](3_up_and_down.png)

*A cushion going down, a drag going up.*

It trailed badly in 2020 (14% against the mix's 45%), 2021 (37% against 96%) and 2023 (0% against 27%). In 2022 it lost 5% while the mix lost 48%. That one year supplies more than half of the running lead for the whole period.

The rest is guesswork. Perhaps new individual investors around 2020 favoured heavily traded stocks, which this strategy avoids. Perhaps the pattern became widely known and faded. I tested neither.

## What went wrong, and what I cannot know

My first run had two mistakes (some price records showed zero, and one side test used the wrong periods). I fixed and recorded both. The main result did not change.

The data has holes:

- 23 of 566 stocks had no usable price history.
- Some companies that merged into others are counted as total losses in the comparison mix, not in the basket. This slightly flatters the basket. Removing those write-offs still leaves a failure.
- Traded value is partly estimated from samples taken twice a year, which could let a few stocks into the list wrongly.
- Company share counts may have been revised by the data provider.
- I did not model how much your own orders would move prices, or tax on dividends.

Low turnover alone was weak (0.38% a month, t-statistic 1.13). The 52-week high alone did better (1.04%, t-statistic 2.93), as did smaller companies, and one stricter trading floor on a shorter period even passed all four tests. I saw these after the failure, among many attempts, so they prove nothing.

## What to take from it

A good long-run return can hide very different stretches. Here the headline figure was strong, yet the last seven years showed no detectable average monthly advantage over holding every qualifying stock.

If you test an idea, write down what counts as success before you look. Then split the period in half.

**Code, rules and full results:** [github.com/havinguy/overnight-effect, folder low_turnover_basket](https://github.com/havinguy/overnight-effect/tree/claude/quirky-archimedes-2buvx1/low_turnover_basket)

*This is research, not investment advice.*

*How this was made: the code and this draft were written with Claude Code, and a second AI agent rebuilt the test from the same rules and data and reached the same verdict.*
