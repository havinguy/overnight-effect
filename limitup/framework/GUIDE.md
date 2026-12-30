# One-page guide: what to do when your stock hits the ceiling

**Paper only. The tool places no orders and never tells you to buy.**

## What the test found

- If you were going to sell, **do not sell at the ceiling close. Sell the next morning.** In the past this added
  about 2% on that sale, on average. It sometimes lost.
- A ceiling close is **not** by itself a reason to sell. Holding did about as well.

## Set up (once)

1. You need Python 3 with `pandas` and `requests`.
2. In `limitup/framework/tool/`, copy `holdings_example.csv` to `holdings.csv`.
3. One line per purchase: ticker, number of shares, date bought as year-month-day (for example 2026-11-02).

## Each trading day, after 15:00

Double-click `check.command` (Mac) or `check.bat` (Windows). Read the answer (also saved in `today.txt`).
The double-click files have not been tried on a Mac or Windows computer.

## If it says your stock closed at the ceiling, and you want to sell

1. Before 09:15 next session, place an **ATO sell** order for the number of shares shown.
2. If some is left after 09:15, the ATO order has lapsed. Sell the rest with a **limit order at the current best
   buy price**, a small piece at a time, until done.
3. If the price is stuck at the floor all day, try again the next day.
4. Shares beyond a multiple of 100 need a separate odd-lot order.

The test sold any remainder at up to a tenth of each minute's trading. Step 2 is the by-hand version; at your
size there was rarely a remainder.

## When the tool says nothing

- Shares bought less than two sessions before the ceiling day are not settled: do nothing.
- Stocks trading under VND 10 billion a day, or new to HOSE, were not tested: no instruction.

## The paper log

`paper_log.csv` records each signal and fills in the next morning's result. After about 30 signal dates, compare
its average with +2%. It cannot show whether your real order would have filled.
