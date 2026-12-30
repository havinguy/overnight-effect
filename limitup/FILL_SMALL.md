# Fill test at VND 40m and 50m (2026-12-29)

Plan and pass marks: [FILL_SMALL_PLAN.md](FILL_SMALL_PLAN.md), committed first. Numbers:
[fill_small.csv](fill_small.csv). Not a blind test. It does not change the verdict in [VALIDATION.md](VALIDATION.md).

At VND 40-50m, selling the whole position at the open is **partly** passed: it passes for actively traded stocks
and falls short across all events. **Splitting on the fixed timer tested here was worse.** That does not show all
splitting is worse (see the post hoc section).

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
- The whole-order shares are an upper bound: the 09:15 bar also holds trades made after the auction.
- The fixed-timer split is worse even piece by piece: 68% to 74% of single pieces fit, against 76% to 79% for the whole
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

## Post hoc, raised by review (cannot change the readings above)

Numbers: [fill_small_posthoc.csv](fill_small_posthoc.csv).

- **Paced by volume** (take up to 10% of each minute's trading from 09:15 until done): finished by 09:29 in 93%
  of cases at 40m and 92% at 50m, at under 1 bp average cost against the open. The fixed timer failed because it
  ignored volume in the minutes between pieces. This uses each minute's volume as if known while trading, and
  ignores your own effect on price. A lead that needs its own pre-registered test.
- **If the auction is only part of the 09:15 bar**, whole-order fit falls: at 90% of the bar, 78% (40m) and 74%
  (50m, below the 75% fail line); at 70%, 74% and 70%. The true share is not known.
- 39 events (1.2%) have no 09:15 trade. They count as not fitting; in the split price rows their first piece takes
  the first later bar's open.

## What this cannot show

- That a real order fills: the 09:15 bar mixes the auction with first-minute trades, and bars show no queue.
- Unfilled buy orders, which would make selling easier than the volume suggests.
- How your earlier pieces would move later prices.
