# Edge 6: pre-holiday effect without Tet. Rules, fixed 2026-12-30 before any run of this test

## Already seen on this sample. This is NOT a blind test
From the Tet validation run (VN-Index 2001-2026 and VN30F 2018-2026), the exact trade below
(one session before the closure), excess over ordinary sessions, gross, one-sided placebo p:

| Holiday | VN-Index 2001-2026 | VN30F 2018-2026 |
|---|---|---|
| 30 April | +56 bp, p 0.035 (n=26) | +69 bp, p 0.066 (n=8) |
| 2 September | +43 bp, p 0.062 (n=26) | +30 bp, p 0.254 (n=9) |
| New Year | +15 bp, p 0.286 (n=25) | +24 bp, p 0.310 (n=9) |
| Hung Kings | +15 bp, p 0.290 (n=20) | -9 bp, p 0.595 (n=9) |

Also seen for the same holidays: 2, 3, 5 and 10 sessions before and after (the Tet validation grid).
Also seen: Le (2015, SSRN; abstract only) reports +0.651% per one-day pre-holiday session excluding Tet.
**Consequence:** a pass is a reason for a paper test, not proof.

## Events
- Calendar = dates with a VN-Index bar. A closure = a maximal run of weekdays with no bar (weekends ignored,
  so closures that touch merge).
- Holidays: 1 January, Hung Kings (10/3 lunar), 30 April, 1 May, 2 September. A closure belongs to them if a
  holiday date lies within 4 calendar days of one of its missing weekdays. No missing weekday = no event.
- Hung Kings solar dates 2009-2026: 04-05/2009, 04-23/2010, 04-12/2011, 03-31/2012, 04-19/2013, 04-09/2014,
  04-28/2015, 04-16/2016, 04-06/2017, 04-25/2018, 04-14/2019, 04-02/2020, 04-21/2021, 04-10/2022,
  04-29/2023, 04-18/2024, 04-07/2025, 04-26/2026.
- **Tet is left out entirely** and never counts as support: closures around Lunar New Year are dropped, and
  sessions L-9..L+10 around each Tet (L = last session before it) are removed from the ordinary sessions.
- Unexplained missing weekdays are listed, not traded.

## Trade
Buy at the close of the session before L, sell at the close of L, where L = last session before the closure.
One close-to-close return; nothing is held through the closure. Entry and exit in 2009-01-01..2026-11-17.

## Samples and costs
- Evidence: VN-Index closes, 2009 to 2026-11-17.
- Tradable: VN30F from 2017-08-10. Earliest contract expiring strictly after the exit day.
- 3.2 bp round trip including slippage; double = 6.4 bp.

## Definitions
- net = return - cost. excess = mean net event return - mean gross return of ordinary sessions
  (not an event session, not in a Tet period) of the same sample.
- t = (OLS coefficient of an event dummy on daily returns, events + ordinary sessions, minus cost)
  / its Newey-West standard error (5 lags).
- Halves: 2009-2017 and 2018-2026.

## PASS needs all, otherwise KILL (no tuning after a fail)
1. VN-Index: excess > 0 with t >= 2.
2. VN-Index: excess > 0 in each half.
3. VN30F: mean net > 0.
4. At 6.4 bp: VN-Index excess > 0 and VN30F mean net > 0.
5. Without the 3 best events: VN-Index excess > 0 and VN30F mean net > 0.

## Information only
2- and 3-session windows (close L-h to close L); each holiday alone (a merged closure counts for each
holiday it covers); the first session after (close L to next close, which holds through the closure);
number of events; VND per year from one VN30F contract (100,000 VND per point).
