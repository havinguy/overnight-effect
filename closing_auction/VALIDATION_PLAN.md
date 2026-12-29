# Stress test of the closing-auction rule: questions, tests, pass marks

Dated 2026-12-29. Committed before any of the numbers below was computed. The rule in `RULES.md` is fixed:
nothing here changes it, and no variant below can replace it. Every cut listed is reported, whatever it shows.
Data: the existing snapshot (cut-off 2026-11-17). Inference: Newey-West (5 lags) and a 10-day block bootstrap on
daily series. "Gain" means the RULES.md gain: trade in the auction instead of at the next open.

Already known before writing this: the main result (15.0 bp), the raw seller and buyer means (4.7 / 25.4 bp)
and the placebo (7.1 bp). Those are not new tests.

## Q1. Can the gain be had without the final auction price?
- Search for any history of indicative auction prices or auction-period order books.
- If none: keep the trade (in the auction) and replace only the sort, using information known by 14:30:
  (a) 14:15-14:30 move (already run: the placebo);
  (b) 14:00-14:30 move;
  (c) previous close to 14:30;
  (d) the stock's mean auction move over its previous 20 days.
- **Concrete (usable without the indicative price):** (b), (c) or (d), each tested alone, gives > 10 bp with t >= 2.5
  (higher bar because there are three) in both halves. **Not concrete:** none does. The gain from sorting on the
  indicative price itself is **unanswerable** if no history exists.

## Q2. Each side without the market adjustment
- Raw seller and buyer gains: full sample, halves, before/after KRX (2025-05-05), market falling or rising
  (equal-weighted market close-to-close over the previous 20 days below or at/above zero).
- **Concrete for a side:** 95% interval above zero in the full sample and mean above zero in every cut.

## Q3. How much is the auction's own?
- Daily difference: main gain minus placebo gain (same days).
- Joint cross-sectional regression each day of next overnight move on the auction move and the 14:15-14:30 move
  (and on the 14:00-14:30 and previous-close-to-14:30 moves), averaged over days.
- **Concrete:** difference has a 95% interval above zero, and the auction coefficient stays negative with t >= 2.

## Q4. Order size
- Auction volume and value per selected stock-day; what share of it an order of VND 100m, 500m and 2bn would be.
- Descriptive. Price impact of one's own order is **unanswerable** from trade history.

## Q5. Stability
- By half-year; before and after KRX; falling and rising market (as in Q2); days the market's own return that day
  was below -1%.
- Drop the 10 stocks contributing most to the total gain; drop the top 5% of days; drop both.
- By price level (tick size band), since a one-tick move is larger for cheap stocks.
- **Concrete:** gain above zero with t >= 2 in every period and market-state cut, and above 10 bp after the drops.

## Overall
- **Concrete:** Q1, Q3 and Q5 all concrete.
- **Partly:** the reversal holds (Q3 and Q5) but Q1 is not concrete or is unanswerable.
- **Not concrete:** Q5 fails.
