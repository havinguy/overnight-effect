# RULES: the run-up before a cash dividend's ex-date (HOSE)

Written and pushed before any strategy return was computed. No tuning after a fail. Changes go under
"Amendments" with a date and reason.

**Question:** does buying after a cash dividend's ex-date is announced and selling just before it beat the
market after costs? (Starting point: Ngoc and Cuong 2016, not read in full.)

## Data (cut-off 2026-11-17, enforced in the download and again in the code)
- **Events:** VCI `iq.vietcap.com.vn/.../v1/events`, `eventCode` DIV (cash) and ISS. Fields `ticker`,
  `publicDate`, `exrightDate`, `valuePerShare` (VND).
- **Notice date check (done before these rules):** in 2012-05, 2018-04, 2022-05, 2025-05, 102 events matched a
  HOSE record-date notice; HOSE's date equalled `publicDate` in 84 and was 1-10 days earlier in 18, never
  later (`check_notice_dates.py`, `results/notice_date_check.csv`).
- **Prices:** VCI chart endpoint: adjusted open/close, volume, and `accumulatedValue` (traded value, VND
  million, unadjusted). VN-Index from the same source; its dates are the trading calendar.
- **Universe:** tickers that appear in HOSE's disclosure feed (cached by the insider study), on HOSE from
  their first headline there to 180 days after their last. Period 2008-01-01 to 2026-11-17.

## Eligibility (known before entry)
A stock is eligible on session d if it is on HOSE and its median traded value over the 60 sessions before d
(no trade = 0) is at least **VND 1 billion**.

## Trade
- Cash dividends; several on one ticker and ex-date are one event with summed value. Require
  `publicDate < exrightDate <= publicDate + 90 days`.
- `X` = first session on or after `exrightDate`. **Exit:** close of session `X-1`.
- **Entry:** close of the first session strictly after `publicDate`, but no earlier than `X-15`.
  Strictly after, so the clock time of the notice does not matter.
- Eligible at the entry session, and the stock trades that session.
- **Settlement:** `exit - entry` at least 3 sessions before 2022-08-29 and 2 after (T+2.5 settlement).
  This tightens the brief's "T+2" for the years when shares arrived too late to sell on T+2.
- **Ceiling:** no buy if the entry close is up 6.5% or more on the previous close (4.5% before 2013-01-15).
- **Floor:** if the exit close is down that much, sell at the next close that is not (counted).
- A missing exit bar: next close that trades (counted). Never trades again: last close.

## Returns
- Stock: adjusted close to adjusted close. Both ends are before the ex-date, so adjustment cancels.
- **Benchmark:** equal-weight mean of daily close-to-close returns of all eligible stocks that traded that
  session and the one before. Daily moves beyond +/-16% are left out of the mean (no HOSE limit allows them
  for a seasoned stock).
- **Costs:** 15.4 bp round trip: 2.7 bp on the entry, 12.7 bp on the exit. Also 30 and 40 bp.
- **Portfolio series:** each session, the equal-weight mean over open positions of (stock return - benchmark
  return), costs charged on the first and last day held. No position: 0. A month's return is the sum of its
  days. All months from the first trade to the cut-off are in the series.

## Pass (all four, on the monthly series at 15.4 bp unless stated)
1. Mean above 0 with Newey-West (6 lags) t of at least 2.
2. Mean above 0 in each half of the months.
3. Mean above 0 at 30 bp and at 40 bp.
4. Mean above 0 after removing the best 5% of months (rounded up).

Otherwise **KILL**. Under 100 trades: no verdict.

## Information only (cannot rescue a fail)
Against the VN-Index; top third by dividend yield (`valuePerShare` / entry session's value/volume); stock
dividends (ISS "Cổ tức bằng Cổ phiếu" and bonus shares); holding to the close of the ex-date less 5% tax on the
dividend; mean excess per trade; concurrent positions.

## Known weaknesses, fixed in advance
- VCI shows the final ex-date. A date changed after the first notice would look known earlier than it was.
- Some delisted stocks have no VCI history.
- The series equal-weights every open position. A VND 40-50 million account in 100-share lots can hold only a
  few, so its results will differ from the series.
- Rule changes relative to the brief: the settlement rule above; ceiling and floor handling; the outlier trim
  in the benchmark.

## Amendments
1. **Traded value (made AFTER seeing a first result).** VCI's `accumulatedValue` is empty before 2022-09-15, so
   the first run failed every earlier stock and tested 2022-2026 only (238 trades: KILL; `results/run1_*`).
   Before that date traded value is now **adjusted close x volume**. Adjustment scales old prices down, so
   this understates old value and admits fewer stocks than VND 1 billion would; which stocks it excludes
   depends on their later payouts. Applies to the eligibility filter (strategy and benchmark alike) and to
   the yield used in the information-only rows. Nothing else changes.
2. **Traded value again (made AFTER results).** The blind rebuild found, and I verified, that
   `accumulatedValue` is 50-200 times too small from 2022-09-15 to 2024-07-19 (FPT implied price VND 599
   against a close near 45,800). The proxy (adjusted close x volume) now applies to every date before
   2024-07-22. Earlier results stay on record: first run `results/run1_*`, after amendment 1 `results/run2_*`.
