# RULES: buying after insider purchase notices (HOSE)

Pre-registered: committed before any stock or index return was computed. Changes after that commit go
under "Amendments" with a date and reason, and never after seeing results.

## 1. Data

| What | Source | Use |
|---|---|---|
| Notice publication time | HOSE disclosure feed (`api.hsx.vn/n/api/v1/1/news`), `postedDate` | timing only |
| Trade terms (buy/sell, planned volume and window, insider) | CafeF `GDCoDong` | which notices are purchases |
| Adjusted daily open/close, raw volume | VCI chart endpoint | returns |
| Raw close, reference price, open, matched value | CafeF `PriceHistory` | liquidity floor, ceiling test |
| VN-Index open/close | VCI | benchmark, trading calendar |

CafeF's own `PublishedDate` is never used: it often falls after the planned window had opened.

## 2. Events

- **Purchase:** a CafeF record with planned buy volume > 0, planned sell volume = 0 and a planned start date.
  Executed, partly executed and cancelled plans all count: the trader cannot know the outcome at entry.
- **Matched to a notice:** exact logic in `match.py`. Same ticker; a HOSE headline announcing a future
  insider or related-party trade (results, rights, bonds, funds, treasury stock and violations excluded);
  the insider's name (accents and legal-form words removed) appears in the title or summary; published
  between 45 days before and 10 days after the planned start. Latest one not after start + 1 day, else the
  earliest after it. Unmatched purchases are dropped and counted.
- **Stocks:** three-character HOSE share codes. All came from HOSE's own feed, so they were HOSE issuers then,
  including ones delisted since.

## 3. Trade

- **Publication time** `T` = `postedDate` (Vietnam time). If it is missing or exactly 00:00, the time is
  unknown and counts as after the close.
- **Entry day** `E` = `T`'s date if `T` is a trading day and before 09:00 (time known); otherwise the next
  trading day after `T`'s date. A notice posted during the session is bought at the next day's open.
- **Entry price:** open of `E`. Trading days are VN-Index days.
- **Not filled (dropped, counted, never chased):**
  - the stock has no trade on `E`;
  - the open is at or within 0.5 point of the daily ceiling: raw open / raw reference - 1 >= 6.5%
    (4.5% before 2013-01-15, when the band was 5%).
- **Exit:** close of the 20th trading day counting `E` as day 1 (`E+19`). If the stock did not trade that day,
  or closed at the floor (VCI adjusted close / previous close - 1 <= -6.5%, or -4.5% before 2013-01-15), sell at the close of the first later day with a trade
  that did not close at the floor. If it never trades again, use the last traded close and count it;
  sensitivity: that trade at -100%.
- **T+2:** shares bought at the open of `E` can be sold from the afternoon of `E+2`, so a 20-day hold is
  never constrained. No sale proceeds are assumed reusable; position sizing is per trade.
- **10-day variant** (`E+9`): robustness only.
- **Repeat notices:** one open position per ticker. A new notice whose entry day is on or before the previous
  position's scheduled exit day is ignored (counted). Unfilled or filtered notices open no position.

## 4. Filters (all known before entry)

- **Liquidity floor:** median daily matched value over the 20 trading days before `E` (days without a trade
  count as zero) of at least **VND 1 billion**.
- Traded on at least 15 of those 20 days.
- **Missing prices:** if VCI has no bar on `E`, or CafeF has no row for `E` or fewer than 15 rows in the
  prior window, the event is dropped and counted. Nothing is filled in or interpolated.

## 5. Returns

- Gross stock return = VCI close(exit) / VCI open(E) - 1 (back-adjusted).
- Benchmark = VN-Index close(exit) / VN-Index open(E) - 1.
- Net excess = gross - benchmark - **40 bp** round trip (also 20 and 60, reported).
- **Known bias in the strategy's favour:** adjusted stock prices include dividends; the VN-Index does not.
  Sensitivity: subtract 2% a year (0.16% per 20 days).

## 6. Inference and verdict

- **Primary t-statistic:** mean net excess per trade, standard error clustered by calendar month of `E`
  (CR1). Month clusters absorb overlapping holdings and same-day bunching.
- **Secondary (reported, not a gate):** calendar-time portfolio, equal weight across open positions, daily
  excess return, Newey-West with 20 lags.
- **Halves:** split the filled trades, sorted by entry date, into two equal counts.
- **Gap:** excess return from the close of the last session before `E` to the open of `E`
  (stock minus index). This part cannot be bought.

**KILL unless all of:**
1. mean net excess (40 bp) > 0 with primary t >= 2.0;
2. mean net excess > 0 in each half;
3. the gain is not mainly the gap: mean net excess > 0 **and** mean post-entry gross excess is at least one
   third of (mean gap + mean post-entry gross excess). If the mean gap is zero or negative this holds
   whenever the post-entry mean is positive.

Fewer than 300 filled, filtered trades: **stop, no verdict**.

One primary test, so no multiple-comparison correction applies to the gate. Everything else is robustness,
cannot rescue a fail, and is logged in `results/variants.csv`.

## 7. Robustness (fixed list)

10-day hold; 20 and 60 bp; dividend drag; delisted-at -100%; size (terciles of the liquidity measure, as no
point-in-time market capitalisation is used); insider type (insider, related person, organisation); year;
liquidity floor VND 0.5bn and 5bn; no one-position-per-ticker rule; dropping trades with a daily move beyond
the price band (possible unadjusted corporate action); random-date placebo (500 draws: each trade's ticker,
a random entry day in the same calendar year, same filters and costs).

## 8. Amendments

All dated 2026-12-29, after the data check and **before any stock or index return was computed**.

