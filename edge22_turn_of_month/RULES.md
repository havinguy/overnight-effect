# Edge 22: turn of the month. Rules, fixed 2026-12-30 before any return of this test was computed

## Idea
The source list says the turn-of-month effect has little support in Vietnam once pre-holiday effects are
removed.

## Already seen on this sample. This is NOT fully blind
- No turn-of-month window has been computed in this session; a search of `CLAIMS_REGISTER.md` and
  `results/LOG.md` for "turn of month" / "month end" is the only check made of the repo.
- Overlapping results seen: returns of the first 1-10 sessions **after New Year** on the VN-Index 2001-2026
  and VN30F (positive); **January** against other months (+14.5 vs +2.3 bp a day, edge 17); sessions around
  Tet, 30 April and 2 September (Tet validation and edge 6); weekday means (edge 17).
- Published abstracts: Le (2015) finds little turn-of-month support after pre-holiday effects; Le et al.
  (2016) and Luu et al. (2016) report a turn-of-month effect in Vietnam; McGuinness and Harris (2011) in
  China and Hong Kong.

## Data
As in edges 6 and 17: VN-Index daily (calendar and evidence sample), VN30F1M/F2M closes, VCI, capped at
2026-11-17, gitignored in `data/`.

## Main rule
For each month m: buy at the close of its second-to-last session, sell at the close of the third session of
month m+1 (four daily returns). Entry on or after 2009-01-01, exit on or before 2026-11-17.
Drop the window if
- any of its five closes is in a Tet period (sessions L-9..L+10, L = last session before Tet), or
- a New Year, Hung Kings, 30 April/1 May or 2 September closure (edge 6 definition) has a closed weekday
  between entry and exit.
The number of windows kept and dropped is reported.

## VN-Index test
Daily close-to-close returns. Dummy = 1 on the four days of each kept window. Comparison days = all other
sessions except: Tet periods, edge 6 pre-holiday sessions, and every turn-of-month day (dropped windows
included). Excess = dummy coefficient - 0.8 bp (3.2 bp per window over four days). t = excess /
Newey-West standard error, 5 lags. No margin fee. Halves by entry year: 2009-2017, 2018-2026.

## VN30F test
From 2017-08-10. The contract expiring in month m+1 (the F1M row at both ends; if F1M has no bar on the
day after an expiry, the F2M row, as in edge 17). Net = exit/entry - 1 - 3.2 bp - one VND 100,000 margin
fee as a share of notional (entry price x 100,000). Stress: 6.4 bp plus the fee. Windows without a price
are counted and listed.

## PASS needs all, otherwise KILL (no tuning after a fail)
1. VN-Index excess > 0 with t >= 2.
2. VN-Index excess > 0 in both halves.
3. VN30F mean net per window > 0 at 3.2 bp and at 6.4 bp.
4. Without the best 5% of windows (ceil(5% x n), ranked by window return in each sample separately):
   VN-Index excess > 0 and VN30F mean net > 0. Removed windows' days do not return to the comparison days.

## Information only
Holiday windows left in (Tet still dropped); last session only; first three sessions only (both on the
main rule's kept windows); since 2023; VND per year from one contract.
