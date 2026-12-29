# VN30 futures expiry-day settlement test: pre-registered rules

Written 2026-12-29, **before any return or index move for this test was computed**. Nothing below changes after the first
run. A fix that makes the code match this text is allowed and must be logged in `REPORT.md`. No tuning after a fail.
This study is separate from the late-day momentum test; neither changes the other's rules.

## Settlement rule (why the sample starts in June 2022)
Final settlement price = simple average of VN30 over the last 30 minutes of the last trading day (15 minutes continuous +
15 minutes closing auction), excluding the 3 highest and 3 lowest continuous-session values. Effective 1 June 2022, first
used for the 16 June 2022 expiry. Before that it was the VN30 close.
Sources: VSDC notice, https://vsdc.vn/vi/ad/150824 ; HNX contract template,
https://hnx.vn/vi-vn/huong-dan/chi-tiet-thu-tuc-36-65.html (read 2026-12-29; expiry = third Thursday of the month, or the
previous trading day if that is a holiday).

## Sample
- Every expiry from 2022-06-16 whose next session is on or before **2026-11-17** (frozen data boundary).
- Trading calendar and expiry dates: built as in the late-day momentum study (union of daily bars).

## Data
- VN30 index and `VN30F1M`/`VN30F2M` from DNSE: 1-minute bars; 5-minute bars on a date with no 1-minute bar. Bars are
  stamped at their start, Vietnam time.
- VCI and VNDirect are checks only. No price is edited by hand.

## Main test
On expiry day E:
1. `I1` = VN30 close of the last bar stamped in [14:05, 14:15) (level as of 14:15). `I2` = close of the 14:45 bar.
   `m = I2 / I1 - 1`.
2. Direction = `-sign(m)`. No trade if `m = 0` or an input is missing.
3. Entry = `VN30F2M` close of the 14:45 bar on E (the next contract, at the closing auction).
4. Exit = price as of 11:30 on the next session N: close of the last `VN30F1M` bar stamped in [11:20, 11:31). From N the
   continuous front series is that same contract.
5. Net bp = `direction * (exit / entry - 1) * 10000 - 3.3`.

**Known limit of this definition:** `I2` includes the closing-auction print, which is not known when an auction order is
placed. The main test is kept as briefed; the executable variant below measures how much that matters.

## Control: non-expiry Thursdays
Same signal, times and cost on every trading Thursday in the sample that is not an expiry day. The contract is the one an
expiry-day trader would end up holding, i.e. the liquid one: entry `VN30F1M` 14:45 close, exit `VN30F1M` on the next
session. (`VN30F2M` barely trades on ordinary days; the literal F2M version is reported as a check, not gated.)

## Verdict
**PASS only if all five hold, otherwise KILL:**
1. mean net return per expiry trade > 0;
2. t >= 2.0, Newey-West standard error, lags = floor(4 (n/100)^(2/9));
3. mean net > 0 in both halves (expiry trades split into two equal counts by date);
4. mean net on expiries > mean net on non-expiry Thursdays;
5. at least 40 expiry trades.

## Also reported: the index move itself
`m` (mean, signed) and `|m|` (mean size), and the share of positive moves, on expiry days against non-expiry Thursdays, with
the difference and a Welch t. The map's bar for that gap is 15 bp. Reported; it does not gate.

## Robustness (reported only; none can rescue a fail)
- Cost 2.3 bp and 5.3 bp.
- Exit at the next session's open (open of the first `VN30F1M` bar) and next close (14:45 bar).
- By calendar year.
- Placebo: 10,000 random draws (seed 1) of as many non-expiry Thursdays as there are expiry trades; report where the expiry
  mean falls in that distribution.
- Executable variant (added here, declared in advance): `I2` = VN30 close of the last bar stamped in [14:20, 14:30), so the
  signal is complete before the auction. Same entry, exit and cost.

## Scope
Paper only. No broker connection, no orders.
