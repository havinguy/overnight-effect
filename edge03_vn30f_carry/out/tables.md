VERDICT KILL {'t_at_least_2': False, 'both_halves': False, 'double_costs': False, 'without_best5': False}
first roll 2017-09-20 last 2026-10-14 price 1837.3

## Cases
| case | periods | gain_bp_month | t | first_half_bp | second_half_bp | without_best5_bp |
|---|---|---|---|---|---|---|
| main | 109 | -11.70 | -1.09 | -14.63 | -8.82 | -25.29 |
| double futures costs | 109 | -23.69 | -2.23 | -28.03 | -19.43 | -37.22 |
| info: idle cash earns 5% | 109 | 21.59 | 2.01 | 18.61 | 24.52 | 8.05 |
| info: roll at expiry | 109 | -5.89 | -0.52 | -7.74 | -4.07 | -17.43 |
| info: roll 5 sessions earlier | 109 | -13.08 | -1.34 | -18.38 | -7.87 | -25.40 |
| info: vs price index | 109 | -3.41 | -0.29 | -9.78 | 2.85 | -15.90 |

## Split
| part | bp_month | pct_year |
|---|---|---|
| discount earned (future - index) | 8.58 | 1.03 |
| less dividends and tracking (ETF - index + fee) | -15.09 | -1.81 |
| plus fund fee avoided (0.8%/yr, assumed) | 6.66 | 0.80 |
| less futures trading cost | -3.20 | -0.38 |
| less margin fee | -8.79 | -1.05 |
| plus ETF costs avoided | 0.14 | 0.02 |
| Gain | -11.70 | -1.40 |

## Years
| year | periods | futures_pct | etf_pct | gain_bp_month |
|---|---|---|---|---|
| 2017 | 3 | 18.02 | 20.67 | -79.44 |
| 2018 | 12 | -11.70 | -7.56 | -39.42 |
| 2019 | 12 | -2.62 | -1.37 | -9.38 |
| 2020 | 12 | 26.88 | 20.56 | 48.29 |
| 2021 | 12 | 40.84 | 48.55 | -45.37 |
| 2022 | 12 | -27.45 | -30.12 | 28.65 |
| 2023 | 12 | 4.33 | 5.35 | -7.05 |
| 2024 | 12 | 16.10 | 23.41 | -51.08 |
| 2025 | 12 | 43.16 | 43.90 | -1.49 |
| 2026 | 10 | -1.81 | -0.64 | -11.48 |

## Account
| account_m_vnd | contract_m_vnd | leverage | borrowed_m_vnd | fall_to_margin_call_pct | periods_with_that_fall | fall_to_lose_all_pct |
|---|---|---|---|---|---|---|
| 40 | 183.73 | 4.59 | 143.73 | 4.01 | 35 | 21.77 |
| 50 | 183.73 | 3.67 | 133.73 | 10.69 | 10 | 27.21 |

Total growth of 1: {'futures': 2.240272722445381, 'etf': 2.5595718691348592, 'index': 2.343436899099279}
Worst period: futures -0.2038, ETF -0.1957; worst intra-period fall 0.2175; max drawdown (month-end) futures -0.3968, ETF -0.3767
Roll check: mean |F2(R)->new F1 - index| 0.0044, using old F1 0.0061; expiry-day basis median |0.0012| max 0.0594
