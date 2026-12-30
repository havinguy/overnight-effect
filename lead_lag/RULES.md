# VN30F vs VN30 index, minute by minute: pre-registered rules

Written 2026-12-30, **before any lead-lag statistic or 1-minute strategy return was computed**. Nothing below changes after
the first run. A fix that makes the code match this text is allowed and is logged in `REPORT.md`. No tuning after a fail.
Every variant that is run is listed in the report.

## What was already known about this data (from the late-day momentum and expiry-day runs)
- Both series come from DNSE's chart feed. Bars are stamped at their start, Vietnam time. VN30F 1-minute bars start
  2018-08-13; VN30 index 1-minute bars start 2020-05-11. Both lack most of 22 Mar to 21 Sep 2023.
- DNSE and VCI index closes agree within 0.5 bp on 99.6% of common minutes at the same stamp (about 11% if shifted a
  minute). That checks the two vendors' stamps, **not** that the index and futures clocks are aligned.
- On VN30F, following the day's direction from 14:00 to 14:45 earned about +11.6 bp gross on big-move days and +5.1 bp on
  other days. Following the index's 14:15-14:45 move on expiry days into the next morning went the same way. So some
  momentum in VN30F over tens of minutes is already suspected. No 1-minute cross-correlation or autocorrelation was looked at.

## Sample
- Continuous sessions only: minutes stamped 09:15-11:29 and 13:00-14:29. No auctions, lunch or overnight.
- Days from 2020-05-11 to **2026-11-17** where both `VN30F1M` and `VN30` have at least 180 of the 225 minutes.
- A missing minute inside a session takes the previous close (zero return).
- Return `r_t = ln(close_t / close_{t-1})`, never across a session boundary.
- Halves: the sample days split into two equal counts by date.
- VCI is a check only. No price is edited.

## Question (a): who leads
- For each day, `rho(k) = corr(f_t, i_{t+k})` for k = -10..10, pairs inside one session. `k > 0` means futures first.
  Daily values are averaged; t uses a Newey-West error on the daily series, lags = floor(4 (D/100)^(2/9)).
- **Raw** and **stale-adjusted** versions. Adjusted: each series is replaced by the residual of an AR(5) on its own lags,
  fitted on the previous 20 sample days only (the first 20 days are dropped from both versions).
- Lead statistic `D = sum_{k=1..5} rho(k) - sum_{k=1..5} rho(-k)`, per day, on the adjusted series.
  **"Futures lead"** if mean D > 0 with t >= 2 in both halves; **"index leads"** if mean D < 0 with t <= -2 in both halves;
  otherwise **"no clear lead"**.
- Lead length: the largest k such that every lag 1..k has adjusted mean rho of at least 0.02 and t >= 2.
- **Stale-price tests.** (i) lag-1 autocorrelation of each series; (ii) how much of raw D survives the adjustment: under
  half means "mostly stale prices"; (iii) D on days with high versus low index autocorrelation (split at the median);
  (iv) D on 5-minute returns (lags 1..2), where one-minute staleness matters less.
- **Limit fixed in advance:** an AR filter cannot remove all non-synchronous trading, and the index and futures clocks
  cannot be checked against each other. A lead of one minute only will be reported as *not separable* from those two causes.

## Question (b): one trading rule, VN30F prices only
1. Signal at the end of minute t: `|f_t|` above the 99th percentile of `|f|` over all session minutes of the previous 20
   sample days. Direction = sign of `f_t` (follow the move).
2. Skip one full minute. Enter at the **open of bar t+2**. Exit at the **open of bar t+7** (5 minutes). Both inside the same
   session; otherwise no trade. A missing entry or exit bar: no trade.
3. One position at a time: the next signal must satisfy t' >= t + 5.
4. Net bp = `direction * (exit / entry - 1) * 10000 - cost`, cost **3.3 bp** round trip.
5. t-statistic clustered by day: with `s_d` = sum over day d of (trade net - overall mean), over every sample day
   (zero if no trade), variance of the mean = [sum s_d^2 + 2 sum_{L} (1 - L/(M+1)) sum s_d s_{d-L}] / n^2,
   M = floor(4 (D/100)^(2/9)).

**PASS only if all hold, otherwise KILL:** mean net > 0 at 3.3 bp; t >= 2.0; mean net > 0 in both halves; mean net > 0 at
5.3 bp; at least 100 trades. Question (a) does not enter the verdict: a lead is not a pass.

## Declared variants (reported only; none can rescue a fail)
Gross; cost 2.3 and 5.3 bp; entry one minute later (t+3, exit t+8); longs; shorts; by year.

## Scope
Paper only. No broker connection, no orders.

## Amendment, 2026-12-30: trading cost (made AFTER all results had been seen)
Harry's instruction of 2026-12-30: "from now on, implement the cheapest trading cost available". Because the results of this
study were already known, **the verdict's cost stays 3.3 bp**. Other costs are reported beside it and cannot change it.

- DNSE's derivatives fee schedule, effective 2026-05-01, read 2026-12-30
  (https://hdsd.dnse.com.vn/san-pham-dich-vu/bieu-phi-dich-vu-dnse/bieu-phi-giao-dich-phai-sinh): commission VND 1,000 per
  contract per side below 100 contracts a day; exchange fee 2,700; clearing 2,550; income tax 0.1% x price x multiplier x
  initial margin ratio / 2 per side. With the 2.3 bp fee-and-tax figure this study already assumes that commission.
- One tick (0.1 point) of slippage per side stays in the main case: 2.3 + 1.0 = 3.3 bp.
- Added sensitivities: **3.2 bp** (zero commission, reported for VNDirect by a web search; its page refused the request, so
  unverified) and **3.5 bp** (ACBS, VND 3,000 per contract, figure supplied in the request, not checked).
