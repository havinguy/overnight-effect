# Pre-registered rules: long-only pairs, HOSE

Written, committed and pushed before any return was computed. Later changes: dated, at the bottom, saying whether returns had
been seen.

## Question
Does tilting a pair of closely tracking stocks into the cheaper one, when they drift apart, beat just holding the pair?

## Already seen on this sample (not fresh)
Earlier projects on the same universe and prices: liquid losers kept lagging over 1 to 3 months (which leans against buying
the weaker leg); equal weight about 8% a year.

## Formation (last session of each December, using the previous 252 sessions)
- Eligible: HOSE member, >= 252 sessions since first price, traded >= 40 of the last 60, median value over 60 sessions >= VND 1
  billion (raw price = adjusted x HOSE half-year factor dated <= s).
- Each stock's log adjusted close (last price carried over no-trade days) is set to zero at the first of the 252 sessions.
- All pairs are ranked by the sum of squared differences; 20 pairs are taken greedily from the smallest, each stock once.
- sigma = standard deviation of the pair's spread (a minus b) over those 252 sessions.

## Trading year
- Each pair gets 1/20 of the capital, 50/50. The spread continues from the formation start: **it is not reset to zero in
  January** (this is how "no reset in January" is read).
- Signal at each close. Spread > +2 sigma: move the whole pair into b. Spread < -2 sigma: into a. Once in one leg, return to
  50/50 when the spread reaches or crosses zero. A signal trades at the next session's close.
- Otherwise positions drift; no other rebalancing within the year.
- A leg that leaves HOSE: both legs are sold (the leaver at its next traded close; -100% if it never trades again) and that
  money stays in cash to year end.
- At the next formation all old positions are sold and the new pairs bought.
- No sale on a floor close (-6.5% at the low; -4.5% before 2013-01-15), no buy on a ceiling close, no trade without volume;
  retried daily while the signal stands. Sale money is reused once settled (buys 2 sessions after sales). T+2.

## Benchmark
The same pairs, held 50/50 and reset at each month-end (same execution, costs and delisting rule).

## Cost, sample, verdict
2.7 bp on buys, 12.7 bp on sales (15.4 bp round trip); stress 40 bp (20/20). Formations December 2012 onward; data stops at
2026-11-17. Monthly returns. **KILL unless all four:** mean monthly (pairs - benchmark) net > 0 with Newey-West t >= 2; positive
in both halves; positive at 40 bp; positive without the best 5% of months. No tuning after a fail.

## Information only
10 and 40 pairs; triggers 1.5 and 2.5 sigma.

**2026-12-30, after a first output had been seen** (kept in `results/variants_run1_bug.csv`; it is invalid). Code bug, no rule
changed: at each new formation the strategy's old positions were never marked for sale, so it largely kept the first year's pairs.
**2026-12-30, after returns had been seen** (kept in `results/variants_run2_no_writeoff.csv`). The -100% write-off stated
above was not implemented; it now is.
