# Limit-up exit framework: rules and pass marks (2026-12-29)

Committed before any framework result. Earlier files ([RULES.md](../RULES.md), [VALIDATION.md](../VALIDATION.md),
[FILL_SMALL.md](../FILL_SMALL.md)) and their verdicts stand. Price data, HOSE test, ceiling/floor and reference
price are as in ../RULES.md with its amendment 1. Nothing after 2026-11-17. It never says to buy at a ceiling.

## The rule

1. **Stocks:** HOSE, with a 20-session median matched value of at least VND 10 billion.
2. **Trigger:** a stock you hold closes at its ceiling (day t), and your shares are settled. Shares bought on day b
   count as settled for a trigger on t >= b+2 (they arrive in the afternoon of b+2).
3. **Sale, next session:** an ATO sell order for the whole position, placed before 09:15.
4. **Unfinished:** whatever exceeds 10% of the opening volume is sold minute by minute, up to 10% of each
   minute's volume, until 09:29. What is still left at 09:29 is sold at the next traded minute.
5. **Floor:** locked at the floor all day (high <= floor): no sale, repeat next session. Open at the floor but
   trading above it later: the ATO sells at the floor.
6. **Halt or no trade:** repeat at the next session that trades.
7. **Not settled:** no action; the trigger is ignored (a later ceiling close can trigger).
8. **Lots:** board lots of 100. Odd shares are outside the backtest.

## Backtest

- **Capital:** VND 50m (40m as a check), 5 names, one fifth each, rounded down to whole lots. The same amount is
  deployed every month; gains are not reinvested; cash earns nothing.
- **Monthly cycle:** buy at the open of the month's first session, sell at the open of the next month's first
  session (same floor and halt rules). First month 2011-01, last 2026-10. A name that opens at its ceiling on the
  buy day is not bought. A stock that never trades again (last row before 2026-11-01) is worth zero.
- **Portfolios:** 1,000 random draws (seed 20261229), each month 5 stocks drawn from those that pass rule 1 at the
  previous close. All arms use the same draws.
- **Arms:** A sells at the ceiling close (assumed filled). B follows rules 3-6. C ignores the ceiling and holds to
  the rebalance. After a sale the money stays in cash until the next month, in every arm.
- **Costs:** commission 0.15% on buys and sales, sales tax 0.1% on sales. Dividends and rights are reflected
  through the exchange reference price. Sale cash is available to the next buy at once.
- **Volume:** minute bars exist for sales from 2023-09-11. There the 10% cap applies to the 09:15 bar and each later
  minute; the auction price is the bar open and later pieces get the minute close. Before that date sales fill at
  the daily open. The two periods are reported separately (**daily** 2011-01 to 2023-08, **minute** 2023-09 on).
  A missing minute file falls back to the daily open and is counted.

## Pass marks

Event measure: every eligible stock-month with a trigger (the expectation of the random draws), one trigger per
position, difference in net return of the position, t-statistic clustered by month.

**M1, when you sell (B against A). This decides PASS or KILL.** All of:
1. mean B-A > 0 with t >= 2;
2. positive in the daily period and in the minute period;
3. still positive after an extra 10 bp on B's sale;
4. B ends ahead of A in at least 95% of the 1,000 portfolios.

**M2, whether a ceiling is a reason to sell at all (B against C).** Decides only how the framework is worded.
- **Yes:** mean B-C > 0 with t >= 2, positive in both periods, B ahead in at least 95% of portfolios.
- **Harmful:** mean B-C < 0 with t <= -2. **Otherwise: no evidence either way.** In the last two cases the guide
  says to use the rule only for a sale already decided.

## Reported, no mark

Yearly gain in VND and percent; triggers per portfolio per year; maximum drawdown (VND, percent of capital);
spread across portfolios (5th, 50th, 95th percentile); by year; before and from KRX (2025-05-05); B-C also net of
the VNINDEX move; minute-low price for later pieces; auction taken as 70% of the 09:15 bar; 40m capital; the whole
capital in one name.
