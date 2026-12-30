# Limit-up exit rule: validation (2026-12-29)

**Verdict: NOT CONCRETE** under the rules set beforehand in [VALIDATION_PLAN.md](VALIDATION_PLAN.md), because
one of the four deciding questions failed: **selling at the open in size is not shown.**

The price effect itself held: the next open was far above the ceiling close in every period and group tested,
and so were the first 5 and 15 minute prices (tested only on exits from 2023-09-11, pooled). What history does not show is that your order gets that price. The earlier
[PASS](REPORT.md) stands as a test of daily prices; it is not enough to plan position sizes on.

Added later the same day: at VND 40-50m the fill test is partly passed; see [FILL_SMALL.md](FILL_SMALL.md).

## Scorecard

| question | verdict | key number |
|---|---|---|
| Q1 Can it be sold at the open? | **not concrete** | a VND 0.1bn order is <=10% of the 09:15 bar in 63% of cases (needed 90%; under 75% fails) |
| Q2 Worse exit price | concrete | +191 bp (first 5 min), +199 bp (first 15 min), +189 bp (open missed, 09:16-09:20), against +210 at the open |
| Q3 Stable in time, bad markets | concrete | every cut +181 bp or more, t >= 11 |
| Q4 Few stocks, dates, illiquid names | concrete | every cut +170 bp or more, keeping 78% to 99% |
| Q5 Losing side | concrete | no group of 500+ events has a mean at or below zero |
| Q6 Rebuild gap | concrete | two events explain all of it |
| Q7 Missing delisted names | concrete | 24 of 24 found on CafeF; pooled mean 218.6 bp (-1.1) |

Numbers: [validation_cuts.csv](validation_cuts.csv), [validation_q1.csv](validation_q1.csv). Means are the extra
return from waiting, per event, after costs and market move.

## Q1: fills (3,339 events with exits from 2023-09-11)

- The 09:15 minute bar holds the opening auction plus any trades in that first minute, so it overstates the
  auction. It exists in 98.6% of cases and its price matches the daily open in 99.4%.
- Median value in that bar: VND 1.97bn. One case in ten is under VND 0.15bn.
- Share of cases where the order is at most 10% of the bar: 0.1bn 63%, 0.5bn 31%, 1bn 20%, 5bn 4%.

**Post hoc, cannot change the verdict** ([validation_posthoc.csv](validation_posthoc.csv)): spreading the sale
over 09:15-09:29, a 0.1bn order is within 10% of traded value in 85% of cases, and in 97% for stocks with median
daily value of at least VND 10bn. Q2 shows the gain survived at that window's average price. A new test would
need its own pre-registration; this is a lead, not a finding.

The measure can also understate fills: matched volume is low when sellers are few, and unfilled buy orders do
not show in bars. History cannot settle which.

## Q2-Q4: detail

- Q2 uses the same 3,339 events for all prices (open print: +210.5 bp). The window prices are volume-weighted
  minute closes. The market move is still measured open to open, not to the window.
- Q3: 2018 +188, 2022 +221, 2024-2026 +219, before KRX +219, since KRX +226 (1,712 events), VNINDEX below its
  200-day average +181, above +239. These are stability checks on history already seen, not out-of-sample tests.
- Q4: without the top 1% of events +214, top 10 stocks +212, top 10 dates +218; median value >= 10bn +195,
  >= 50bn +170.

## Q5: the worst 5%

Cut-off -151 bp, average -340 bp. No feature known at the ceiling close separates them well. The share of a group
landing in the worst 5% (5% is average) is highest for 2011 (10%), events with no market-cap figure (8%), 2012
(8%), days when many stocks sat at the floor (8%), 2015 (7%), days when many sat at the ceiling (7%) and opens
already at the ceiling on day t (7%). All those groups still have positive means. Nothing here changes the rule.

## Q6 and Q7

- The rules did not say which market move to charge on a -100% write-off. The committed run compounds the
  index to the last row (FLC and HAI, 2022-09-08: market +43%); the rebuild charged zero. With zero: +220.05 bp,
  t 55.5, exactly the rebuild.
