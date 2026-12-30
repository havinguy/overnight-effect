# Edge 4, VN30F intraday noise-band breakout: **KILL**

It fails one of five pre-set conditions: **without its best 5% of days it loses money** (-4.4 bp a day).
The other four are met. Rules were pushed before any return (`RULES.md`). No signal script, since it did not pass.

One contract, 2018-08-31 to 2026-11-17 (2,032 days, 1,519 trades on 1,252 days), about 3.2 bp round trip:

| Condition | Result | Met |
|---|---|---|
| Mean daily net > 0, Newey-West t >= 2 | +6.97 bp a day, t 4.78 (+9.3 bp a trade) | yes |
| Both halves > 0 (split 2022-10-18) | +10.52 and +3.42 bp | yes |
| Two ticks of slippage a side | +5.71 bp | yes |
| Without the best 5% of days | **-4.42 bp** | **no** |
| Most calendar years positive | 9 of 9 | yes |

For information only (none changes the verdict; all also lose without their best 5% of days): long only +2.38 (t 2.49);
range 1.5x wider +4.78 (t 4.16); 15-minute checks +5.59 (t 4.12); expiry days left out +7.27 (t 4.77); with DNSE's
VND 1,000 commission +6.84; fills one minute later +5.66 (t 3.77).

![One contract](chart.png)

**Money.** Net VND 166 million over eight years on one contract. Worst fall **VND 20.2 million** on daily closes. Today one
contract needs about VND 34 million of margin, so an account of 40-50 million that hit that fall could not keep holding it.

## What is questionable
- **The failed condition is not marginal, but it is severe for a breakout rule.** The rebuild found the mean still +0.75 bp
  without the best 2% of days and already -1.19 bp without the best 3%. The profit is in a few large days.
- **The edge has faded.** Yearly sums in bp: 2018 778, 2019 435, 2020 2,686, 2021 2,992, 2022 4,625, 2023 1,002, 2024 746,
  2025 856, 2026 44. 2026 is essentially flat.
- **Not out of sample.** Late-day momentum (PR #8) and the 5-minute rule (PR #12) had already shown momentum in this data.
- **Fills are optimistic.** The fill is at the instant the signal is known. One minute later, the second half drops from
  +3.42 to +1.30 bp.
- The paper behind the design was not re-read; the rule follows the description in the request.
- DNSE's margin-asset fee (at least VND 100,000 a month) is not included.

## Checks
A second agent rebuilt it from `RULES.md` and the data: same verdict and same five yes/no answers (1,517 trades, +7.12 bp,
t 4.81). It found no look-ahead in the signal. The gap had two causes:
1. A bug here: the first data day was left out of the 14-day range history. **Fixed after the first push**; no figure in the
   table moved by more than 0.01 bp.
2. The calendar. This code also uses DNSE's daily dates, which include 2021-04-29; a VCI/VNDirect-only calendar misses that
   trading day. `RULES.md` can be read either way.

Data: DNSE 1-minute bars (5-minute where a day has none, mainly March to September 2023). Trades: `trades.csv`.
Run: `python3 edge04_vn30f_intraday/fetch.py`, then `run.py`.
