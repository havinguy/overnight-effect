# Edge 3: VN30F discount as carry. **KILL**

Rolling long VN30F1M earned **less** than holding E1VFVN30: **-11.7 bp a month** (about -1.4% a year), Newey-West t **-1.09**,
109 monthly periods, 2017-09-20 to 2026-10-14. It failed all four pass tests.

| Pass test | Needed | Result (bp a month) |
|---|---|---|
| Mean gain, t-stat | > 0, t >= 2 | -11.7, t -1.09 |
| Both halves | both > 0 | -14.6 and -8.8 |
| Futures costs doubled | > 0 | -23.7 |
| Without 5 best months | > 0 | -25.3 |

Growth of 1 VND over the sample: ETF 2.56, VN30 index 2.34, futures 2.24.
Month-end max drawdown: futures -40%, ETF -38%.

## Where the gain goes (% a year)
| Part | % |
|---|---|
| Discount earned (future minus price index) | +1.03 |
| Dividends and tracking the future does not get (assumes 0.8% fund fee) | -1.81 |
| Fund fee the future avoids (assumed) | +0.80 |
| Futures trading cost | -0.38 |
| Margin fee (VND 100,000 a month on one contract) | -1.05 |
| ETF trading costs avoided | +0.02 |
| **Gain** | **-1.40** |

The discount is real but small. Net of fees the ETF already beats the index by about 1% a year, and costs take 1.4% from the future.

## Information only
| Case | bp a month | t |
|---|---|---|
| Idle cash (80%) earns a flat 5% | +21.6 | 2.01 |
| Roll at expiry | -5.9 | -0.52 |
| Roll five sessions earlier | -13.1 | -1.34 |
| Against the price index | -3.4 | -0.29 |

The only positive case rests on interest I **assumed** (5% flat, not a checked rate series). It is mostly the deposit,
not the discount, and was not the pre-set test. Do not treat it as a pass.

## Your account size
One contract is about VND 184 million at 1,837 points.

| Account | Leverage | Borrowed (VND m) | Fall to margin call | Periods (of 109) with that fall |
|---|---|---|---|---|
| 40 m | 4.6x | 144 | 4.0% | 35 |
| 50 m | 3.7x | 134 | 10.7% | 10 |

This assumes an 18.5% broker margin requirement (check yours) and uses daily closes, so intraday calls would be more frequent.
The worst fall inside a period was 22%, which at 40 m loses more than the whole account.

## What is questionable
- **Prior paper not verified.** OpenAlex lists Pham et al. 2022 (PBFJ 73) as a study of futures trading and *stock liquidity*.
  I could not read it, so the "up to 75 bp below fair value" figure is unchecked.
- **F2M is VNDirect's continuous series.** No contract codes to check it against. It equals F1M on 2 roll dates (2018-10-17, 2023-03-15).
- **Dividends** are not measured directly. ETF minus index also holds tracking error and ETF price-to-NAV changes. I assumed the ETF pays no cash distribution.
- **Fee, margin rate and deposit rate** are assumptions. The margin fee weighs less on an account holding several contracts
  only if the broker charges it per account.
- **Without the margin fee** the gain is still slightly negative (-2.9 bp a month, by arithmetic).
- **Year-end price levels** of the four series were seen before the rules were written (no rolled returns).
- **RULES.md was committed before any return, but pushed only afterwards**, so its timestamp rests on my local commit.
- **Corrected after the first run:** my script treated the data cut-off as an expiry and added a false last period
  (110 periods, -11.8 bp, t -1.11). The separate rebuild caught it. Verdict unchanged.

## Already known on this sample (from your repo)
C13: futures overnight return about 5-7 bp. C14: futures overnight = index overnight plus basis change.
C32, C33: no usable intraday or closing-auction basis pattern. Separate test this week: overnight US/Bitcoin news is
priced into VN30F by the open (KILL).

## Checks
A second agent rebuilt it from RULES.md alone: 109 periods, -11.70 bp, t -1.09, all four tests fail. With an odd
count it dropped the middle period for the halves (-14.6 / -5.4); here the second half takes it. Look-ahead: none
that changes a main-case trade; entry and exit assume a fill at the closing auction, and the expiry calendar is
taken as known in advance.

## Files
`carry.py` (`--fetch` to download), `RULES.md`, `out/tables.md`, `out/period_returns.csv`, `out/roll_checks.csv`.
No roll calendar or paper-test plan, because it failed.
