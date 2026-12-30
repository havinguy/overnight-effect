# Your stock just closed at the ceiling. Sell now, or wait until morning?

*What 22,838 cases on the Ho Chi Minh exchange say, and the part they cannot say*

If you already held a stock that closed at its daily ceiling, waiting and selling at the next morning's opening price did better on average than selling at that close. The extra was about 2.2%, after selling costs and after removing the overall market's overnight move. There is a catch, and it matters: the data does not show that you can actually sell your shares at that opening price.

I am a university student from Ho Chi Minh City, and I research Vietnamese markets. This is one test from that work.

## How the ceiling works, and why waiting seemed plausible

HOSE is the Ho Chi Minh City Stock Exchange. Each day it gives every stock a reference price, usually the previous close. The stock may not trade more than a set distance above or below it. Today that distance is 7% (it was 5% before 15 January 2013). The top of the range is the ceiling.

When a stock closes at the ceiling, there may be buyers who wanted more shares and could not get them. If they are still waiting the next morning, the price could start higher. The **open** is the first price of the day.

Others have looked at this elsewhere. Going by their abstracts only, a study of Taiwan found that prices kept rising overnight after hitting the limit and then turned back during the next session ([Huang and others, 2001](https://consensus.app/papers/details/w:0897f285-4e79-4c67-8498-9a94e6af5696/)). A recent paper on India reports a similar shape: up at the open, slightly down during the day ([Banerjee, 2026](https://consensus.app/papers/details/w:3b0c67eb-1cce-44d1-b8c3-bfa90dfd88a1/)). A study of Shenzhen reports that large investors buy on limit-up days and sell the next day, and that their buying predicts later price falls ([Chen and others](https://www.nber.org/papers/w24014)). The evidence is not all one way: an older Taiwan study found reversals after both up and down limit moves ([Huang, 1998](https://consensus.app/papers/details/w:a4753316-d65a-4e61-a3c7-505506a050a2/)).

![A simple diagram. A stock closes at the ceiling on day 1. Choice A is to sell at that close. Choice B is to hold overnight and sell at the next morning's open.](1_choice.png)

*The two choices. Both sell the same shares once.*

## How the test worked

The rules were written down and saved before any return was computed, so they could not be bent to fit the answer. One correction was added, also before any return: the data source often failed to adjust its reference price around dividends, so the reference was worked out from the day's ceiling and floor instead.

- Count every day from 2011 to 17 November 2026 when a HOSE stock closed at its ceiling.
- Skip thinly traded stocks: typical daily trading had to be at least VND 1 billion.
- Compare selling at that close with selling at the next open. If the stock could not be sold the next day, use the next day it could.
- Subtract selling costs of 0.25% (commission and sales tax).
- Subtract how much the whole market moved overnight, so a good night for everyone does not count as a win for the rule.

The test would fail if the average gain was not clearly above zero, if it vanished in either half of the period, or if a slightly worse selling price wiped it out.

## What happened

It passed by a wide margin. Across 22,838 cases in 466 stocks, the average extra from waiting was 2.20%. The 95% confidence interval, which is the range that chance variation in the sample would allow, was 2.12% to 2.28%. The middle case (the median) was 1.85%, and 81% of cases came out ahead.

The two halves agreed: 1.75% for 2011 to 2018 and 2.56% for 2019 to 2026. Every year's average was positive (2026 runs only to 17 November).

![Bar chart of the average extra return from waiting, by year from 2011 to 2026. All 16 bars are positive, from 1.3% in 2011 to 3.2% in 2021.](2_by_year.png)

*Average extra from waiting, each year.*

A useful check is a placebo, meaning the same test where the effect should not appear. I ran it on ordinary rising days that stopped short of the ceiling. The extra was 0.03%, close to nothing. This does not show whether the ceiling itself is special, or whether any very large rise would do the same.

![Two bars. Waiting after a ceiling close added 2.20% on average. Waiting after an ordinary rising day added 0.03%.](3_placebo.png)

*Same test, two kinds of day.*

A second program, built separately from the written rules alone, also passed on daily prices with almost the same number. It did not test whether orders fill.

## How it can go wrong

**Waiting sometimes loses.** After costs and the market's move, in 1 case in 20 selling the next morning was worse than selling at the ceiling by more than 1.5%. In 1 case in 100 it was worse by about 4% or more. I found nothing known at the close that reliably picks out those cases in advance.

**You may not get the opening price.** This is the bigger problem. I looked at minute by minute trading for 3,339 cases since September 2023. I asked how often a sell order would be no more than a tenth of everything traded in the first minute, so that it could plausibly slip through without much effect. This is a rough gauge. The first minute includes the opening auction plus some later trades, which can flatter the result, while buyers still waiting in line do not show up, which can understate it.

For an order of VND 100 million, the answer was 63% of cases. I had set 90% as the pass mark before looking. For VND 1 billion it was only 20%.

![Bar chart. The share of cases where an order was at most 10% of first minute trading value: 63% for VND 100 million, 31% for 500 million, 20% for 1 billion, 4% for 5 billion. The pass mark for 100 million was 90%.](4_fills.png)

*Bigger orders are a tighter squeeze.*

So my overall verdict after stress testing is "not concrete". The price gap held up. Selling into it at size did not get shown.

There is one lead. Selling gradually over the first 15 minutes would have kept most of the gain: 1.99% at the average price of that window, against 2.10% at the open for the same cases. After seeing the failed test, I also checked order sizes over that window: VND 100 million stayed within a tenth of trading in 85% of cases, still short of my 90% mark. I chose that check after the fact, so treat it as a question for a new test.

## This is not a buy signal

The result is only about shares you already own. Buying at the ceiling means joining a queue of other buyers, and you may get nothing. If you do get shares, Vietnam's T+2 settlement means they arrive two trading days later, so you cannot sell them at the next open.

## What history cannot tell us

- Whether a real order would be filled at the auction price. The opening auction collects orders and matches them at one price, and daily or minute data does not show your place in line.
- Whether your own order would push that price down.
- Whether the pattern survives future rule changes.
- What the missing data hides. My main source had no prices for 24 delisted HOSE codes. I found them in a second, rougher source. Their 275 cases (from 10 of the codes) averaged only 1.31%, and adding them moved the overall average to 2.19%.

## What you can take from this

Suppose you hold a HOSE stock that typically trades at least VND 1 billion a day, it closes at the ceiling, and you planned to sell at that close. On paper, after costs and the market's move, the next morning was usually a better moment. It was not always better. Even for a VND 100 million order, history does not show how much of the gain you could keep.

The next step is to record new cases as they happen, on paper, without orders. That can test the price gap on days nobody has seen yet. It cannot test whether orders fill.

The code, rules and results are in the [project folder](https://github.com/havinguy/overnight-effect/tree/claude/stoic-pascal-r0o19q/limitup).

*This is research, not investment advice.*

*Code and drafting were done with Claude Code, and the main result was checked by a separate rebuild.*
