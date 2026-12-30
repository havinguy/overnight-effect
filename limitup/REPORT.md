# Limit-up exit rule on HOSE: **PASS**

**Rule.** If a stock you already hold closes at its daily ceiling and you want out, do not sell at that close.
Sell at the next open. **Read [VALIDATION.md](VALIDATION.md) before relying on this: the fill at the open is not established.** Paper only; rules fixed in [RULES.md](RULES.md) before any return was computed.

## Main result

Extra return from waiting, after 0.25% sale costs and less the overnight market move. 2011-01 to 2026-11-17,
22,838 events, 466 stocks, 3,481 dates.

| | mean (bp) | 95% CI | t (clustered by date) |
|---|---|---|---|
| All events | **+220** | 212 to 228 | 54.1 |
| 2011-2018 | +175 | 167 to 184 | 40.3 |
| 2019-2026 | +256 | 244 to 269 | 40.3 |
| Extra 10 bp for the open spread | +210 | 202 to 218 | 51.7 |

All four pass conditions hold. Median +185 bp; 81% of events gained, after costs and market. Raw, 77% opened above
the ceiling close and 9.5% below it.

**Waiting can lose.** 5th percentile -1.5%, 1st percentile -4.0%.

![by year](chart_by_year.png)
![distribution](chart_distribution.png)

## Pre-registered checks

![checks](chart_checks.png)

| check | mean (bp) | t |
|---|---|---|
| Size: small / mid / large | 270 / 229 / 177 | 50 / 45 / 40 |
| First / repeated limit-up day | 196 / 288 | 46 / 46 |
| 20 bp extra cost | 200 | 49 |
| Next close instead of next open | 174 | 34 |
| Placebo: ordinary up days (248,587) | **3** | 7 |
| Ex-dates removed | 220 | 54 |
| VNINDEX open as market move / no market adjustment | 223 / 244 | 58 / 61 |
| Equal weight per date | 220 | 57 |

Every year 2011-2026 is positive (126 to 318 bp). Full table: [results.csv](results.csv),
counts: [diagnostics.csv](diagnostics.csv).

## Independent rebuild

A separate agent rebuilt the result from RULES.md alone: 22,838 events, +220.05 bp, t 55.5, PASS. The 0.4 bp and
t differences from the table above were not traced.

- Look-ahead: event selection uses only day-t information. Two exit conventions use later data (the -100% rule,
  2 events; the floor-lock test, which reads the whole of day s). A further 5% loss on all 130 floor opens still
  leaves 217 bp.
- CafeF spot check, 25 random events: close matched 25/25, exit open 23/25. Both misses had CafeF higher, against
  nothing in the result. CafeF may share the exchange feed, so this is not fully independent.
- Its extra cuts: open at ceiling (13% of events) +557 bp, otherwise +150 bp; median value >= VND 10bn +195 bp.

## Limits

- **Size at the open is unknown.** Daily bars give a price, not the volume traded at it, nor whether it is the
  auction or a first continuous trade. A small order is the only case this supports.
- **The sale at the ceiling close is assumed to fill.** If it often would not, waiting matters even more in
  practice, but the measured comparison is against a filled sale.
- **24 of 129 HOSE-delisted codes have no VCI price rows** (e.g. BHS, BCI, GTN, PVF, TAC, DVD). Delisted names
  that are present show a similar gain (about +245 bp). Adding the missing ones would need very large losses to
  change the sign: at a guessed 1,200 extra events, a mean of about -42% each.
- **Vendor fields needed repair.** VCI's reference price is often unadjusted on ex-dates, so it was derived from
  ceiling and floor (amendment 1 in RULES.md, made before returns). 2021-04-12 and 2024-10-21 have corrupt limits
  and are excluded as event dates (14 events also lost their market move and were dropped).
- One exit (PCB, 2013 signal, next VCI trade in 2026) is +210%; removing it moves the mean by under 1 bp.
- Not charged: one extra day of interest (about 1.4 bp at 5% a year) and any tax on dividends.
- This is an exit-timing result for shares already held. It is not a buy signal: buyers queue at the ceiling and
  T+2 blocks selling at the next open.
- History only. The paper log is the first out-of-sample evidence.

## Daily use (paper)

```
echo HPG >> limitup/holdings.txt        # your held tickers, one per line (gitignored)
python3 src/limitup_paper.py            # after the close, about 15:00 Vietnam time
```

It lists held stocks at the ceiling and appends to `limitup/paper_log.csv` (gitignored), filling earlier entries
once their next open exists. Smoke-tested on historical dates only: how soon VCI publishes the current day's
ceiling and close is untested. The log's market move is the VNINDEX open, not the stock basket.

## Reproduce

```
python3 src/limitup_fetch.py      # about 75 minutes, paced; data/snapshots/limitup_20261229/ (gitignored)
python3 src/limitup_backtest.py   # about 5 minutes
```

A later pull may differ if VCI revises history.

## Note, 2026-12-30: HNX stocks that passed the HOSE test

The verdict above is left as written. The HOSE test (ceiling and floor fit HOSE's formula on that day) also passes
some cheap HNX stocks on single days, because 100 VND ticks can round 7% and 10% to the same price. Rerun with the
added requirement that most of the stock's last 60 traded days fit ([hnx_check.csv](hnx_check.csv),
`src/limitup_hnx_check.py`):

| | as published | HNX strays removed |
|---|---|---|
| Exit backtest: events | 22,838 | 22,528 |
| Extra from waiting (decides) | +219.7 bp (t 54.1) | +219.4 bp (t 54.5) |
| 2011-2018 / 2019-2026 | +175.3 / +256.5 | +175.0 / +255.9 |
| Framework, B minus A (M1) | +201.6 bp (t 22.2) | +201.4 bp (t 22.2) |
| Framework, B minus C (M2) | -41.1 bp (t -0.55) | -39.8 bp (t -0.53) |
| Buy strategy, per trade, all filled | +150.0 bp (t 8.4) | +149.3 bp (t 8.3) |
| Buy strategy, per trade, harsh fills | -12.6 bp (t -0.8) | -10.6 bp (t -0.7) |

No verdict changes. Not rerun: the stress test, the fill tests, the portfolio draws and the combinations.
