# Edge 3: VN30F discount as carry. Rules fixed before any strategy return was computed

## Question
For an investor who wants to own the VN30: does rolling a long front-month VN30 future beat holding the
ETF E1VFVN30, after all costs? Prior: Pham, Nguyen and Do (2022, Pacific-Basin Finance Journal).

## Data (cut-off 2026-11-17)
- VN30F1M daily close: ../results/level_c_equity_curves.csv + futures_roll_gap_inserted_rows.csv.
- VN30F2M, VN30 index, E1VFVN30 daily close: VNDirect dchart (data/vnd_<symbol>.json, not committed).
- E1VFVN30 pays no cash distribution (assumption), so its price change is its total return net of fees.
- Calendar: dates present in all four series.

## Periods
- Expiry E = third Thursday of the month, or the last trading day before it.
- Roll date R = the session before E. A period runs from the close of R(month m) to the close of R(month m+1).
- Held contract: bought at the VN30F2M close on R(m), sold at the VN30F1M close on R(m+1). The gap
  between two contracts is never a return.
- First period: first R with all four series. Last: last R on or before the cut-off. Complete periods only.

## Returns (per unit of VND exposure, both sides fully funded, exposure reset each period)
- Futures: F_exit/F_entry - 1 - 3.2bp - 100,000/(F_entry x 100,000).  3.2 bp = one round trip incl. one tick of
  slippage a side. VND 100,000 a month margin fee, charged against one contract (multiplier VND 100,000).
- ETF: E_exit/E_entry - 1. Costs once: 0.027% on the first buy (first period), 0.027% + 0.1% sale tax on the
  final sale (last period).
- Gain = futures - ETF. Unused cash earns 0 (main case).

## Pass (all four)
1. mean Gain > 0 with Newey-West (4 lags) t >= 2;
2. mean Gain > 0 in both halves (equal period counts);
3. mean Gain > 0 with both futures costs doubled;
4. mean Gain > 0 without its 5 best periods.
Otherwise KILL. No tuning after a KILL.

## Split of the Gain
discount earned (F return - index return) - (ETF return - index return) - futures costs + ETF costs.
ETF return - index return is split into an assumed fund expense of 0.8% a year (not verified) and the rest,
called dividends (it also holds tracking error and ETF premium/discount changes).

## Information only, never decides
Cash not used as margin (80% of exposure) earns a flat 5% a year (assumption); roll at E (close of expiry day);
roll five sessions before R; index instead of ETF; by year. A bad bar (2020-05-21) is never used as a price:
the roll-at-E variant uses 2020-05-20 that month.

## Differences from the brief, decided before any return
- ETF trade costs charged once, not monthly: a holder does not sell the ETF each month.
- Flat rates for deposit (5%), margin share (20%) and fund expense (0.8%): no verified series is at hand.

## Seen before writing these rules
Year-end price LEVELS of E1VFVN30, VN30 and the continuous F1M/F2M series (a data check). No returns of the
rolled position. Earlier work on this sample is listed in REPORT.md.
