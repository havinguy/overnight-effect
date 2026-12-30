# Pre-registered rules: strong-accounts basket (HOSE)

Written, committed and pushed before any return of this strategy was computed. Later changes must be dated, listed at the
bottom, and say whether returns had been seen.

## Question
Does a long-only basket of the companies with the strongest accounts beat an equal-weight basket of the same eligible
stocks, after T+2 and costs?

## The paper
Ho, Nguyen, Tran and Vo (2022), Int. J. Emerging Markets 18(10). The accepted manuscript was read (method, signal table,
variable appendix, main results table). Piotroski F-score on **non-financial** HOSE **and HNX** firms, accounts 2009-2019,
4 months after fiscal year-end, one-year buy-and-hold. The headline "30%+ a year" is high score (>= 7) minus low score (<= 2)
**inside the cheapest 30% by book-to-market**; high score beat all those cheap stocks by about 12% a year. No costs and no
delisting treatment are described. This test is different: long-only, HOSE, all eligible stocks, no value filter.

## This sample is not fresh
The same universe and prices were used by the low-turnover and loser-basket studies. Known from them (2012-2026): equal
weight about 8% a year, Sharpe about 0.45, VN-Index about 0.6; liquid losers kept lagging; a near-52-week-high basket beat
equal weight mostly before late 2019. I have not looked at any accounting score against returns here.

## Universe at signal date s
Rules 1-3 of the earlier studies: HOSE member; at least 252 sessions since first price and 40 of the last 60 traded; median
daily matched value over 60 sessions >= VND 1 billion (raw price = adjusted x factor from a HOSE half-year sample dated <= s).
4. **Scorable** (below). Eligible = 1-4. The equal-weight benchmark is every eligible stock.

## Accounts and when they are public
Annual consolidated statements from CafeF (balance sheet, income statement, cash flow), values as CafeF shows them on
2026-12-30. Financial year Y may be used at s only if its public date is <= s. Public date = Vietcap's publication date for
that annual statement where it exists (2018+) and is not before the period end; otherwise period end + 120 days.
**Period end**: 31 December of Y unless the firm's annual revenue matches sums of its quarterly income statements better at
another offset of -2..+2 quarters (median over its years, needing 3+ years), in which case that quarter-end.

## Score (0-9), from years t, t-1, t-2 (t = latest public year; its period end no older than 24 months)
TA = total assets at year-end. Each signal is 1 or 0; a signal whose inputs are missing scores **0.5**.
1. ROA>0: net profit after tax(t) / TA(t-1).
2. CFO>0: net operating cash flow(t).
3. ROA(t) > ROA(t-1) = NPAT(t-1)/TA(t-2).
4. Accruals: CFO(t) > NPAT(t).
5. Long-term debt / average TA fell (borrowings and convertible bonds, long-term).
6. Current ratio rose (current assets / current liabilities).
7. No equity issue: cash received from issuing shares in year t <= 0.
8. Gross margin rose (gross profit / net revenue).
9. Asset turnover rose (net revenue / average TA; for t-1 the average of TA(t-1), TA(t-2)).
Scorable means TA for t, t-1, t-2, NPAT for t and t-1, and CFO(t) all exist and TA > 0.
**Banks, insurers and brokers** (Vietcap industry 8300, 8500, 8700): signals 1, 2, 3, 4 and 7 only; 5, 6, 8, 9 score 0.5.
The paper drops these firms; the request keeps them in the main test and drops them in a variant.

## Basket and dates
- Signal date: **last session of May** each year (every December year-end is public by then).
- The **20** eligible stocks with the highest score; ties: higher CFO(t)/TA(t-1), then code. Equal weight.
- **Held one year.** Weights are not reset between rebalances. The benchmark is rebuilt and equal-weighted on the same date only.
- First signal: the first May with a price factor available and at least 90% of rules 1-3 stocks scorable, in it and every
  later May. Last period ends on or before 2026-11-17.

## Trading
Buy and sell at the close of the session after s; price limits (+/-7%), 5 retries for buys, sells until done, suspensions,
HOSE delisting (sell at next traded close; write off if never traded again) as in the earlier studies. Sale money is used only
once settled: **buys are placed 2 sessions after sales**. Cost: **0.027% a side plus 0.1% tax on sales** (2.7 bp on buys, 12.7 bp on
sales); also 30 bp (10/20) and 40 bp (20/20) round trip.

## Verdict (at 15.4 bp): **KILL unless all four hold**
1. Mean monthly (basket net - equal weight net) > 0 with Newey-West t >= 2 (lag floor(4 (T/100)^(2/9))).
2. Mean excess > 0 in both halves (split at the middle month).
3. Annualised monthly Sharpe (rf = 0) above the VN-Index's (price index).
4. Mean excess still > 0 after removing the 12 highest months.
No tuning after a fail.

## Also reported (information only; every run logged)
30 and 40 bp; buys the same day with 12.5% a year charged on the advance; by calendar year; size terciles; banks, insurers
and brokers left out; high score (>= 7) basket; low score (<= 2) basket; paper-like cheap tercile (book equity / market value)
with high score; 10 and 30 stocks; quarterly-reset weights are not run; 1,000 random-20 placebos; VND 50 million with
100-share lots (targets rounded down to whole lots, how many stocks can be held).
A pass would add a monthly signal script and a paper-trading plan. No real orders.

## Dated clarifications

**2026-12-30, AFTER returns had been seen** (run 1: KILL, kept in `results/variants_run1.csv`). Two code bugs; no rule changed.
- Direct-method cash-flow statements total operations and book share issues under other codes; they were read as zero.
- The 100-share-lot case rounded down twice (when ordering and again when filling).
Not changed, but disclosed: CafeF writes a missing cash-flow statement as zeros and the code treats zeros as values, against
"CFO(t) must exist". Taken literally, coverage is 81-89% in every May and the 90% rule yields no sample at all.
