# Insider-purchase study: ended before any result

**Ended by the owner on 2026-12-29, during the Step 1 data check. There is no verdict.**
No stock or index return was computed, so the idea is neither supported nor rejected.

`RULES.md` was committed before the stop and was never run. Nothing was tested, hand-checked or rebuilt,
and no paper-trading kit exists.

## What each source gave

| Source | Gave | Did not give |
|---|---|---|
| HOSE news feed, `api.hsx.vn/n/api/v1/1/news` | Headlines with publication timestamps from 2008, including companies since delisted | Buy/sell, volume or window: the text stops at "as follows:" |
| HOSE attachments, `api.hsx.vn/m/api/v1/1/mediafiles/1/{newsId}`, files on `staticfile.hsx.vn` | The original notice as a PDF | The one opened had no text layer (a scan) |
| CafeF `GDCoDong` | Per ticker: insider, role, planned buy/sell volume and window, executed volume; covers delisted FLC, ROS | A usable publication date |
| CafeF `PriceHistory` | Raw open/close, reference price, matched value, adjusted close | More than 30 rows per request |
| VCI chart endpoint | Back-adjusted daily OHLC in VND, raw volume; history for delisted FLC, ROS, HAI, AMD | Traded value for old dates |
| VNDirect | Not used: its `robots.txt` disallows Claude's crawlers | |

## How far the downloads got

| Download | Reached |
|---|---|
| HOSE, final pass (with summary text) | 2008-01 to 2022-06 (174 months), 233,157 items read, 54,235 transaction headlines kept |
| HOSE, first pass (no summary text) | 2008-01 to 2020-05 (149 months), 40,047 kept |
| CafeF insider records | 379 tickers, 31,098 records, **9,076 planned purchases** (117 lack a start date) |
| VCI prices | 217 of 353 files (VN-Index plus tickers with a purchase) |
| CafeF price windows | not started |
| HOSE-to-CafeF matching (`match.py`) | written, never run |

The 379 CafeF tickers came from HOSE headlines up to about 2020, so later listings are missing.

9,076 is a count **before** matching to HOSE, price coverage and the liquidity floor. Whether at least 300
usable purchases survive was never established, although the raw count suggests it is likely.

The downloaded data (about 145 MB) sat only in the temporary cloud container and was never committed.
A reopened study has to download it again.

## Data problems found

1. **CafeF's `PublishedDate` is unreliable:** it is later than the planned start date in 3,433 of 8,959
   purchases. Do not time trades from it.
2. **HOSE timestamps before about 2020 cluster at 21:00-00:00,** which looks like a 7-hour double offset.
   Not confirmed. Using them as stamped should delay entry rather than leak future information, but that
   was not checked against the PDFs. A stamp of exactly 00:00 should be treated as unknown time.
3. **Many older HOSE headlines omit the insider's name;** the summary text is needed for matching.
4. **`src/fetch_vci_direct.py` rounds stock prices to 0.01 thousand VND.** Back-adjusted old prices can be
   below 1.0 (HPG, 2012), where that is about 0.5% error. This study read the unrounded values. Whether it
   matters for the repo's other stock results was not examined.
5. **VCI's adjustment for cash dividends was not verified.**
6. HOSE's website limits its own news search to 5 years, though the API answered older dates. The API needs
   the `type` header that the public web page sends. HOSE's terms of use were not read.
7. CafeF's terms of use were not read either; only its `robots.txt` (allows all).

## If it were reopened

1. Re-download: `fetch_hose_news.py`, then `fetch_cafef.py`.
2. Run `match.py`; check the match rate, lag distribution and the count of usable purchases. Stop if under 300.
3. Run `fetch_prices.py` and `fetch_value.py`; verify dividend adjustment.
4. Write the backtest to `RULES.md` (not written yet). Any rule change goes under its Amendments, dated.
5. Hand-check 20 notices against the HOSE PDFs, including the older timestamps.
6. Have a separate agent rebuild the result from `RULES.md` alone.

The published papers on this effect were not read in full or verified during this work.