1. **HOSE timestamps.** `postedDate`/`publishFrom` hold Vietnam clock time encoded as if it were UTC: read
   them as UTC, with no +7h. Evidence: daily bulletins for day D decode to 16:00-17:00 on D; the
   attachment table holds 10:49 UTC (17:49 VN) for a notice the news table encodes as 17:49 UTC; decoded
   this way every year 2008-2026 falls in office hours. (CafeF timestamps are true epochs.)
2. **Ceiling test.** CafeF's `GiaThamChieu` is the previous close, not the exchange reference price, on
   ex-dividend days. Use VCI adjusted open / previous traded adjusted close - 1 instead (same thresholds).
3. **Dividends.** VCI back-adjusts for cash dividends (its adjustment steps match HOSE record-date notices
   for DPM and BMP in 2019), so the known bias in section 5 applies as written.
4. **Exclusion bug.** `match.py` used the pattern `huy` for cancellations, which also dropped every notice of
   anyone named Huy or Huỳnh. Now `huy bo|huy giao dich|huy dang ky`.
5. **Later listings.** CafeF records were re-pulled for every ticker in the HOSE feed to 2026-12 (633).
6. **Benchmark opens.** The VN-Index open equals the previous close on 53% of days in 2021 (under 8% in
   other years). The gate is unchanged; added robustness variant: index return from the close before `E`.
7. **Placebo liquidity.** CafeF value is fetched only around events, so on random days value is approximated
   by adjusted close / adjustment factor x volume (factor from the nearest CafeF row). Placebo only.
8. **Incomplete windows.** A trade whose `E+19` is after the last data date (2026-12-29) is not taken.
9. **Share subscriptions.** The hand check of 20 random notices found 4 that are ESOP or rights-issue
   subscriptions, not market purchases. CafeF does not mark them reliably, so the main test keeps them, as
   registered. Added robustness variant "likely market purchases only": drop records whose `TransactionNote`
   mentions esop, quyền mua, phát hành or ưu đãi, or whose planned window is under 10 days.
10. **Liquidity download truncated (made AFTER the first result).** CafeF's price history returns only the
    newest ~249 rows of a query, with no error. `fetch_value.py` had merged nearby notices into windows of up
    to 5 years, so older rows were lost for 5 tickers (450 matched events; a sixth, re-pulled, has no rows), which were then dropped as
    "missing value data" or filtered on partial windows. Windows are now at most 300 days and six tickers
    are re-downloaded. No rule, filter or threshold changes. The first run (commit d2dc92d: KILL, 2,454
    trades, +0.17%, t 0.44) stays on record. Also found then: VCI's VN-Index series lacks 13 trading days
    in 2008-2009; the trading calendar skips them (disclosed, not changed).

## Appendix: exact inputs and matching (so the result can be rebuilt from this file)

All under `data/`.

- `hose/YYYY-MM.json`: `{"rows": [{id, title, summary (HTML), postedDate, publishFrom, ...}]}`; epoch
  seconds, see amendment 1. Ticker = three characters before `:` at the start of the title
  (`^\s*([A-Z][A-Z0-9]{2})\s*:`). Publication time = `postedDate`, else `publishFrom` (time unknown).
- `cafef/SYM.json`: `{"Data": [{TransactionMan, PlanBuyVolume, PlanSellVolume, PlanBeginDate,
  RelatedMan, RelatedManPosition, ...}]}`; dates are `/Date(ms)/`, true epochs, Vietnam time.
- `prices/SYM.csv`, `prices/VNINDEX.csv`: `date,open,high,low,close,volume`. VN-Index dates are the trading
  calendar. A stock "has a trade" when volume, open and close are positive.
- `value/SYM.json`: list of CafeF rows; `Ngay` (dd/mm/yyyy), `GiaTriKhopLenh` (matched value, VND bn).

Text folding: lower-case, `đ`->`d`, strip accents, non-alphanumerics to single spaces. `core(text)` = folded
text with these words removed: cong ty, tnhh, trach nhiem huu han, co phan, ctcp, cty, mtv, mot thanh vien,
tap doan, quy dau tu, limited, ltd, co, inc, pte, jsc, plc, company, fund, cp.

A HOSE row is a candidate notice if its folded title contains `giao dich`, matches none of: ket qua,
bao cao, quyen mua, trai phieu, chung chi quy, co phieu quy, nhac nho, co dong lon, thay doi,
khong cong bo, khong cbtt, dinh chinh, huy bo, huy giao dich, huy dang ky, xu phat, vi pham, giai trinh,
chuyen nhuong quyen; and folded title+summary matches: noi bo, lien quan, cdnb, sang lap, chu tich,
tong giam doc, or thanh vien hdqt.

Matching: process tickers alphabetically and each ticker's purchases by planned start. `key` =
core(TransactionMan), at least 5 characters, must appear as whole words in core(title + summary).
Candidates: publication date - planned start date in [-45, +10] days, not already used by the same key.
Pick the latest publication among those with lag <= 1, else the earliest of the rest.

Insider type: organisation if the folded name matches cong ty|ctcp|tnhh|quy dau tu|^quy |fund|limited|ltd|
pte|tap doan|ngan hang|cong doan|bank|holding|capital; else related person if RelatedMan or
RelatedManPosition is filled; else insider.

One-position rule: process events by publication time, then ticker, then name. A position blocks its ticker
through entry day index + 19. Calendar-time portfolio: first day close/open, later days close/previous close
(last close carried if no trade), minus the index return over the same interval, cost on the entry day.
Placebo days must pass every section 3-4 filter. "Band" for the beyond-band variant: threshold + 1 point.
