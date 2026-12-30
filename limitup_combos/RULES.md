# Limit-up rule combined with other projects: rules (2026-12-30)

Written and pushed before any combination result. Research and paper only. No prices after 2026-11-17. No tuning
after a fail and no extra variants. Source projects are read from their branches; definitions are theirs.

## What I have already seen of this history (not a fresh sample)

- The framework: selling next morning beats the ceiling close by about +2% a trade, but not keeping the stock to
  month-end (B - C -41 bp, t -0.55), **with B - C by year** (2011 +345, 2021 -346) and net of the market.
- Source projects' own results, at least in summary: regime filter KILL; insider purchases KILL; the loser and
  low-turnover studies' notes that liquid losers kept lagging and that the near-52-week-high basket's edge was
  mostly before late 2019. No combination of any of them with the limit-up rule has been computed.

## Common

- **Cost (main):** 0.027% a side plus 0.1% sale tax (buy 2.7 bp, sale 12.7 bp). Also 30 bp (10/20) and 40 bp
  (20/20) round trip. Idle cash earns nothing.
- **Price data:** the VCI snapshot of 2026-12-29 used by the limit-up work; HOSE flag, ceiling and reference price as
  in `limitup/RULES.md` amendment 1. Where a source used back-adjusted prices, returns are chained from
  close / exchange reference.
- **Order:** 1 past losers, 2 low turnover near high, 3 regime, 4 closing auction, 5 insider notices,
  6 strong accounts, 7 cheap stocks. Each is finished and reported before the next starts.
- **Keep only if all hold:** net t >= 2.7 (seven tries; about 5% split seven ways); positive in both halves of its own
  sample (split at the middle month); still positive at 30 bp and at 40 bp. Otherwise **drop**.
- Each gets a separate blind rebuild, a look-ahead check and a short REPORT.md.

## Conditions (1, 3, 4, 5): which ceiling closes to sell

- Positions: the framework backtest's (`limitup/framework/RULES.md`): 2011-01..2026-10, liquid HOSE stocks, monthly
  cycle, VND 10m a position in whole lots, T+2. For each position that triggers, **B** = sell next morning under
  the framework's sale rule, **C** = keep to the month-end rebalance. Only the costs change.
- The condition uses only what is public at the trigger day's close (day t). "Follow" = B if it says sell, else C.
- **Deciding number:** the mean over all triggered positions of (follow - C), t clustered by month.
  Also reported: (follow - B), against always selling.
- **Enough cases:** at least 100 triggers on each side (sell and keep), or the result is NOT ENOUGH CASES (dropped).
- Note: B and C each pay one sale, so the 30/40 bp checks hardly bite for conditions.

1. **Past losers** (`claude/loser-basket`). Sell if, on day t, the stock is in one of the two live cohorts: the 10
   eligible stocks with the lowest return over month m-1, formed at the end of month m and held for months m+1 and
   m+2. Eligible at formation: HOSE, 252 sessions since first price, traded on 40 of the last 60 sessions, 60-session
   median value >= VND 1bn; at least 10 traded sessions in the ranking month; ties by higher median value, then code.
   Sample: from the first month with two live cohorts. Cohorts are small, so this may end NOT ENOUGH CASES.
3. **Regime** (`claude/vnindex-regime-filter`). Sell if the jump model's state for day t is bear
   (`regime_filter/results/daily_signal.csv`, `signal_bull` = 0, which uses data up to t's close), keep if bull.
   Sample: from 2018-08-01. The committed series is used as it is.
4. **Closing auction** (`claude/fervent-curie-70l7ej`). Its P1430 is the close of the last 1-minute bar labelled
   14:00-14:29 on day t, its auction close the 14:45 bar. Sell if P1430 is below the auction close (the ceiling was
   reached only in the auction); keep if equal (already there). No bar in 14:00-14:29: the case is dropped and
   counted, as in the source. Sample: t from 2023-09-11.
5. **Insider purchases** (`claude/epic-goldberg-rpezcb`). Keep if a matched purchase notice for the stock is open at t:
   its entry day E (source rule: first session the notice could be traded) satisfies E <= t <= E + 19 sessions.
   Sell otherwise. Notices are rebuilt with the source's own fetch and match code. If they cannot be rebuilt, or
   either side has under 100 cases, this is reported and skipped.

## Baskets (2, 6, 7): which stocks to own

- The basket is the source project's, with its universe, signal, dates and trading rules (buys and rebalances at the
  close it specifies, its price-limit blocks, T+2, suspensions, delisting write-offs).
- **With the rule:** a holding that closes at its ceiling on day t, settled (bought at or before t-2), is sold at the
  next session's open (locked at the floor or not traded: next session that trades). The money stays in cash until the
  basket's next rebalance.
- **Deciding numbers,** monthly net returns, Newey-West t: (basket with rule - same basket without) **and**
  (basket with rule - equal weight of all eligible stocks, without the rule). It has to meet the keep conditions on both.
- Deciding runs use weights. VND 50m with 100-share lots is reported as information: at 20 names a slot is 2.5m and
  an equal-weight basket of hundreds cannot be bought at all.

2. **Low turnover near 52-week high** (`claude/quirky-archimedes-2buvx1`): 20 stocks, monthly, as in its RULES.md.
   Share counts come from its own fetch code (paid-in capital public by the signal date).
6. **Strong accounts** (`claude/strong-accounts-basket`): as in its RULES.md (May signal, 20 names, one year). Not run
   until the owner says that basket is finished.
7. **Cheap stocks:** not started, so no definitions exist to take. Only the overlay above is fixed here; the basket
   will be whatever that project pre-registers before its own results. Not run until it is finished.

## Dated notes
- 2026-12-30, after results for 1, 3 and 4: run order deviated from the list above (3 and 4 were run before 2,
  because 2 needs its source's data pull). No rule, definition or bar changed.
- 2026-12-30, combination 6, **not amended**. A review pointed out that in a one-year basket a ceiling sale would
  leave the slot in cash until the next May, so the test would mostly measure being out of the market. The
  strong-accounts basket's results were already committed when this was read (0943c17; only the file list and
  commit title were seen), so the rule stays as written. The report for 6 must say this.
- 2026-12-30, **amendment for combination 7 only** (no results exist; the project has not started). If its basket is
  held for longer than one month, a slot sold by the overlay buys back the same stock at the close of the first
  session of the next month (the basket's usual price-limit blocks and 5 retries; both trades charged).
