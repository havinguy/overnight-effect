# One-page guide

**Bottom line: this is not worth trading on. Use it to collect evidence, on paper.** Even in the best case it was
worth about VND 99,000 a year on 50 million.

## What a closing auction is
From 14:30 to 14:45 HOSE collects orders and matches them all at one price, the closing price. **ATC** means "take
whatever that price is". **ATO** is the same thing at the morning opening. In the closing auction you cannot change
or cancel an order. While it runs, the board shows an expected price, which can still move.

## The idea
A stock the auction pushes well below the rest of the market tends to open a bit higher next morning.
- Planning to **buy** it: today's auction is the better of the two.
- Planning to **sell** it: tomorrow's open is better.
- Anything else: no advice. The mirror case (pushed up) did not hold up.

## Using the tool (copy one line into Terminal, from the project folder)
| When | Command |
|---|---|
| First trading day of the month (about 30 min) | `python3 closing_auction/paper.py universe` |
| Start at about 14:31, leave it running | `python3 closing_auction/framework/tool.py record` |
| From 14:35 to 14:44, in a second window | `python3 closing_auction/framework/tool.py` (it asks: which stock, buy or sell) |
| After the next morning's open | `python3 closing_auction/framework/tool.py settle 2027-01-05` |
| Try it on a past day | `python3 closing_auction/framework/tool.py VNM buy --date 2026-11-13` |

Start `record` first: without it the tool needs about two minutes to fetch prices. If it cannot read expected
prices it asks you to type one from your broker's screen; that check is rough.

## Reading the record
`settle` adds to `live_record.csv` and prints a running score for the 14:35, 14:40 and 14:44 lists.
**Pass:** 60 trading days, average above 10 bp against the market, t at least 2. Until then, do not act on it.
Even a pass would not make it worth much at your size.

## What you need
Python with pandas, numpy and requests, and an internet connection. The tool never logs in to a broker and never
places an order.
