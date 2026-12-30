# Pre-registered rules: low volatility, HOSE (edge 21)

Written, committed and pushed before any return of this strategy was computed. Later changes: dated, at the bottom,
saying whether returns had been seen. Research and paper only.

## Already seen on this history (not fresh)
Earlier projects on HOSE 2012-2026: equal weight grew a few percent a year; a low-turnover / near-52-week-high basket had
a much lower market beta; liquid losers kept lagging. **Edge 20 (momentum) on this same universe had just been run: KILL.**
No volatility or beta sort has been run here.

## Data, universe, engine, costs
Exactly as edge 20: the limit-up VCI snapshot of 2026-12-29 (adjusted price chained from close / exchange reference,
HOSE from ceiling and floor, prices from 2010-10, nothing after 2026-11-17); universe, `engine.py` and Newey-West from
`claude/edge15-lottery-filter`; monthly, equal weight, long only; trade at the next close; `buy_delay=2, settle=True`.
Costs 2.7 bp on buys, 12.7 bp on sales; stress 40 bp round trip. Benchmark: equal weight of the full eligible universe
through the same engine.

## Signal
Standard deviation of daily adjusted returns over the last 252 sessions, counting only sessions the stock traded (return
against its previous traded close), with at least 200 such sessions. **Hold the lowest fifth** (round(N/5) of the names
that have the figure, ties by code).

## Test
Regress the basket's monthly net return on the universe's: basket = alpha + beta x universe. Alpha is per month, its
standard error Newey-West (lag floor(4 (T/100)^(2/9))).

**Pass, all needed:** alpha > 0 with t >= 2; alpha > 0 in both halves (split at the middle month); alpha > 0 at 40 bp;
alpha > 0 without the 5% of months (round) with the highest basket minus universe. No tuning after a fail.

## Information only
Raw excess; Sharpe and maximum drawdown of both; alpha with a 4% a year risk-free rate taken from both sides (4/12 % a
month); lowest-beta fifth (beta of daily returns on VN-Index over the same 252 sessions, same 200 minimum); the main
rule by calendar year and since 2023.

## Dated note, 2026-12-30, AFTER first results had been seen (a data-adapter bug; no rule or pass mark changed)
The first run counted a stock as HOSE from the first to the last day whose ceiling and floor fit HOSE's formula.
Cheap HNX stocks fit on single days by price rounding, so 834 eligible stock-months came from stocks that were on HNX
until 2026-12-28. A HOSE member on a day now also needs most of its last 60 traded days to fit (leaves 2 such
stock-months). The first results are kept in `results/variants_run1_prefix.csv`; REPORT.md shows both.
