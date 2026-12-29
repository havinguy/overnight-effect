# Limit-up exit rule: pre-registration

Committed before any forward return was computed. Do not edit after results; record deviations in REPORT.md.

**Question.** A held HOSE stock closes at its daily ceiling. Sell at that close (A), or hold and sell at the
next open (B)? Test the extra return of B over A, less the market move. Exit rule only; no new buying.

## Data

- VCI `price-history` (iq.vietcap.com.vn), raw fields: referencePrice (`ref`), ceilingPrice, floorPrice,
  openPrice, highestPrice, closePrice, totalMatchVolume, totalMatchValue, marketCap. No adjusted price is used.
- Universe: every 3-letter STOCK symbol in VCI's symbol list (all boards, DELISTED included) plus every code in
  HOSE's own delisting list (api.hsx.vn). Snapshot `data/snapshots/limitup_20261229/` (gitignored, SHA-256 manifest).
- Market calendar: VNINDEX dates (VCI chart endpoint).
- Window: entry date t from 2011-01-01; no price after 2026-11-17 (frozen DATA_CAP) is used.

## Exchange and ceiling

A stock-day is **HOSE** when the reported ceiling equals the HOSE formula:
`floor_to_tick(ref * (1 + band))`.

| Dates | band | tick (by resulting price, VND) |
|---|---|---|
| to 2013-01-14 | 5% | <50,000: 100; 50,000 to <100,000: 500; >=100,000: 1,000 |
| 2013-01-15 to 2016-09-11 | 7% | same as above |
| from 2016-09-12 | 7% | <10,000: 10; 10,000 to <50,000: 50; >=50,000: 100 |

The tick is chosen by the unrounded value `ref*(1+band)`. This identifies the exchange date by date. Days with
other bands (first listing day, resumption at +/-20%, HNX, UPCOM) do not qualify.

## Event (day t)

All of: HOSE on t; volume > 0; close == ceiling; and the liquidity floor: **median matched value over the
stock's previous 20 rows (t excluded) >= VND 1,000,000,000**, with at least 20 previous rows.

## Fills

- **A:** sold at the close of t, at the ceiling. Assumed fillable: the queue at the ceiling is on the buy side.
- **B:** sold at the open of the first later session s on which the stock trades (volume > 0, open > 0).
  - **Locked at the floor** (high <= floor on s): no sale; move to the next traded session.
  - Open at the floor but high above it: sold at the open (the floor price).
  - No trade on the next session (halt, suspension, missing row): wait for the next traded session.
  - No trade ever again and the stock's last row is before 2026-11-01: return = -100%.
  - No trade by 2026-11-17 for a stock with rows after 2026-11-01: censored, dropped, counted.

## Return and corporate actions

The exchange's reference price is already adjusted on ex-dividend and rights dates, so

`H = prod_{t<u<s, volume>0} (close_u / ref_u) * (open_s / ref_s) - 1`

If s is not the next session and s has moved off HOSE (band `ceiling/ref - 1` above 8% and not a HOSE day),
`H = open_s / close_t - 1`.

## Market move

Primary: market-cap-weighted mean of `open_s/ref_s - 1` over all stocks that are HOSE on s, with volume > 0 and
open > 0, weighted by market cap on the previous row. For s more than one session after t, compound with the
VNINDEX close-to-close move from t to s-1. Reason for not using the VNINDEX open: it repeats the prior close on
53% of days in 2021 (a data defect seen before computing returns). The VNINDEX open version is reported as a check.

## Costs

Both A and B sell once: commission 0.15% + sales tax 0.10% = 0.25% of proceeds. Per event:

`x = (1 - 0.0025) * H - m`

## Pass bar (all four)

Mean of x over events, standard error clustered by entry date t (CR1).

1. mean > 0
2. t >= 2.0
3. mean > 0 in both halves: t <= 2018-12-31 and t >= 2019-01-01
4. mean - 0.0010 > 0 (extra 10 bp for the wider spread at the open)

Otherwise **KILL**. No tuning, no subset rescue.

## Robustness (reported, cannot change a KILL)

1. By calendar year.
2. Size: market-cap terciles of events, cut within each calendar year.
3. First vs repeated limit-up day (repeated = also closed at the ceiling on the previous session).
4. 20 bp extra cost.
5. Next **close** instead of next open (same waiting and floor-lock rules; market move = VNINDEX close to close).
6. Placebo: ordinary up days (HOSE, ref < close < ceiling, same liquidity floor), same fills and costs.
7. Ex-dates removed (`|ref_s / close_{s-1} - 1| > 0.1%`).
8. VNINDEX open as the market move.
9. No market adjustment.
10. Equal weight per date instead of per event.

## Amendment 1 (2026-12-29, before any return was computed)

Data check: VCI's `referencePrice` often keeps the old close on ex-dividend and rights dates, while
`ceilingPrice` and `floorPrice` are adjusted (example: BMC 2012-04-19, ref 72,000, ceiling 48,300, floor 43,700).
It can also lag after odd-lot-only days. So, everywhere above, **`ref` means the exchange reference derived
from ceiling and floor**:

- HOSE on a row: there is a reference R with `floor_to_tick(R*(1+band)) == ceiling` and
  `ceil_to_tick(R*(1-band)) == floor`. R is the VCI field if it fits, else the fitting tick nearest
  `(ceiling+floor)/2`. This replaces the ceiling-only formula in "Exchange and ceiling".
- Not HOSE: R is the VCI field, or `(ceiling+floor)/2` if they differ by more than 0.5%.
- If a traded row's open or close lies outside its own floor/ceiling, the limits are corrupt (mostly
  2021-04-12): the row is not HOSE (no event, not in the basket) and R is the VCI field.
- A date where more than 5% of traded rows break their limits is corrupt for every stock.