- CafeF has no ceiling field and may leave reference prices unadjusted on ex-dates. Its 275 events from 10 of
  the 24 codes average +131 bp (t 3.2), weaker than the main sample, including one -100% write-off.

## Literature

No paper was read in full: the hosts were not reachable. ABS = abstract only; SNIP = search summary only.

- Huang et al. 2001 (ABS), Taiwan 1990-96: overnight continuation after limit hits, then reversal in the next
  session. Lin et al. 2009 (1997-2006) reportedly similar.
  [link](https://consensus.app/papers/details/w:0897f285-4e79-4c67-8498-9a94e6af5696/)
- Huang 1998 (ABS), Taiwan 1971-93: reversals after both up and down limit moves. Contrary evidence.
  [link](https://consensus.app/papers/details/w:a4753316-d65a-4e61-a3c7-505506a050a2/)
- Chen, Gao, He, Jiang, Xiong (ABS, SNIP), Shenzhen: large investors buy limit-up stocks and sell the next day,
  and their buying predicts later reversal. [NBER w24014](https://www.nber.org/papers/w24014). The 2.44% figure
  in the original brief could not be confirmed.
- Jiang et al. 2026 (ABS), China: positive overnight returns after upper-limit closes, long-run reversal; about
  2.43% overnight (SNIP).
  [link](https://consensus.app/papers/details/w:255993fd-2c9b-4fca-ba4e-d72b30a76745/)
- Wan et al. 2015 (ABS), China 2000-11: next-day continuation more likely than reversal.
  [link](https://consensus.app/papers/details/w:6d8e77fb-d559-42ab-b40a-b9c2c81db4d7/)
- Banerjee 2026 (ABS), India 2008-24: +1.86% at the open after an upper circuit, -0.23% intraday.
  [link](https://consensus.app/papers/details/w:3b0c67eb-1cce-44d1-b8c3-bfa90dfd88a1/)
- Vietnam: Truong et al. 2007 (ABS), 2000-06, price limits and momentum; Tran Viet Ha 2022 (ABS), 2003-06,
  delayed price discovery. An unreviewed [GitHub study](https://github.com/tungtran0911/vn-equity-factors)
  reports +1.69% next session (close to close) after HOSE ceiling closes, 2016-2026, current listings only.
  No study found measures fills at the next open.

## HOSE rules that matter (broker and press pages, not the rulebook)

- Opening auction 09:00-09:15 with ATO and limit orders; no amend or cancel.
- Since KRX (2025-05-05), ATO orders reportedly no longer jump ahead of limit orders at the ceiling or floor.
  A seller's priority therefore depends on price and time.
  [source](https://www.vietnam.vn/en/loat-diem-moi-khi-krx-van-hanh-lenh-ato-atc-se-khong-con-duoc-uu-tien)
- Band +/-7%; board lot 100. T+2 shares are sellable on the afternoon of T+2.
- Sale tax stays 0.1% under PIT Law 109/2025/QH15 (from 2026-07-01).
- 299 HNX stocks moved to HOSE on 2026-12-28
  ([press](https://vietnamnews.vn/economy/1807442/hose-receives-299-stocks-from-hnx-completing-market-restructuring.html)).
  The history here tested none of them as HOSE stocks on that footing.
- A central counterparty is targeted for 2027; no dated T+0 or band change was found.

## Attempt to break it

A separate agent attacked the data, the fill computation, look-ahead and this text, and reported nothing that
breaks the price effect or the verdict. The gain was smaller where the 09:15 bar was thin but stayed positive.
It did not re-check CafeF, the literature or the HOSE rules.

## What history cannot show

- Whether a real order fills at the auction price, and its place in the queue.
- Whether your own order moves the auction price.
- Behaviour under rules not yet in force.

## Live evidence that would settle it

1. Paper stage (no orders): for every signal, record the 09:15 price and volume and the 09:15-09:29 average.
   After at least 30 signal dates, check the gain is positive at both prices. Expect a standard error of roughly
   60 bp at the open and 60 to 100 bp at the window price, so this is a weak test; 60 or more dates is better.
   This tests the price effect out of sample, not fills.
2. Fills need real orders, which are outside this project's paper-only limit and are your decision: small sell
   orders on shares you want to exit anyway, recording filled quantity and price against the auction print.
