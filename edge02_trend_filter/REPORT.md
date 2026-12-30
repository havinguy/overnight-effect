# Edge 2, trend filter on VN-Index: **KILL**

Monthly check against the 200-session average, else cash. 2009-01-02 to 2026-11-17, 4,459 sessions, after
costs. It did not cut the worst fall and it gave up half the return. Same verdict at 15.4, 30 and 40 bp.

| At 15.4 bp | Filter | Holding | Condition |
|---|---|---|---|
| Worst fall | -45.2% | -46.0% | need -30.7% or better: **fail** |
| Sharpe, full | 0.39 | 0.58 | **fail** |
| Sharpe, to 2017-12-08 | 0.28 | 0.71 | **fail** |
| Sharpe, from 2017-12-11 | 0.51 | 0.45 | pass |
| Annual return | 4.9% | 10.1% | 5.1 points short: **fail** |
| Random filters, 95th percentile Sharpe | 0.39 | 0.74 | beats only 35%: **fail** |

36 switches, in the market 61% of sessions. At 40 bp: Sharpe 0.38, worst fall -45.6%, return 4.7%.

**Where it lost.** Big shortfalls in 2009 (16% against 57%), 2012, 2013 and 2015. Its worst fall ran from
October 2009 to May 2011. It did help in 2011, 2020 and 2022.

## Information only
| Variant | Sharpe | Worst fall | Return (holding over the same days: Sharpe, fall, return) |
|---|---|---|---|
| 10-month average | 0.38 | -52% | 4.6% (0.58, -46%, 10.1%) |
| Daily check, 2% band | 0.38 | -52% | 4.6% (same) |
| 100 sessions | 0.45 | -42% | 5.7% (same) |
| Cash earning 5% a year (assumed) | 0.52 | -43% | 7.0% (same) |
| 2007-10 to 2008 | -1.10 | -12% | -7.7% (-0.72, -74%, -65%) |
| E1VFVN30, from 2016-02 | 0.87 | -27% | 13.1% (0.69, -48%, 13.0%) |

No variant beats holding over the full sample.

## What is questionable
- **The E1VFVN30 row is not a second chance.** It is mostly the later start date. Checked after the verdict:
  VN-Index itself from 2016-02 gives Sharpe 0.74 against 0.68, worst fall -26% against -45%, return 10.2%
  against 11.5%. The filter looks useful or useless depending on where the sample starts.
- **Not a blind test.** The earlier regime filter study already showed a daily 200-day average doing well
  from August 2018 (Sharpe 0.55 against 0.47, worst fall -17% against -40%, at 40 bp). The full history
  does not support that.
- **The half split is mine** (equal session counts, December 2017). Another split could move 2c.
- **ETF sale tax.** The 0.1% sale tax applies to fund certificates in general. A 2026 change exempts
  open-ended fund units held over two years; I found nothing confirming that covers ETFs. It cannot
  rescue the result: 30 bp and 40 bp barely differ.
- **One price source** (VCI). Price index, no dividends. Trades assume the close. Slippage, lot sizes and
  price limits are ignored; at VND 40-50 million they would not change the verdict's direction.
- **The new edge spreadsheet was not visible to this session**, so this follows the description relayed
  to it.

## Checks
- `RULES.md` was committed before any strategy return (sha256 `23f1253d...`, 2026-12-30T10:10:52Z). The
  commit time is local: it was not pushed first, so it is weaker proof than a public timestamp.
- Look-ahead: cutting or scrambling the future at 6 dates left positions unchanged (12 runs); a deliberately
  peeking version was caught.
- A separate rebuild (`rebuild.py`) from `RULES.md` and the price file matched the filter and holding figures and the KILL
  verdict. Its random-filter percentile was 0.76 against 0.74 (draw order is not fixed by the rules).
- Changed after the first run attempt, before results printed: the look-ahead negative control was made
  stronger, and one month-end signal the ETF did not print (2022-04-29) moves to its next day.

No signal script output or paper plan is offered for a failed rule. Period returns: `results/`.
