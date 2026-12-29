# VN30 futures expiry-day settlement test: **KILL**

Fading the index's 14:15 to 14:45 move on expiry day, from the closing auction to 11:30 next session, **lost 24.1 bp per trade
after a 3.3 bp cost** (t = -1.65, 53 expiries). Four of the five conditions fail. The rules were fixed before any return was
computed (`RULES.md`). No paper-trading script was built.

## Settlement rule
Final settlement = simple average of VN30 over the last 30 minutes, closing auction included, dropping the 3 highest and 3
lowest continuous-session values. Effective 1 June 2022, first used on 16 June 2022
([VSDC notice](https://vsdc.vn/vi/ad/150824)); the [HNX contract template](https://hnx.vn/vi-vn/huong-dan/chi-tiet-thu-tuc-36-65.html)
still carried the same text on 2026-12-29. Two expiries moved off Thursday for holidays: 2024-04-17 and 2026-02-13.

## Main test (2022-06-16 to 2026-10-15)

| Condition | Result | Met |
|---|---|---|
| Mean net return > 0 | -24.14 bp (block-bootstrap 95% interval -50.1 to +7.6) | **no** |
| Newey-West t >= 2.0 | -1.65 (plain t -1.53) | **no** |
| Both halves > 0 | -26.4 bp (n 26) and -21.9 bp (n 27) | **no** |
| Beats non-expiry Thursdays | -24.1 against -4.9 bp (n 168); difference -19.3, Welch t -1.13 | **no** |
| At least 40 expiries | 53 | yes |

The expiry mean sits at the 1.9th percentile of 10,000 random draws of non-expiry Thursdays.

![Trades](chart_trades.png)

## The 14:15 to 14:45 index move

| | Expiry days (53) | Other Thursdays (169) | Difference | Welch t |
|---|---|---|---|---|
| Signed move, bp | +10.8 | -2.8 | +13.6 | 1.90 |
| Size of move, bp | 35.3 | 34.8 | +0.5 | 0.10 |
| Share of up moves | 64% | 52% | +13 points | 1.65 |

The map's bar was a 15 bp gap. The signed gap is below it and not significant at the 2.0 bar. Expiry-day moves are **not
larger** than on other Thursdays.

## Robustness (fixed in advance; none can change the verdict)

| Variant | n | Mean net bp | NW t |
|---|---|---|---|
| Cost 2.3 bp | 53 | -23.14 | -1.58 |
| Cost 5.3 bp | 53 | -26.14 | -1.78 |
| Exit next open | 53 | -9.23 | -1.55 |
| Exit next close | 53 | -19.26 | -0.89 |
| Executable signal (move to 14:30) | 53 | +10.10 | 0.70 |
| Control, executable signal | 170 | +2.13 | 0.40 |
| Control in the literal second month | 159 | -11.40 | -1.92 |

![Robustness](chart_robustness.png)

By year (mean net bp, n): 2022 -46.8 (7), 2023 -25.1 (12), 2024 -25.9 (12), 2025 +22.7 (12), 2026 -61.2 (10).

## The briefed signal is not tradable as written
The 14:45 index print comes out of the same closing auction where the entry has to fill. The executable variant ends the
signal at 14:30. It flips the mean from -24.1 to +10.1 bp (t 0.70), and the trade direction differs on about 28% of
expiries. So the large negative number depends on auction information, and **it is not evidence that the reverse trade
works**. The reverse trade was not tested.

## Independent rebuild
A separate agent rebuilt the test from `RULES.md` and the data alone. Main trades, mean, t, halves and verdict match. It
started the control Thursdays on 2022-06-16 (n 166, mean -4.31 bp); this code starts them on 2022-06-01 (n 168, -4.87 bp).
The rules leave that open and the verdict is the same. It confirmed the look-ahead described above and found no other.

## Data and limits
- DNSE 1-minute bars for VN30 and both futures months, 5-minute where a day has no 1-minute bar; capped at 2026-11-17.
  VCI 1-minute index closes agree within 0.5 bp on 99.6% of common bars.
- The 14:45 index bar differs from VCI and VNDirect daily closes by about 31 to 35 bp on 2022-11-03 and 2022-11-10, both
  non-expiry Thursdays. Not edited.
- Five control Thursdays lack index bars and are skipped. No expiry is skipped.
- **Low power:** 53 trades with a 115 bp standard deviation; only an effect of roughly 45 bp a trade would be detected
  reliably (80% power).
- Fills are assumed at the auction price and the last morning print. One market, unofficial price feeds.

## Reproduce

```
python3 src/fetch_intraday_lastday.py   # futures
python3 src/fetch_intraday_expiry.py    # index
python3 src/expiry_day.py               # needs matplotlib
```
