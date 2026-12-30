# Edge 2: long-only trend filter on VN-Index

Written before any return of these rules was computed. Do not change after a run.

## What was already seen
The earlier regime-filter study used a 200-day average as a benchmark, checked daily, 2018-08-03 to
2026-11-17, 40 bp: Sharpe 0.55 against 0.47 for holding, worst fall -16.6% against -40.3%. That period is
inside this sample. So this is **not a blind test**, above all after August 2018.

## Data
- VN-Index daily closes from VCI, 2006-11-20 to 2026-11-17 (`data/VNINDEX.csv`: date, close). Closes match
  the repo's `VNINDEX_decomposed.csv` where both exist.
- E1VFVN30 daily closes from VCI since listing (`data/E1VFVN30.csv`), information only.

## Main rule
- At the last session of each calendar month (the next row is in a new month): signal = in if close > mean
  of the last 200 closes including that day, else out. The final row of the data is never a month end.
- Trade at the next session's close. So a signal at row i sets the position for returns from row i+2
  (return = close[t]/close[t-1]-1), until the next signal takes effect.
- Out = cash earning zero. Positions are computed on the whole history, then cut to the sample. Before the
  first signal the position is out.
- Main sample: sessions from 2009-01-01 to 2026-11-17. Earlier sessions with a signal: information only.
- T+2: monthly trading never sells within two sessions of buying, so it does not bind.

## Costs
- Main: buy 2.7 bp, sell 12.7 bp (0.027% commission a side plus 0.1% sale tax), 15.4 bp round trip.
- Also 30 and 40 bp round trip, split evenly between the two sides.
- Costs fall on the first day a new position applies. Holding pays one buy at the start of the sample, and the
  filter pays a buy if it starts the sample invested. No closing sale is charged to either.

## Measures
- Sharpe = mean/sd (n-1) of daily returns * sqrt(252), cash rate zero.
- CAGR = (product of (1+r))^(252/sessions) - 1.
- Worst fall = largest drop from the running peak of equity that starts at 1.
- Halves = the sample's sessions split in two equal halves (first half = floor(n/2)).

## Pass (main rule, unrounded). All must hold, both at 15.4 bp and at 40 bp:
1. |worst fall| <= 2/3 of holding's.
2. Sharpe above holding's in the full sample, the first half and the second half.
3. CAGR >= holding's CAGR minus 1 percentage point.
4. Sharpe above the 95th percentile of 1,000 random filters.
Otherwise KILL. No tuning afterwards.

## Random filters
The main rule changes position only on trade dates (the session after a month end). Cut the sample into the
blocks between those dates. Count the filter's in-blocks, out-blocks, the number of runs of each, and its
starting state. A random filter has the same counts, with run lengths drawn uniformly from all ways of
splitting the in-blocks into the in-runs and the out-blocks into the out-runs
(numpy default_rng(0)). Same costs. Reason for using month blocks instead of days: a random filter should
face the same monthly-trading constraint as the rule. Time in market is matched in months, so it can differ
slightly in sessions.

## Information only (no effect on the verdict), all at 15.4 bp unless stated
a. 10-month average: month-end close > mean of the last 10 month-end closes including it.
b. Daily check with a 2% band on the 200-session average: enter when close > 1.02*average, leave when
   close < 0.98*average, else keep; trade next close; never sell within 2 sessions of buying.
c. 100-session average, monthly.
d. Main signal applied to E1VFVN30 closes, against holding E1VFVN30, from its first signal day after listing.
e. Cash earning a flat 5% a year on out days. This rate is an assumption, not a data series.
f. Sessions before 2009 that have a signal.

## Changes from the suggested design
- The data starts in 2006, not at the repo file's 2011, so that the 2009 start has a full 200-session history.
- Random filters are built in month blocks (above).
- The deposit rate is a flat assumption.
