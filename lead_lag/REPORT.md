# VN30F against the VN30 index, minute by minute

- **(a) Who leads:** futures move first, up to 4 minutes by the pre-set rule. **Only 42% of the raw lead survives the
  stale-price filter, which the rules define as "mostly stale prices".** It is not proof that futures carry news first.
- **(b) Trading rule: KILL.** Following a large VN30F minute for 5 minutes earned +1.84 bp before cost and **-1.46 bp after
  3.3 bp** (t = -2.50, 2,680 trades). It loses in both halves and at every cost tested.

Sample: 1,474 days, 2020-05-12 to 2026-11-17, continuous sessions only. Rules committed before any result (`RULES.md`).

## (a) Who leads

![Cross-correlation](chart_xcorr.png)

| Lead statistic D (lags 1 to 5) | All | First half | Second half |
|---|---|---|---|
| Raw | 0.486 (t 27.4) | 0.439 (t 14.9) | 0.531 (t 34.0) |
| Stale-adjusted | 0.205 (t 14.4) | 0.148 (t 6.1) | 0.262 (t 27.7) |

Average correlation between a futures minute and the index minute k later (adjusted): k = -1: 0.119; 0: 0.393; 1: 0.153;
2: 0.064; 3: 0.031; 4: 0.026; 5: 0.020. Lag 5 sits just under the 0.02 floor.

Stale-price tests:
- Index returns are positively autocorrelated (0.100), futures slightly negatively (-0.024). That is what stale prices do.
- Adjusted D is larger on days when the index is more autocorrelated (0.268) than on days when it is less (0.143).
- On 5-minute returns the raw statistic (lags 1 to 2) is still 0.298 (t 21.4).
- The index also leads futures by one minute (0.119), so the two move largely within the same minute.

What the data cannot settle: an AR filter cannot remove all stale constituent prices, and a shared few-second delay in
publishing the index would look like a futures lead. The limit fixed in advance for a one-minute-only lead does not apply
(the measured length is 4), but lag 1 is by far the largest, so read it with that caution.

## (b) Trading rule (VN30F prices only, enter one full minute after the signal)

| Run | n | Mean net bp | t | First half | Second half |
|---|---|---|---|---|---|
| **3.3 bp (verdict)** | 2,680 | -1.46 | -2.50 | -0.43 | -2.55 |
| Gross | 2,680 | +1.84 | 3.15 | +2.87 | +0.75 |
| 2.3 bp (fees only, no slippage) | 2,680 | -0.46 | -0.79 | +0.57 | -1.55 |
| 3.2 bp (zero commission, unverified) | 2,680 | -1.36 | -2.33 | -0.33 | -2.45 |
| 3.5 bp (ACBS) | 2,680 | -1.66 | -2.84 | -0.63 | -2.75 |
| 5.3 bp | 2,680 | -3.46 | -5.92 | -2.43 | -4.55 |
| Enter one minute later | 2,633 | -3.21 | -4.78 | -2.25 | -4.23 |

One more minute of delay removes the whole gross gain (+0.09 bp). By year, only 2021 was positive after cost (+2.39 bp).

![Rule](chart_rule.png)

## At his size
- At the last price in the sample (about 1,837 points) one contract is about VND 184 million of exposure. Margin at DNSE's
  18.48% is about **VND 34 million**, so 40 to 50 million holds one contract with VND 6 to 16 million spare. A fall of
  about 3% to 9% against the position would use up that spare and bring a margin call.
- A 3.3 bp round trip is about VND 61,000. One tick is VND 10,000 per side.
- DNSE also charges a margin-asset fee of at least **VND 100,000 a month** (VND 1.2 million a year, 2 to 3% of his capital),
  whatever the strategy. It is not in the backtest.

## Cost basis
[DNSE's derivatives schedule](https://hdsd.dnse.com.vn/san-pham-dich-vu/bieu-phi-dich-vu-dnse/bieu-phi-giao-dich-phai-sinh)
(effective 2026-05-01, read 2026-12-30): VND 1,000 commission per contract per side below 100 contracts a day, so the check
did not lower the main case. A lower commission would save about 0.1 bp. The amendment in `RULES.md` was written **after**
results were seen, and the verdict cost did not change.

## Checks
- A second agent rebuilt (a) and (b) from `RULES.md` and the data alone: same sample, correlations, D, verdicts and trades.
  It also found that on low-autocorrelation days in the first half the adjusted lead is not significant (0.043, t 1.5).
- A reviewer found no look-ahead and no bug that changes a number. Its one point, that the code did not print the
  stale-price share, is fixed (an added output, no number changed).
- The reviewer's own run on VCI bars (2023-09 onward) gave the same correlation shape. That script is not in the repo.

## Data
DNSE 1-minute bars for both series. VN30 index minutes start 2020-05-11, so the sample cannot begin earlier. Both series
lack most of March to September 2023. `python3 lead_lag/fetch.py` then `python3 lead_lag/run.py`; no price file is in git.
