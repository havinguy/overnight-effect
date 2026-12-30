# Edge 17: the Friday effect (January as information). Rules, fixed 2026-12-30 before any return was computed

## Idea
The source list says the VN-Index rises on Fridays, but that the effect vanished in the VN30 once futures
were listed.

## Weekday results already seen. This is NOT blind
- This repo's **Thursday-close-to-Friday-open (overnight) numbers**, seen as CSV rows:
  `level_c_dayofweek.csv` (futures, gross about +3 bp, net negative), `levelb_dayofweek_basket.csv`
  (about +3 bp; by regime -7, +15, +5), `futures_basis_weekday.csv` (futures +3.6, index +2.5 bp).
- `CLAIMS_REGISTER.md` C12 (Monday+Tuesday against Wednesday+Thursday; close-to-close contrasts t 2.6-3.9,
  picked after seeing data) and C32 (no special weekday in the morning basis).
- Not opened: the close-to-close by-weekday rows of `level_b_rebuild_dayofweek.csv` and the other weekday CSVs.
- Published abstracts reporting positive Friday returns on the VN-Index (Choursiya 2026, sample 2001-2025;
  Le 2015; Pham et al. 2020), so the expected sign was known.

## Data
VN-Index daily (calendar and evidence sample), 2009-01-01 to 2026-11-17. VN30F1M/F2M closes from
2017-08-10. VCI, as in edge 6; kept in gitignored `data/`.

## Main rule
Buy at the close of a Thursday session, sell at the close of the next day, a Friday session. Only Fridays
whose previous session was the Thursday, one calendar day earlier.
Excluded everywhere (events and comparison): Tet periods (sessions L-9..L+10, L = last session before
Tet) and edge 6's pre-holiday sessions (the last session before a New Year, Hung Kings, 30 April/1 May or
2 September closure).

## VN30F
Earliest contract expiring strictly after the exit day (expiry = third Thursday, else previous session).

## Costs
- Round trip 3.2 bp; stress 6.4 bp.
- Plus VND 100,000 per calendar month for holding margin overnight, per contract: split equally over that
  month's trades, as a share of notional (price x 100,000). For the VN-Index sample the index level at
  entry stands in for the contract price.

## Definitions
- excess = mean net Friday return - mean gross return of all other sessions not excluded above.
- t = (coefficient of a Friday dummy on daily returns, minus mean cost) / Newey-West standard error, 5 lags.
- Halves: 2009-2017, 2018-2026.
- "Without the best 5%": drop the ceil(5% x n) highest-returning Fridays, separately in each sample.

## PASS needs all, otherwise KILL (no tuning after a fail). Base cost unless said
1. VN-Index excess > 0 with t >= 2.
2. VN-Index excess > 0 in both halves.
3. VN30F mean net > 0 at 3.2 bp and at 6.4 bp.
4. Without the best 5%: VN-Index excess > 0 and VN30F mean net > 0.

## Also reported, not part of the verdict
Whether t clears about 2.6 (the bar for five weekday tries). All five weekdays (previous session must be
the previous trading weekday: Friday for Monday). Friday open to close. January against other months on
the VN-Index (daily returns, same exclusions, number of Januaries stated). Results since 2023. VND per year
from one contract.
