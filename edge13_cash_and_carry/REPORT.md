# Edge 13: cash-and-carry when VN30F is rich. **KILL**

Shorting a rich VN30F1M against E1VFVN30 **lost 22.8 bp a trade** after costs (t **-1.23**), over 52 trades,
2017-09 to 2026-11. All four pass tests failed.

| Pass test | Needed | Result (bp per trade) |
|---|---|---|
| Mean net, t-stat | > 0, t >= 2 | -22.8, t -1.23 |
| Both halves | both > 0 | -9.4 and -36.2 |
| Stress cost | > 0 | -50.6 |
| Without the best 3 trades | > 0 | -44.1 |

42% of trades made money. Worst trade -380 bp. Sum over the sample: -11.9% of one leg.

## Why (average per trade, bp)
- **The premium is mostly gone before you can trade it:** 72 at the signal close, 26 at the next close.
- Futures leg -21.8, ETF leg +26.6, costs 27.6. The two legs together make only about 5 before costs.
- **The ETF is a loose stand-in.** Over the same dates the VN30 index moved +57.9 against the ETF's +26.6.

## Information only
| Case | Trades | Mean bp | t |
|---|---|---|---|
| Trigger 0.25% | 70 | -32.2 | -2.03 |
| Trigger 0.75% (under 30: no verdict) | 24 | +35.9 | 1.12 |
| VN30 index instead of the ETF (cannot be bought) | 52 | +8.5 | 0.75 |
| Futures leg at the VN30 close | 52 | -33.1 | -1.76 |
| Against 5% a year on 1.2 x leg | 52 | -58.1 | -3.15 |

| Year | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| Trades | 3 | 10 | 6 | 7 | 7 | 3 | 1 | 7 | 3 | 5 |
| Mean bp | +198 | -49 | +8 | -56 | -84 | -47 | -30 | +16 | -12 | -52 |

## Capital
One contract at 1,837 points is VND 184 million. ETF in full plus 20% margin is about **VND 220 million**,
four to five times a 40-50 million account. The trade is out of reach at that size even if it had passed.

## What is questionable
- **Thin, noisy ETF.** Nine trades have an ETF-to-index gap over 100 bp. Dropping every trade that touches an odd
  date leaves 34 trades at -2.2 bp (t -0.12). That filter is after the fact; it still fails.
- **After the fact, not a test:** entering at the signal close would give +26.2 bp (t 1.72, stress -1.6). It still
  fails, and you cannot act on a close and also trade at it.
- **Exit prices** are closes. The futures really settles on an average of the index, not its own last trade.
- **Seen before the rules:** this repo's basis results and edge 3, so the 0.40% trigger is not blind to the data.
- Margin rate (20%) and the 5% hurdle are assumptions. VNDirect's ETF history could not be checked for revisions.

## Checks
Rules were pushed before any return (c695072). A second agent rebuilt the test from RULES.md alone and got the same
52 trades and figures. It re-ran each signal and entry with later data cut off: no differences. The expiry calendar
is taken as known in advance, and 2020-05-21 is treated as bad with hindsight (no trade is affected).

Files: `carry13.py` (`--fetch` to download), `RULES.md`, `out/tables.md`, `out/cases.csv`, `out/trades.csv`.
