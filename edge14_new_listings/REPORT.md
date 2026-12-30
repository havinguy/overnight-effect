# Edge 14: buying new HOSE listings after they start trading

## Verdict: KILL, on all four pass marks

Buying at the close of the 5th session and holding 120 sessions lost to the market by **5.0% per trade** on average.

155 trades (entries from mid-2012; 45 entry quarters), 15.4 bp round trip.

| pass mark | result | |
|---|---|---|
| mean net excess > 0, t >= 2 (clustered by entry quarter) | **-4.96%**, t -1.51 (95% CI -11.4 to +1.5) | fail |
| positive in both halves | -3.6% / -6.3% | fail |
| positive at 40 bp | -4.95% | fail |
| positive without the best 5% of trades | -8.7% | fail |

Per trade: stock +1.3% on average (median -5.7%), benchmark +6.2%. Median excess -7.3%; 41% of trades beat the market.

Of 233 codes first traded on HOSE since 2012 (to the data cut-off), 165 passed the VND 1 billion test; 64 were too thin.

## Information only
| cut | trades | mean excess | t |
|---|---|---|---|
| hold 20 sessions | 160 | -4.8% | -4.1 |
| hold 60 sessions | 159 | -5.4% | -2.4 |
| hold 250 sessions | 145 | +0.1% (median -10.8%) | 0.0 |
| first time on an exchange | 82 | -8.4% | -2.1 |
| moved from HNX or UPCoM | 73 | -1.1% | -0.3 |

- The 20-session result is the clearest, but it was not the registered test. It is a reason not to buy early, not a trade.
- **What you miss before you can buy** (first open to 5th close): first-time listings +5.1% on average (median +1.2%), movers
  -2.7%. Not corrected for two bad adjusted prices the reviewer found (about half a point).
- By year (`results/by_year.csv`): small counts per year; 2016-18, 2020-22 were negative.

## Checks
- **Blind rebuild** from RULES.md: same 155 trades, -4.3% (t -1.25), KILL. The gap is its cruder price factor for the benchmark.
- **Look-ahead check:** none material.

## What is questionable
- The paper figures on your list (38 to 49% underpricing) were not read. This test cannot speak to the offer price.
- The liquidity test includes session 5, the session you buy at. Using sessions 1-4 gives -3.5% (t -1.04): still KILL.
- One liquid listing (PME) has no prices and is missing; its estimated result would barely move the mean.
- HOSE's record dates are occasionally off by a day or fall on holidays; one entry (CTR) is a session early.
- Trades that had not reached 120 sessions by 2026-11-17 are left out. Trades overlap in time, which clustering only partly
  handles. No slippage or market-impact test. Not a fresh sample.

Code: `src/run.py`, `src/fetch_first_days.py`; numbers: `results/`. No vendor prices are committed.
