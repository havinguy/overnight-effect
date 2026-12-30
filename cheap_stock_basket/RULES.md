# Pre-registered rules: cheap-stock (low price-to-book) basket, HOSE

Written, committed and pushed before any return of this strategy was computed. Later changes must be dated, listed at the
bottom, and say whether returns had been seen.

## Question
Does the cheapest group of HOSE stocks by price to book beat holding every eligible stock, after T+2 and costs?

## The paper (what was read)
Huang, Liu and Shu (2023), "Factors and anomalies in the Vietnamese stock market", Pacific-Basin Finance Journal 82. The open
PDF was read where it concerns value (sections on the value factor, the anomaly tables and their notes), not cover to cover.
HOSE and HNX, July 2008 to June 2022, weekly value-weighted quintiles, long minus short, no trading costs.
**The paper does not support book-to-market much.** Long-short book-to-market: +0.14% a week (t 1.02), size-neutral +0.10%
(t 0.87); in its regressions book-to-market is 0.01 (t 0.34) and -0.01 (t -0.23). Its value effect comes from
**earnings-to-price** (+0.21%, t 1.83; size-neutral t 2.02), which it uses for its value factor. This test is about price to
book, as asked; earnings-to-price is reported for information only.

## Already seen on this sample (it is not fresh)
Project 13's "cheapest 30% with score 7+" made +1.02% a month over all eligible (t 1.54), +2.67% in its first half and
-0.59% in its second, on 2019-2026. Earlier projects also showed: equal weight about 8-9% a year; VN-Index Sharpe about
0.5-0.6; liquid losers lagged; a near-52-week-high basket led until late 2019. A coverage check for this project (no
returns) showed 93-99% of liquid stocks usable every May from 2013 (`results/coverage.csv`).

## Eligibility at signal date s
1. HOSE member; >= 252 sessions since first price; traded >= 40 of the last 60 sessions.
2. Median daily matched value over 60 sessions >= VND 1 billion (raw price = adjusted x factor from a HOSE half-year sample <= s).
3. **Usable book-to-market** (below). Otherwise the stock is left out of the basket **and** the benchmark.

## Book-to-market, and missing data
- **Accounts:** annual consolidated balance sheet (CafeF, as shown on 2026-12-30). Public date = Vietcap's publication date
  (2018+) if not before the period end, else period end + 120 days. Latest public year with period end within 30 months.
- **Period end:** 31 December of year Y, except SBT, LSS, NHS (July-June, Y is the starting year: end 30 June Y+1) and HSG
  (end 30 September Y). No automatic detection (it misread FPT in project 13).
- **Book equity:** owners' equity less non-controlling interests. Zero or negative: left out.
- **Shares:** paid-in capital on that same balance sheet / VND 10,000 (treasury shares not removed).
- **Price:** HOSE unadjusted price at the balance-sheet date (latest half-year sample on or before it, at most 200 days old).
- **Market value at s** = shares x unadjusted price at the balance date x (adjusted close at s / adjusted close at the balance
  date). Share splits, stock dividends and price moves since the balance date are all carried by the adjusted price. Cash
  dividends since then make market value slightly high; new money raised since then is missed.
- Missing any of these: not eligible. No filling in.

## Basket and dates
- Signal: **last session of May**, every year from the first May with at least 80% of rule 1-2 stocks usable (2013).
- Basket: the **cheapest fifth** (highest book-to-market, rounded to a whole number) of eligible stocks, equal weight. A
  fifth is the paper's grouping.
- Held one year, weights not reset. Benchmark: every eligible stock, rebuilt and equal-weighted on the same date.
- Last period ends on or before 2026-11-17.

## Trading and cost
Buy and sell at the close of the session after s; price limits, 5 retries for buys, sells until done, suspensions and HOSE
delisting as in the earlier projects. Sale money is used only once settled (buys 2 sessions after sales). **Main cost: 0.027%
a side plus 0.1% tax on sales** (15.4 bp round trip); also 30 bp (10 buy / 20 sell) and 40 bp (20 / 20).

## Verdict at 15.4 bp: **KILL unless all four hold**
1. Mean monthly (basket net - equal weight net) > 0 with Newey-West t >= 2 (lag floor(4 (T/100)^(2/9))).
2. Mean excess > 0 in both halves (split at the middle month).
3. Annualised monthly Sharpe (rf = 0) above the VN-Index's (price index).
4. Mean excess > 0 after removing the 12 highest months.
No tuning after a fail.

## Information only (all logged; none can rescue a fail)
30 and 40 bp; 10, 20 and 30 cheapest; cheapest 30%; same-day reuse with 12.5% a year on the advance; size terciles; banks,
insurers and brokers left out; market value from the latest public share count x the latest factor (a more literal "today's
shares and price"); highest earnings-to-price fifth (parent net profit / market value); by year; 1,000 random baskets of the
same size; VND 50 million with 100-share lots. A pass would add a signal script and a paper-trading plan. No real orders.

## Dated clarifications
(none)
