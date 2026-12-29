# Buying HOSE stocks after insider purchase notices

## Verdict: KILL

Buying at the first open after the notice and holding 20 trading days did not beat the VN-Index after costs by
a measurable amount. No notice script, paper-trading log or trading plan was built.

| Main test (40 bp round trip) | Result |
|---|---|
| Trades, Jan 2008 to Dec 2026 | 2,464 |
| Mean net excess per trade | +0.17% (95% CI -0.60% to +0.93%) |
| t, clustered by month | 0.43 |
| Median; share above zero | -0.59%; 47% |
| First half; second half (split 2020-03-26) | -0.49%; +0.82% |
| Gap before entry; gross excess after entry | +0.24%; +0.57% |
| Calendar-time portfolio, per 20 days | -0.23% (t = -0.53) |

| Condition for passing | Met? |
|---|---|
| Mean above 0 with t at least 2 | No |
| Positive in both halves | No |
| Gain not mainly the gap | Yes |

The interval includes zero and some gain worth having. This is "not shown to work", not "shown to be zero".

## The first run had a data bug
CafeF returns only the newest ~249 rows of a price query, with no error. My download asked for windows up to
5 years long and lost rows for 5 tickers (450 matched events). I found this **after** the first result, fixed
the download only, and logged it as Amendment 10 before re-running.

| | Trades | Mean | t | Verdict |
|---|---|---|---|---|
| First run (`results/run1_*`) | 2,454 | +0.17% | 0.44 | KILL |
| Repaired data (`results/`) | 2,464 | +0.17% | 0.43 | KILL |

## Checks
- **Independent rebuild:** a separate agent wrote `rebuild_independent.py` from RULES.md alone: 2,466 trades,
  +0.16%, t = 0.40, KILL. On the first-run data the two trade lists differed by 2 trades and one exit date.
  I traced these to days missing from the VN-Index series; The repaired lists differ in the same three places.
- **Hand check:** 20 random matched notices. 18 had the HOSE PDF; all 18 were purchases with matching quantity
  and window, and none was published before its document date. 2 old notices had no attachment.
  4 of the 18 were ESOP or rights subscriptions, not market purchases.

## Robustness (cannot rescue the fail)
All variants are in `results/variants.csv`.

- 10-day hold: mean -0.00%, t = -0.01.
- Cost 20 bp: +0.37%, t = 0.94. Cost 60 bp: -0.03%, t = -0.09.
- Dividend drag of 2% a year: +0.01%.
- "Likely market purchases only": +0.20%, t = 0.50.
- Size (liquidity terciles): small +0.69% (t = 1.37), mid +0.03%, large -0.22%. None reaches t = 2.
- Random-date placebo: the mean on random days for the same tickers and years was -0.26%; the actual mean beat
  96% of 500 draws. Buying after a notice may be better than buying those stocks at random, but not enough to
  beat the index after costs. Random-day liquidity is approximated.
- Some single years have t above 2 (2009, 2021, 2023). With 19 years tried, that is not evidence of a rule.

## What I could not verify, and remaining bias
- **Unmatched purchases:** 5,826 of 13,695 CafeF plans (43%) had no HOSE notice I could match. 2010 matched
  only 14%. The effect on the result is unknown.
- **Survivorship:** 279 matched events (145 in tickers with no VCI history, 134 before a ticker's first bar)
  across 55 tickers could not be priced. At the usual fill rate that is about 90 trades. They would have had to
  average about +18% excess to lift t to 2, holding the standard error fixed.
- **More missing data:** 173 events were dropped as "missing value data". 99 of them are in 10 tickers for
  which CafeF returns no rows at all.
- **"Stuck at -100%" tests nothing:** no filled trade was left unsellable. Failed firms may be among the names
  with no price history.
- **VN-Index series:** 13 trading days are missing in 2008-2009.
- **Dividends:** stock prices include them and the VN-Index does not. This favours the strategy.
- **Trade terms:** CafeF's planned volumes and dates could have been revised after publication. I cannot tell.
- **Publication times:** taken from HOSE's feed. For 18 notices I checked that publication is not before the
  document date. The clock time, which can decide the entry day, is not independently verified.
- **Terms of use:** I did not read those of HOSE, CafeF or VCI. Requests were spaced 1 to 10 seconds apart.
  VNDirect was not used because its robots.txt disallows this kind of client.
- **Literature:** I did not read Lefebvre 2023 or Vu 2026 in full and did not reproduce their figures.

## Reproduce
Needs pandas, numpy, requests, and SciPy (used by pandas interpolation). Downloaded data is not in the repository.

```
python3 fetch_hose_news.py && python3 fetch_cafef.py && python3 fetch_prices.py
python3 match.py && python3 fetch_value.py
python3 backtest.py
```

Vendors revise history, so a fresh download may not give the same digits.
