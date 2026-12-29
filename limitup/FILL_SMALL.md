# Fill test at VND 40m and 50m (2026-12-29)

Plan and pass marks: [FILL_SMALL_PLAN.md](FILL_SMALL_PLAN.md), committed first. Numbers:
[fill_small.csv](fill_small.csv). Not a blind test. It does not change the verdict in [VALIDATION.md](VALIDATION.md).

**Sell the whole position at the open. Do not split it.** At your size the fill test is **partly** passed: it
passes for actively traded stocks and falls short across all events.

## Share of cases that fit (at most 10% of traded volume; pass 90%, fail under 75%)

| order | all 3,339 events | median daily value >= VND 10bn (1,970) |
|---|---|---|
| 40m whole, at the open | 79% (partly) | 94% (pass) |
| 50m whole, at the open | 76% (partly) | 93% (pass) |
| 40m in 10m pieces, every piece fits | 48% (fail) | 73% |
| 40m in 5m pieces, every piece fits | 47% (fail) | 72% |
| 50m in 10m pieces, every piece fits | 43% (fail) | 67% |
| 50m in 5m pieces, every piece fits | 44% (fail) | 68% |

- At least as many shares as your order traded in the 09:15 bar in 96% of cases (40m and 50m).
- Splitting is worse even piece by piece: 68% to 74% of single pieces fit, against 76% to 79% for the whole
  order. A later single minute usually trades far less than the opening bar.
- Pieces all sent into the opening auction are the same total size, so that is the whole-order row.

## Price

| order (all events) | mean gain over selling at the ceiling | cost against the open |
|---|---|---|
| whole, at the open | +210 bp | none |
| split, minute closes | +188 to +192 bp | 18 to 22 bp |
| split, later pieces at the minute low | +167 to +175 bp | 35 to 44 bp |

The price condition holds in every row (t >= 7.9).

## Lots

A 40m position rounds to a median VND 39.2m (one case in ten: under 36.5m); 50m to 49.2m (under 46.4m). No case
was too expensive for one lot of 100 shares. A 5m piece is under one lot in 15% of cases, a 10m piece in 6%.

## What this cannot show

- That a real order fills: the 09:15 bar mixes the auction with first-minute trades, and bars show no queue.
- Unfilled buy orders, which would make selling easier than the volume suggests.
- How your earlier pieces would move later prices.
