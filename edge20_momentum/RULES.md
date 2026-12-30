# Pre-registered rules: 12-month momentum, HOSE (edge 20)

Written, committed and pushed before any return of this strategy was computed. Later changes: dated, at the bottom,
saying whether returns had been seen. Research and paper only.

## Already seen on this history (not fresh)
Earlier projects on HOSE 2012-2026: liquid past-month losers kept lagging; a basket near its 52-week high beat equal
weight until late 2019 and much less after; equal weight grew a few percent a year. These lean towards momentum working.
No 6- or 12-month return ranking has been run here.

## Data
The limit-up work's VCI snapshot of 2026-12-29 (not in git): raw daily prices, exchange reference price, ceiling and
floor, matched volume, for every code incl. delisted. **Nothing after 2026-11-17.** It differs from the edge-15 data:
adjusted price is chained from close / exchange reference (last close off HOSE); a day is HOSE when its ceiling and
floor match HOSE's band (two dates with corrupt limits excluded); prices start 2010-10, so the first signals are late 2011.

## Universe, engine, statistics
Copied from `claude/edge15-lottery-filter` (`engine.py` unchanged; universe as in its `run.py`): at the last session
of month s, HOSE member, >= 252 sessions since first price, traded >= 40 of the last 60, median matched value over 60
sessions >= VND 1bn (raw price = adjusted x factor from a half-year sample dated <= s). Months with fewer than 20
eligible names are skipped. Trade at the next session's close; price limits, retries, suspensions, delisting, -100%
write-off; `buy_delay=2, settle=True`. Equal weight, long only, reset monthly.

## Signal
Adjusted return from the month-end 12 months before s to the month-end 1 month before s, for eligible stocks that had
a price 12 month-ends ago. **Hold the top fifth** (round(N/5), ties by code).
**Benchmark:** equal weight of the full eligible universe, same engine and costs.
**Costs:** 2.7 bp on buys, 12.7 bp on sales. Stress: 40 bp round trip (20 / 20).

## Pass (all four), otherwise KILL
1. Mean monthly (basket net - benchmark net) > 0 with Newey-West t >= 2 (lag floor(4 (T/100)^(2/9))).
2. Positive in both halves (split at the middle month).
3. Positive at 40 bp.
4. Positive without the best 5% of months.
No tuning after a fail.

## Information only
6-month formation; no skipped month; top 10 stocks; bottom fifth. Main rule by calendar year and since 2023.
