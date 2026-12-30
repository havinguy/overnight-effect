# Short VN30F in the first session after a weekend: rules

Written and pushed before any VN30F return for this idea was computed. Nothing here changes after results. No tuning after a fail.

## Where the idea came from (this sample is not fresh)
The idea comes from the repo's post-hoc finding that the VN-Index falls about 22 bp open to close in the session after a weekend (C30, C31). VN30F trades over the same dates on largely the same stocks, so this is a re-test on overlapping data, not an independent one. A PASS is weak evidence. Published studies of the Monday effect disagree.

Seen before writing: claims C4, C5, C17, C18, C30, C31, the futures-open audits (which include Monday **overnight** numbers), and a weekly VN30F basis backtest. No VN30F open-to-close return by weekday was looked at.

## Data
- VN30F only, front month (VN30F1M): `results/level_c_equity_curves.csv` (open, close) plus the 14 rows in `results/futures_roll_gap_inserted_rows.csv`. Nothing after 2026-11-17.
- **Unreliable early opens.** The repo calls opens before 2022-06-20 unverifiable, found mismatches from 2022-07-11 to 2022-11-02, and treats opens from 2022-11-03 as verified. So the **deciding sample is sessions from 2022-11-03 to 2026-11-17**. Earlier years are shown separately and decide nothing.

## Trade
- **Session d (main set):** d is a Monday, the previous session in the data is the Friday three calendar days earlier.
- **Entry:** sell one front-month contract in the opening auction; price = open of d's daily bar.
- **Exit:** buy it back in the closing auction the same day; price = close of d's daily bar. No overnight position.
- **Gross return:** (open - close) / open.
- **Contract:** the front month on d, including the expiring contract if d is an expiry day.
- **Holidays:** a week's first session after a longer break (4 or more calendar days since the previous session) is **not** in the main set; it is reported apart. A session after a midweek holiday is not a weekend session.
- **Missing data:** no open or close, no trade. No other filters, stops or size changes.
- The signal is the calendar, known before the opening auction.

## Costs, per round trip
- **Main: 3.2 bp flat** (no commission at VPBankS; exchange fee 2,700 and clearing 2,550 VND a contract a side; income tax; one 0.1-point tick of slippage a side).
- Also 0, 3.3 (DNSE) and 5.3 bp flat.
- Also reported: the same items priced on each trade. Per side: 5,250 / (100,000 x price) + 0.1% x 17% / 2 + 0.1 / price. This is about 3.2 bp at 2,000 points and higher at lower index levels.
- The margin-holding fee (taken as VND 100,000 a month) is reported separately, not in bp.

## Pass marks (deciding sample, main set)
KILL unless **all** hold:
1. Mean net return at 3.2 bp is above zero with t of at least 2.
2. Mean net at 3.2 bp is positive in both halves (trades split by count; the first half is the first n//2).
3. Mean net at 5.3 bp is above zero.
4. At least 100 trades.

t is Newey-West with 4 lags on the trade series, no small-sample correction.

## Reported, not deciding
- By year. Full history from 2017-08, and the period before 2022-11-03.
- The same short, open to close, on Tuesday, Wednesday, Thursday and Friday sessions that follow the previous day; and weekend minus those, with its t.
- Long-gap sessions.
- One contract on VND 50 million from 2022-11-03: VND profit and loss at 3.2 bp, drawdown, worst trade, with and without the monthly margin fee, and any trade where equity was below 17% of contract value.
- A price check of the repo's open and close against VNDirect.

## After a PASS only
A signal script and a paper-trading plan. No broker connection and no orders.
