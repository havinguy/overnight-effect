# Edge 3: VN30F discount as carry. **KILL**

Rolling long VN30F1M earned **less** than holding E1VFVN30: **-11.8 bp a month** (about -1.4% a year), Newey-West t **-1.11**,
110 monthly periods, 2017-09-20 to 2026-11-16. It failed all four pass tests.

| Pass test | Needed | Result (bp a month) |
|---|---|---|
| Mean gain, t-stat | > 0, t >= 2 | -11.8, t -1.11 |
| Both halves | both > 0 | -17.9 and -5.8 |
| Futures costs doubled | > 0 | -23.8 |
| Without 5 best months | > 0 | -25.3 |

Growth of 1 VND over the sample: ETF 2.55, VN30 index 2.33, futures 2.22.
Month-end max drawdown: futures -40%, ETF -38%.

## Where the gain goes (% a year)
| Part | % |
|---|---|
| Discount earned (future minus price index) | +1.00 |
| Dividends and tracking the future does not get (assumes 0.8% fund fee) | -1.80 |
| Fund fee the future avoids (assumed) | +0.80 |
| Futures trading cost | -0.38 |
| Margin fee (VND 100,000 a month on one contract) | -1.05 |
| ETF trading costs avoided | +0.02 |
| **Gain** | **-1.42** |

The discount is real but small. Net of fees the ETF already beats the index by about 1% a year, and costs take 1.4% from the future.

## Information only
| Case | bp a month | t |
|---|---|---|
| Idle cash (80%) earns a flat 5% | +21.5 | 2.02 |
| Roll at expiry | -5.9 | -0.52 |
| Roll five sessions earlier | -13.6 | -1.40 |
| Against the price index | -3.6 | -0.31 |

The only positive case rests on interest I **assumed** (5% flat, not a checked rate series). It is mostly the deposit,
not the discount, and was not the pre-set test. Do not treat it as a pass.

## Your account size
One contract is about VND 184 million at 1,837 points.

| Account | Leverage | Borrowed (VND m) | Fall to margin call | Periods (of 110) with that fall |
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
- **Without the margin fee** the gain is still slightly negative (-3.1 bp a month, before any significance test).
- **Year-end price levels** of the four series were seen before the rules were written (no rolled returns).
- **RULES.md was committed locally, not pushed**, so its timestamp is not independently verifiable.

## Already known on this sample (from your repo)
C13: futures overnight return about 5-7 bp. C14: futures overnight = index overnight plus basis change.
C32, C33: no usable intraday or closing-auction basis pattern. Separate test this week: overnight US/Bitcoin news is
priced into VN30F by the open (KILL).

## Files
`carry.py` (`--fetch` to download), `RULES.md`, `out/tables.md`, `out/period_returns.csv`, `out/roll_checks.csv`.
No roll calendar or paper-test plan, because it failed.
