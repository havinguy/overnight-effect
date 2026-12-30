# Pre-registered rules: machine-learning stock selection, HOSE

Written, committed and pushed before any return was computed. Later changes: dated, at the bottom, saying whether returns had
been seen.

## Question
Does a boosted-tree model on price and volume features pick HOSE stocks that beat the liquid universe, after weekly costs?

## Already seen on this sample (not fresh)
Earlier projects on the same universe and prices: liquid stocks showed momentum, not reversal, over 1-3 months; a near-52-week-
high basket led until late 2019; limit-up-heavy and recent-loser names lagged. The feature list was given with the request and
overlaps these.

## Samples
- Weekly: the last session of each week, s. Universe at s: HOSE member, >= 252 sessions since first price, traded >= 40 of the
  last 60, median daily value over 60 sessions >= VND 1 billion (raw price = adjusted x HOSE half-year factor dated <= s).
- Features, each a percentile rank within that day's universe: adjusted returns over 1, 5, 21, 63, 126 sessions; standard
  deviation of daily returns over 21 sessions; mean traded value over 5 sessions / over 60; close / highest close of 252
  sessions; median traded value over 60 sessions; number of limit-up closes in 21 sessions (close at high, return >= +6.5%;
  +4.5% before 2013-01-15).
- Target: percentile rank of the close-to-close return from s+1 to s+6 (last price carried over no-trade days).

## Model (no search)
HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200, random_state=0),
scikit-learn 1.10.0. For each test year from 2016: trained on every weekly sample whose s+6 is at least 10 sessions before the
first session of that year (expanding window).

## Portfolio and trading
Each week, the top fifth by prediction (rounded), equal weight, against the whole universe equal weight, both rebalanced
weekly. Trade at the close of s+1; price limits, T+2, sale money reused once settled (buys 2 sessions after sales),
suspensions and delisting as in the earlier projects. Cost 2.7 bp on buys, 12.7 bp on sales; stress 40 bp (20/20). Data stops
at 2026-11-17.

## Pass (all four), otherwise KILL
Weekly net excess = portfolio - universe.
1. Mean > 0 with Newey-West t >= 2 (lag floor(4 (T/100)^(2/9))).
2. Positive in both halves.
3. Positive at 40 bp.
4. Positive without the best 5% of weeks.
No tuning after a fail.

## Information only
Ridge (alpha 1) on the same data; weekly rank correlation of prediction and outcome; turnover; break-even cost.
