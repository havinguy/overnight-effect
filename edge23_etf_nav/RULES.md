# RULES: the ETF E1VFVN30 bought below its net asset value

Written and pushed before any return was computed. No tuning after a fail. Real bugs may be fixed, each with a
dated note under "Amendments".

**Question:** when E1VFVN30 closes below the NAV per unit of the same day, and that NAV later becomes public,
does buying then beat holding the NAV, after costs?

## Data (ends 2026-11-17)
- **NAV:** HOSE disclosure feed, daily notices "E1VFVN30: Thông báo thay đổi giá trị tài sản ròng ngày
  dd/mm/yyyy" (weekly and period reports excluded). The figure is in a scanned PDF, read by OCR.
- **Publication time:** the notice's `postedDate` (Vietnam clock time). With several notices for one NAV date,
  the first one's time and value are used; corrections are counted, not used.
- **Parsed value:** NAV per unit, accepted when the per-unit figure and the per-lot figure / 100,000 agree
  within 0.002%. If only one of the two is read, it is accepted when within 5% of that day's ETF close. A day
  still unread is filled from the "previous period" figure of the next notice, keeping the original
  publication time. Anything else is left missing.
- **Price:** E1VFVN30 daily close and volume from VCI; its trading days are the calendar (VN-Index dates).
- Only NAV dates that are trading days with a trade in the ETF are used.
- Unit splits and cash distributions are checked for; a date with one is not traded across without
  adjustment (amendment if found).

## Signal and trade (long only, one position at a time)
- A NAV is **usable at session s's close** if it was posted before 14:00 on s or earlier. A notice with no
  clock time is usable from the second session after its posting date.
- `L(s)` = the usable NAV with the latest NAV date. `gap = close(NAV date) / NAV - 1`.
- **Buy** at the close of s when flat, `L(s)` is newly usable at s (its NAV date is later than `L(s-1)`'s), its
  gap is **-0.50% or lower**, and its NAV date is at most 5 sessions before s.
- **Sell** at the first close at least the settlement lag after entry where `L(s)`'s NAV date is later than the
  signal's and its gap is 0 or higher; otherwise at the close 20 sessions after entry. Settlement lag: 3
  sessions before 2022-08-29, 2 after.
- No buy if the ETF close is up 6.5% or more on the day. Trades still open at the data end are dropped.

## Returns
- **Excess per day held** = ETF close-to-close return - NAV per unit return over the same sessions (a missing
  NAV carries the last one). Days held are those after entry through exit.
- **Costs:** 2.7 bp on the buy, 12.7 bp on the sale (commission 0.027% a side plus the 0.1% securities
  transfer tax on sales, which applies to listed fund certificates). Also 30 and 40 bp round trip.
- **Monthly series:** sum of daily net excess in the month; zero when not held. From the first month with a
  usable NAV to the data end.

## Marks (all four needed to pass, at 15.4 bp unless stated)
1. Mean monthly excess above 0 with Newey-West (6 lags) t of at least 2.
2. Above 0 in each half of the months.
3. Above 0 at 40 bp.
4. Mean net excess per trade above 0 after removing the best 5% of trades (rounded up).

Otherwise **KILL**. Under 30 trades: **NO VERDICT**. Under 5 years of usable daily NAV: **PARKED**.

## Information only
How often the gap is beyond 0.25%, 0.50% and 1.00% each way; mean and median trade; results by year; 30 bp.

## Known limits, fixed in advance
- The fill is assumed at the closing auction price. The ETF can be thin; no slippage is modelled.
- "Excess over NAV" is not a return you can hold: the trade still carries the market's move.

## Amendments
All dated 2026-12-31, after the NAV data check and **before any return was computed**.

1. **Friday's NAV is dated Sunday.** The fund publishes daily NAV for Monday to Thursday, then one dated Sunday.
   A NAV dated on a non-trading day now stands for the last session up to 3 days before, if that session has no
   NAV of its own, and keeps its own publication time. Check: Sunday NAVs sit against the Friday close as
   same-day NAVs do (median gap 0.16% and 0.11%, standard deviation 0.67% and 0.76%).
2. **Wrong documents.** Some notices attach a creation basket (which quotes the previous day's NAV) or another
   fund's report. A document naming those is rejected; the notice's other attachments are tried.
3. **Wrong headline date.** A NAV is dropped when the document's dates can be read and none is the headline's
   date (16 notices; one headlined 07/08/2021 holds the 07/07/2021 report).
4. **Second reading.** NAVs on possible buy dates that were read only once were read again at 300 dpi
   (`reread.py`): 127 of 128 agreed; where they differ the second reading is used (one case, checked by eye).
   By eye: 20 random notices, 19 exact and 1 wrong document (amendment 2).

Dated 2026-12-31, **after the first result** (kept as `results/run1_*`: KILL, 144 trades, -0.08% a month,
t = -1.04). Both are bugs found by the blind rebuild.

5. **Previous-day reports.** Amendment 3 let through a report for the day before the headline, because its filing
   date matches the headline. The report's own "As at" date (or the first of its two column dates) must now be
   the headline's date.
6. **Look-ahead in the fill.** A NAV taken from the next notice's "previous period" column now carries that next
   notice's publication time, not the earlier one.
