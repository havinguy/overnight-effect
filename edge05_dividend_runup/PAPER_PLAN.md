# Paper-test plan (edge 5). Paper only: no broker connection, no orders.

**Do not put money on this yet.** The test passed, but the average trade is +0.15% (t = 1.1), see REPORT.md.

- **Run** `python3 signal_daily.py` each trading day around 14:00 Vietnam time. It counts weekdays as sessions,
  so check holidays by hand, and check that each name still trades at least VND 1bn a day.
- **Size:** VND 9 million per position (a fifth of 45 million), at most 5 open, in 100-share lots. Skip a name
  whose lot costs more. If more signals arrive than free slots, take the earliest notice. This sizing is not
  the tested series, which puts everything into whatever is open.
- **Fill:** record the closing price as entry and exit in `paper_log.csv`. No fill if the close is at the ceiling.
- **Costs:** 0.027% a side plus 0.1% tax on sales (15.4 bp a round trip). No slippage was modelled.
- **Worst in the backtest:** one trade -25% against the benchmark (about VND 2.3 million on a 9 million
  position); worst month of the series -17%; running sum of monthly excess fell 71 points from mid-2019 to
  September 2021.
- **Stop** if, after 50 paper trades, mean net excess is zero or below; or at any time if paper losses against
  the market reach VND 4.5 million. **Review** at 100 trades. Even 100 trades cannot confirm an edge this small.
