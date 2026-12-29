# Limit-up exit framework: **PASS as a way to sell, no evidence as a reason to sell**

Rules and pass marks were committed before any result: [RULES.md](RULES.md). Paper only.

- **M1 (when you sell): PASS.** If you sell because of a ceiling close, the next morning beat that close.
- **M2 (is a ceiling a reason to sell): no evidence either way.** Selling next morning did not beat simply holding
  to the normal monthly rebalance. Use the framework only for a sale you have already decided on.
- Selling **at** the ceiling close was the worst of the three.

## Main numbers (VND 50m, 5 names, 2011-01 to 2026-11, 1,000 random portfolios of liquid HOSE stocks)

| per year, average portfolio | A: sell at ceiling close | B: sell next morning | C: ignore the ceiling |
|---|---|---|---|
| Gain, topped up to 50m monthly | -VND 1.13m (-2.3%) | **+VND 1.76m (+3.5%)** | +VND 1.61m (+3.2%) |
| 5th to 95th percentile | -3.5m to +1.1m | -0.7m to +4.1m | -1.2m to +4.3m |
| Compounded instead (median portfolio) | -4.6% | **+1.0%** | -0.2% |
| Worst fall from a peak, compounded (median) | 65% | 56% | 61% |

- About **17 triggers a year** per portfolio.
- B over A: **+VND 2.89m a year** (5th to 95th: 2.50m to 3.28m), ahead in 100% of portfolios.
- B over C: +VND 0.15m a year (-1.41m to +1.87m), ahead in 54%.
- 40m: +VND 1.36m a year for B (+3.4%), -0.83m for A, +1.25m for C.

**The framework does not make stock holding safe or very profitable.** These portfolios are random picks with a
full turnover every month, and they fell by more than half at their worst.

"Topped up" means 50m is put in every month even after losses, so it assumes new money. The compounded rows were
added after review and carry no pass mark.

## Per trigger (difference in the position's return)

| | all | daily prices, 2011 to Aug 2023 | minute bars, Sep 2023 on |
|---|---|---|---|
| B minus A | +202 bp (t 22) | +205 bp | +192 bp |
| B minus A, extra 10 bp on the sale | +192 bp | +195 bp | +182 bp |
| B minus C | -41 bp (t -0.55) | -57 bp | +5 bp |

B minus A: before KRX +198 bp, from KRX +225 bp; every year 2011-2026 positive (+128 to +271 bp).
B minus C net of the market's move: +26 bp (t 0.5). Full tables: [events_stats.csv](events_stats.csv),
[portfolio_summary.csv](portfolio_summary.csv), [portfolio_by_year.csv](portfolio_by_year.csv),
[variants.csv](variants.csv), [compounded.csv](compounded.csv), [capital_40m.csv](capital_40m.csv).

![equity](chart_equity.png)
![by year](chart_by_year.png)

## Fills

Each position is about VND 10m. In the minute period the opening bar alone took the whole order in 98% of sales
(92% with all 50m in one name). Using the minute low for later pieces, or assuming the auction is 70% of the bar,
moves B minus A by under 1 bp. None of this proves a real order fills.

## Checks

- **Independent rebuild** from the rules alone: M1 PASS, M2 no evidence. Its first minute-period figure was 50 bp
  higher because it did not filter minute files by date (they also hold the previous session). With that one line
  fixed it gave B-A +201.4 bp and B-C -42.1 bp, against +201.6 and -41.2 here.
- **Attack:** found no look-ahead or arm bias that changes a verdict. It did find the top-up assumption above and
  faults in the daily tool (it could read a half-finished day as the close), now fixed.

## Limits

- A is assumed to fill at the ceiling close.
- Dividends are reinvested untaxed, stock dividends are sellable at once and rights need no cash (9.5% of
  positions cross an ex-date).
- Month-end sales and all arm C sales use the daily open, not paced minute fills.
- 7 of 190 months (2011-12) had fewer than 5 eligible stocks, as few as 2; the empty slots earn nothing.
- 24 HOSE-delisted codes have no VCI prices ([VALIDATION.md](../VALIDATION.md), Q7).
- B and C are compared over unequal exposure: C stays in the market longer.
- History has all been seen. There is no out-of-sample test yet.
- 299 HNX stocks moved to HOSE on 2026-12-28 (press report). The tool gives no instruction for a stock without
  about three weeks of HOSE history; beyond that, they are untested.

## Reproduce

`python3 src/limitup_framework.py` (needs the snapshot from `limitup_fetch.py`, `limitup_minute.py`).
