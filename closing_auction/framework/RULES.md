# Closing-auction timing rule: rules and pass marks

2026-12-29, committed before any result of this framework was computed. This times a trade you have **already
decided** to make. It never opens one: T+2 blocks the round trip and the effect is smaller than trading costs.

## What was already known (so this is not a fresh test)
From `../results/validation.csv`, on the same data: stocks pushed **down** by the auction open higher next morning
(raw 25.4 bp, market-adjusted 9.9). Stocks pushed **up** open lower against the market (20.1) but not reliably in
raw money (4.7, interval includes zero). The down side is therefore the only side kept. **The up side is dropped:**
no "sell now" and no "wait to buy" advice, unless a fresh live record later supports it.

## The rule
- **Which stocks:** HOSE, in this month's universe (`../RULES.md`: top 100 by 60-day median value, at least VND 10 bn).
  Not if tomorrow is the stock's ex-date. Otherwise: no advice.
- **When and what information:** about 14:44, the exchange's expected (indicative) matching price, against the last
  price before 14:30. Signal = that move minus the average move of the universe.
- **Threshold:** the stock is in the lowest tenth of the universe on the signal that day, and the signal is negative.
- **Planned buy, triggered:** buy today with an ATC order.
- **Planned sale, triggered:** do not sell today; sell at tomorrow's opening auction with an ATO order.
- **Not triggered:** the rule says nothing. Do what you would have done.
- **Not filled:** an ATC buy at a ceiling-locked close, or a sale when the next open is floor-locked, may not fill
  (ATC no longer outranks earlier limit orders). A buy that misses goes to the next open (ATO). A sale that misses
  waits for the next session's close. The backtest treats locked prices as not filled.
- **Size:** whole lots of 100 shares. One order per stock: splitting it inside one auction gets the same price.

## Backtest
- Data to 2026-11-17 only. **Historical indicative prices do not exist**, so the backtest uses the final auction
  price. That is an **upper limit nobody can reach**.
- 1,000 random portfolios, seed 1: 5 names drawn each month (first trading day) from the universe, among names where
  one lot fits the per-name budget (capital / 5). A redrawn holding is kept, not traded. Capital VND 50 m (40 m check).
- Commission 0.15% each side and 0.1% tax on sales (assumption; identical for every timing choice).
- Buying with unsettled sale proceeds is assumed allowed.
- Compared: always the auction; always the next open; the rule with "otherwise auction"; the rule with "otherwise open".
- **The rule's own gain** (market drift removed) = sum over triggered trades of trade value x (stock's overnight
  move minus the universe's). Raw money is reported beside it.
- Also: order size against auction volume; how often a decision changes; spread across portfolios; by year; before
  and after KRX (2025-05-05).
- **Noise simulation:** add random error of 0 to 300 bp to the signal and re-run. It is a simulation, not evidence
  about the real indicative price, and independent noise is probably kinder than reality.

## Pass marks
1. The rule's own gain averages at least **VND 250,000 a year on 50 m (0.5%)**. Below that it is called trivial.
2. At least 80% of portfolios have a positive own gain over the whole sample.
3. The mean own gain is positive in each calendar year and on both sides of KRX.

**FAIL** if any mark is missed even with the unreachable signal. If all pass, the verdict is only **PAPER ONLY**:
it becomes usable when a live record of at least 60 trading days of indicative-price triggers averages more than
10 bp market-adjusted with t at least 2. No tuning after a fail.
