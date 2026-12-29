# VN30F pre-Tet test: pre-registered rules

Committed before any Tet or placebo return was computed. Changes after this commit must be
listed as dated amendments at the bottom. No tuning after a fail.

## Already seen before writing this (not blind)
- Truong, Friday & Nguyen (2025), JRFM, "The Lunar New Year Effect on Stock Market Returns:
  Evidence from HOSE" (abstract): VN30 daily, **2012-02-06 to 2024-12-31**; returns in the last
  2 and 5 days before Tet significantly above other days.
- Other abstracts and press reporting positive pre-Tet returns (Tran T.T. Anh 2020; Le 2015).
- So Tet 2018-2024 is in-sample for the idea. Only **Tet 2025 and 2026** are after Truong's sample.

## Data
- Cap: nothing after 2026-11-17 (repo DATA_CAP).
- Source: VCI daily bars via `src/fetch_vci_direct.py`, saved to `vn30f_tet/data/<SYMBOL>.csv`
  (gitignored): VNINDEX, VN30, VN30F1M, VN30F2M, and single-contract codes where needed.
- Cross-check against the committed `results/VNINDEX_decomposed.csv`, `results/VN30_decomposed.csv`
  and the VN30F1M closes in `results/level_c_equity_curves.csv`; report every mismatch.
- Trading calendar = dates with a VN-Index bar.

## Dates
- Lunar New Year day 1 (Vietnam), solar dates:
  2001-01-24, 2002-02-12, 2003-02-01, 2004-01-22, 2005-02-09, 2006-01-29, 2007-02-17,
  2008-02-07, 2009-01-26, 2010-02-14, 2011-02-03, 2012-01-23, 2013-02-10, 2014-01-31,
  2015-02-19, 2016-02-08, 2017-01-28, 2018-02-16, 2019-02-05, 2020-01-25, 2021-02-12,
  2022-02-01, 2023-01-22, 2024-02-10, 2025-01-29, 2026-02-17 (2027-02-06).
- L = last session before Lunar New Year day 1. Closure = the non-trading days between L and the
  next session. Check against exchange notices where obtainable; log which years were checked.
- **Main trade:** long one VN30F contract from the close of session L-5 to the close of session L
  (5 daily returns). 2-day version (robustness): L-2 to L.
- Tets used in the futures test: 2018-2026 (9).

## Contract, roll and expiry
- Expiry = third Thursday of the month; if not a session, the previous session.
- Hold the **earliest contract whose expiry is strictly after the exit date**. One contract for the
  whole window: no roll, no roll cost, never held into its expiry day.
- F1M on date t = earliest contract with expiry >= t; F2M = the next. So:
  - no expiry in [entry, exit] : F1M close at entry, F1M close at exit;
  - an expiry in [entry, exit) : F2M close at entry, F1M close at exit;
  - expiry on the exit date    : F2M close at entry and at exit.
- If F2M/F1M lacks a needed bar, use the VCI single-contract series for the same contract.
  If that is missing too, fall back to the expiring F1M contract held to its close on L, flag the
  year, and also report the result without it.
- Window return = exit_close / entry_close - 1, on 1x notional.

## Costs
Round trip 3.3 bp (main); also 2.3 and 5.3. Net = gross - cost. No slippage or margin financing
in the main number.

## Placebo (10,000 sets, numpy default_rng seed 20270206)
- Each set draws one 5-session window per trade year (2018-2026), uniformly from windows that lie
  in the same calendar year (entry and exit), end on or before 2026-11-17, have entry and exit
  prices, and share **no daily return** with the Tet period. Tet period = daily returns of sessions
  L-9 through L+10 for any Tet (10 before the closure, 10 after). Contract rules as above.
- Set mean = average of the 9 net returns. One-sided p = (1 + #{set mean >= observed mean}) / 10001.
- 2018 candidate windows start on or after 2017-08-10 by construction (same calendar year).

## Verdict: KILL unless all four hold (all at 3.3 bp)
1. Mean net return over 2018-2026 > 0.
2. Placebo p <= 0.10.
3. Mean net return > 0 with any single year left out.
4. Before VN30F launched (2017-08-10), an index points the same way: mean 5-session net return
   before Tet is > 0 **and** above the mean of ordinary (non-Tet-period) 5-session windows of the
   same years, for VN30 (Tets 2013-2017; index published Feb 2012) **or** VN-Index (Tets 2003-2017;
   daily trading from 2002). Both are reported; a disagreement is stated.

## Robustness only (cannot change the verdict)
Each is logged in `results/variants.csv`, pass or fail: costs 2.3 and 5.3; 2-day window; VN30 and
VN-Index full history (with placebo p); by-year table; Tets 2025-2026 alone; naive front-month
series with no roll handling; without any flagged fallback year; block/iid bootstrap 95% CI on the
mean; power (smallest mean excess return detectable with 9 events).

## Checks
- No look-ahead: entry date must be computable from dates announced before entry; no rule uses a
  price after the entry close to choose the trade. State whether any historical closure was
  announced or changed after the entry date.
- A separate agent rebuilds the main result and the four conditions from this file and the data only.

## If PASS
Script for Tet 2027 entry/exit/size, a paper-trading log, a one-page plan. Paper only: no broker
connection, no orders. If KILL: none of these.

## Amendments
- 2026-12-29, before any result was computed: in condition 4 the ordinary windows are those of the
  same calendar years that **exit before 2017-08-10**.
- 2026-12-29, before any result was computed: VCI's VN-Index starts 2004-01-05. Earlier bars
  (from 2000-07-28) come from CafeF's price-history endpoint, checked against VCI on 2004.
