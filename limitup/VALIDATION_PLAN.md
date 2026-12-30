# Limit-up exit rule: stress-test plan (2026-12-29)

Committed before any new number was computed. A stress test of the fixed rule in [RULES.md](RULES.md), not a
search for a better one: nothing is tuned, and every cut listed here is reported. Event set, costs, market
adjustment and date-clustered t are unchanged unless stated. No price after 2026-11-17.

**Already seen.** The main result and the by-year, size and first/repeated cuts are known, so no part of this
history is out of sample. The time cuts below test stability, not prediction.

Only probe made before this plan: VCI serves 1-minute stock bars back to September 2023 (checked on HPG);
their prices are back-adjusted, their volumes add up to the raw daily volume.

## Questions and verdict rules

Each is **concrete**, **not concrete**, **partly** (between the two), or **unanswerable** with this data.

**Q1. Can it be sold at the open?** Events whose exit day is from 2023-09-11. Measure the volume of the 09:15
bar (the opening auction plus any trades in that first minute, so an upper bound on auction size) on the exit
day, and the share of it that an order of VND 0.1, 0.5, 1 and 5 billion would be.
- Concrete: a VND 0.1bn order is at most 10% of that bar in at least 90% of events.
- Not concrete: in under 75%.
- Unanswerable: the 09:15 bar open matches the daily open (after adjustment, within 0.2%) in under 95% of events.

**Q2. Worse exit price.** Replace the open with the volume-weighted minute-close price over 09:15-09:19, and over
09:15-09:29; also 09:16-09:20 (the open print missed entirely). Applied as a ratio to the 09:15 bar open, so
back-adjustment cancels. Days with no trade in a window use the next minute that traded.
- Concrete: for both 5 and 15 minutes, mean > 0, t >= 2, mean - 10 bp > 0 and at least 50% of the open-price
  mean on the same events survives.
- Not concrete: either mean <= 0.

**Q3. Stable in time and in bad markets?** 2018; 2022; 2024-2026; exit dates before and from KRX go-live
(2025-05-05); VNINDEX below its 200-day average at the close of t.
- Concrete: mean > 0 and t >= 2 in every cut. Not concrete: any mean <= 0.

**Q4. Carried by a few stocks, dates or illiquid names?** Drop the top 1% of events by x; the 10 stocks and the
10 dates with the largest summed x. Liquid groups: 20-day median value >= VND 10bn, and >= 50bn.
- Concrete: every cut has t >= 2 and keeps at least 75% of the headline mean. Not concrete: any mean <= 0.

**Q5. The losing side.** Worst 5% of events by x, against features known at the close of t: first/repeat; low
equal to ceiling (locked all day); opened at the ceiling; liquidity and market-cap terciles; the stock's prior
5- and 20-session returns (terciles); day-t volume over its 20-session median (terciles); VNINDEX return on t
(terciles); share of HOSE stocks at the floor and at the ceiling on t (terciles); weekday; VNINDEX below its
200-day average. Report each bucket's share among the worst 5% and its mean x. Descriptive: nothing found here
changes the rule.
- Concrete: no bucket with 500 or more events has mean x <= 0.

**Q6. The rebuild gap (0.4 bp, t 54.1 against 55.5).** Concrete: attributed event by event.

**Q7. The 24 HOSE-delisted codes with no VCI rows.** Pull them from CafeF. CafeF has no ceiling or floor, so the
ceiling is computed from its reference price and the event and fill rules are applied to that; its reference may
be unadjusted on ex-dates. Add the events to the pooled mean.
- Concrete: CafeF covers at least 18 of the 24, and the pooled mean moves by under 10 bp with t >= 2.
- Unanswerable: CafeF covers under half.

## Overall verdict

**Concrete** if Q1-Q4 are all concrete. **Not concrete** if any of Q1-Q4 is not concrete. Otherwise **partly**.
Q5-Q7 are reported and can move "concrete" down to "partly", never up.

History cannot show whether a given real order fills at the auction price. That needs live evidence, which the
report will specify.
