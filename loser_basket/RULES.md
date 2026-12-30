# Pre-registered rules: loser-rebound basket (HOSE)

Written and committed before any return of this strategy was computed. Later changes must be dated, listed at the bottom,
and say whether returns had been seen.

## Question
Do recent losing HOSE stocks still beat the market in a long-only basket, after T+2 and costs?

## The paper
Truong, Cao, Friday and Doan (2023), Int. J. Financial Studies 11(2):58. More than the abstract was read: the method section
word for word; the tables through a model-made summary of the page (PDF host not reachable). Method: HOSE 2004 to June 2021,
one-month ranking on return minus VN-Index, 10 worst against 10 best, equal weight, tracked months 1-6, no skip, no costs,
delistings not mentioned. Loser minus winner was significant only in month 2 (+1.80%) and month 3 (+2.17%); month 1 was
negative. The losers' own market-adjusted return was +1.09% and +1.06% in those months, not tested against zero.

## What I already know about this data (so this sample is NOT fresh)
The low-turnover / 52-week-high study (same universe and snapshot, 2012-12 to 2026-11) showed: equal weight 8.4% a year,
Sharpe 0.46; VN-Index 10.7% and 0.61; equal weight +96% in 2021 and -48% in 2022; a near-52-week-high basket beat equal
weight by 1.04%/month (t 2.93), which leans against buying fallen stocks; most of that study's edge was before late 2019.
I have not run any past-return ranking on this data.

## Data
Snapshot of 2026-12-29 (not in git): HOSE membership and raw samples, Vietcap adjusted daily prices with CafeF fallback,
quarterly paid-in capital. **Nothing after 2026-11-17 is used.** Zero-price vendor rows are treated as no data.

## Universe at signal date s (last session of a month)
1. HOSE member: first HOSE day <= s <= last HOSE record day.
2. At least 252 sessions since its first price, and traded on at least 40 of the last 60 sessions.
3. Median daily matched value over the last 60 sessions >= VND 1 billion (raw price = adjusted x k, k = HOSE raw/adjusted
   on the latest half-year sample dated <= s; no sample, not eligible).
Share counts are not required (they were in the earlier study).

## Signal and basket
- At the end of month m, a **cohort** is the **10** eligible stocks with the lowest adjusted-price return over month **m-1**
  (last close of month m-2 to last close of month m-1). The stock must have traded on at least 10 sessions in month m-1.
  Month m is skipped. Ties: higher median value, then code.
- The cohort is meant for months m+1 and m+2 (the paper's months 2 and 3).
- The basket holds the **two live cohorts, 50% each**, equal weight within a cohort; a name in both gets both weights.
  Weights are reset monthly and only differences are traded.

## Trading
- Trade at the close of the session after s. No buy on a day closing at its high with return >= +6.5%; no sale on a day
  closing at its low with return <= -6.5% (4.5% before 2013-01-15). No trade on zero volume.
- Unfilled buys are retried 5 sessions then stay cash (0%); unfilled sales are retried every session.
- Shares bought at t are not sold before t+2; sale proceeds fund buys the same day.
- Suspended positions are carried at the last price. A stock that leaves HOSE is sold at its next traded close; one that has
  not traded for 60 sessions by the data end and never trades again is written off (-100%).
- Cost **40 bp round trip** (20 bp a side) on value traded; 20 and 60 bp as sensitivity.

## Benchmarks
Equal weight in every eligible stock (same trading rules and cost); VN-Index price return (no dividends, no cost).

## Sample
First signal: the first month-end at which both live cohorts can be formed. Monthly periods between trade dates; last period
ends on or before 2026-11-17.

## Verdict at 40 bp: **KILL unless all four hold**
1. Mean monthly (basket net - equal weight net) > 0 with Newey-West t >= 2 (lag floor(4 (T/100)^(2/9))).
2. Mean excess > 0 in both halves (split at the middle month).
3. Annualised monthly Sharpe (rf = 0) above the VN-Index's.
4. Mean excess still > 0 after removing the 12 highest months.
No tuning after a fail. A pass would lead to a monthly signal script and a paper-trading plan, no real orders.

## Robustness only (every run logged in `results/variants.csv`; none can rescue a fail)
Cost 20/60; cohort of 5 and 20; no skip (ranking month m, held m+1, m+2); ranking over 3 months ending m-1; hold 1 month
(one cohort); hold 3 months (three cohorts); buys 2 sessions after sales; trade at
s+2; size terciles (needs share counts); by calendar year; no write-offs; 1,000 random-cohort placebos.

## His size
VND 50 million start, 100-share lots at the raw price (HOSE's lot was 10 before 2021; 100 is used throughout, as asked).
Each target is rounded down to whole lots; report how many target stocks can actually be held and the return. This is
information, not a gate.

## Dated clarifications

**2026-12-30, after returns had been seen** (run 1: KILL, kept in `results/variants_run1.csv`). A code fix to match the rules
above, no rule changed: a buy cut short for lack of cash was dropped; its remainder is now retried like any unfilled buy.
