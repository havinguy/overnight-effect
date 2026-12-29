# Is the closing-auction result concrete? **Partly.**

2026-12-29. Questions and pass marks were fixed first in `VALIDATION_PLAN.md`. The rule itself was not changed.

- **Concrete:** on 2024-01 to 2026-11 data, stocks pushed by the auction partly come back by the next open:
  **15.0 bp** against the market (95% CI 12.7 to 17.3, t 13.7). It held in every period and market-state cut
  and after removing the largest contributors.
- **Not concrete:** that you can capture it. The sort uses the final auction price, and no history of indicative
  prices exists to test a live version. None of the planned pre-14:30 sorts passed.
- **Weaker than it looks:** part of the 15 bp is a stable habit of particular stocks, and the excess over an
  ordinary late-afternoon move is modest and mostly from 2025-26.
- **Seller side:** no reliable saving without the market adjustment.

No trading plan should treat 15 bp as money available.

## 1. What supports the reversal

| Cut (planned) | gain, bp | t |
|---|---|---|
| All, 714 days | 15.0 | 13.7 |
| Before / after KRX (2025-05-05) | 10.1 / 19.3 | 9.0 / 11.9 |
| Market falling / rising (prior 20 days) | 18.9 / 11.3 | 11.3 / 8.9 |
| Days the market fell more than 1% (104) | 17.0 | 4.7 |
| Half-years 2024H1, 24H2, 25H1, 25H2, 26H1, 26H2 | 9.3, 12.5, 8.9, 14.7, 25.2, 21.1 | 3.9 to 9.4 |
| Drop the 10 top-contributing stocks (24.5% of the total) | 13.1 | 12.0 |
| Drop the top 5% of days | 12.1 | 13.4 |
| Drop both | 10.2 | 11.0 |
| Stocks priced 10k-50k / 50k and over (sorted within band) | 14.7 / 16.7 | 12.8 / 10.0 |

Too few stocks under VND 10,000 to test that band. "Falling market" here means short dips inside a mostly
rising sample, not a long bear market.

A separate agent tried to break it (all post hoc) and did not break the core: the slope of the next overnight
move on the auction move stays -0.15 (t about -7.5) with stock-history controls; later exits give larger gains,
not smaller (10:00 on the next day 31.5 bp), so it is not an artifact of the opening print; dropping small
moves raises the gain.

## 2. Sorting without the final auction price (planned Q1)
No history of indicative prices or auction order books was found. VCI's trade log returns matched trades for the
latest session only. So the gain from sorting on the indicative price is **unanswerable**.

| Sort known by 14:30, trade still in the auction | gain, bp | t | first / second half |
|---|---|---|---|
| (a) 14:15-14:30 move | 7.1 | 8.2 | 8.8 / 5.5 |
| (b) 14:00-14:30 move | 4.9 | 4.4 | 9.6 / 0.1 |
| (c) previous close to 14:30 | **-28.0** (the move continues overnight) | -10.7 | -17.7 / -38.2 |
| (d) stock's mean auction move, prior 20 days | 12.7 | 12.6 | 7.8 / 17.6 |

**None passes** (above 10 bp with t at least 2.5 in both halves). (d) misses on the first half only. It is also
not a reversal of today's push: with each stock's usual overnight move removed it earns 1.4 bp (t 1.4, post hoc).
It picks stocks that habitually drift one way overnight (compare claim C9).

## 3. Seller and buyer without the market adjustment (planned Q2)

| bp (95% CI) | Sell in the auction | Buy in the auction |
|---|---|---|
| All | 4.7 (-1.6 to 11.5) | 25.4 (18.9 to 30.7) |
| Before / after KRX | -2.1 / 10.4 | 22.2 / 28.1 |
| Market falling / rising | 14.1 / -4.6 | 23.7 / 27.2 |

Buyer side passes. **Seller side fails.** The buyer figure includes the market's average overnight rise of
15.4 bp, which any auction buyer got in this sample, pushed stock or not.

## 4. How much is the auction's own (planned Q3)
- Planned: main minus placebo = **7.9 bp** (5.3 to 10.6). The auction move keeps a negative coefficient next to
  the 14:15-14:30 move (-0.17, t -6.4). By the planned mark this passes.
- But the excess is **1.3 bp in the first half** (t 1.1) and 14.5 in the second.
- Post hoc: measured from the 14:30 price, the placebo earns 10.5, leaving an excess of 4.5 (1.8 to 7.3),
  halves -2.0 / 11.0. This comparison flatters the placebo, because its sort and start price share the 14:30
  trade, so bid-ask bounce counts as gain.
- By year, excess over the registered placebo: 2024 1.1 (t 0.9), 2025 6.5, 2026 17.5.

Say "the auction added to an ordinary late-day reversal in 2025-26", not "always".

## 5. Stock habits (post hoc)
| Version | gain, bp |
|---|---|
| Main rule | 15.0 |
| Return minus the stock's trailing 60-night mean | 11.9 |
| Sort minus the stock's trailing 60-day auction mean | 13.0 |
| Both | 13.9 |
| Sort only on the stock's past overnight drift, **no auction information** | **23.1** |

About 12 to 14 bp is specific to today's push. The last line is larger than the auction rule itself: stable
overnight differences between stocks are a bigger effect in this sample (already claim C9). It is not a
replacement rule and was not tested for trading.

## 6. Order size (planned Q4)
Auction value in selected stock-days: median VND 6.8 bn (25th percentile 2.7, 10th 1.1).

| Order | median share of auction | days at or under 5% | days over 10% |
|---|---|---|---|
| VND 100 m | 1.5% | 81% | 9% |
| VND 500 m | 7.3% | 39% | 41% |
| VND 2 bn | 29% | 9% | 80% |

Price impact of your own order cannot be measured from trade history. At VND 100 m it is plausibly small; at
VND 500 m and above the backtest price should not be assumed.

## 7. HOSE rules, from the exchange's own documents
Scanned PDFs read by OCR; wording checked on the passages quoted.

| Question | Current: Decision 22/QĐ-HĐTV (text posted March 2026, and April 2025) | Before KRX: HOSE Decision 352/QĐ-SGDHCM (30 June 2021) |
|---|---|---|
| Closing auction | 14:30-14:45, LO and ATC orders | same window |
| Amend or cancel | **Not allowed**, LO or ATC, including LO carried over from continuous trading (Art. 23.4) | Not allowed, including carried-over orders |
| ATC priority | **Does not outrank** ceiling-price buys or floor-price sells entered earlier (Art. 19) | ATC **outranked** limit orders |
| Shown during the auction | Three best **expected remaining** bid and ask prices with volumes; unmatched ATC shown at the expected match price (Art. 14.5 and 19) | No provision found in the trading regulation |
| Price band / tick | ±7%; VND 10 / 50 / 100 by price | - |

The auction price maximises matched volume, then ties resolve toward the last trade (Art. 22.2).
No random close or post-close session appears in the HOSE timetable.

Sources: [Decision 22, March 2026](https://api.hsx.vn/n/api/v1/1/news/2451828),
[April 2025](https://api.hsx.vn/n/api/v1/1/news/2372147), [Decision 352/2021](https://api.hsx.vn/n/api/v1/1/news/1641885)
(attachments on staticfile.hsx.vn).

So a live trader **does** see an expected price during the auction, but must commit an order that cannot be
withdrawn, possibly before that price settles.

## 8. Literature
No study of HOSE closing-auction reversal was found. **Read depth:** the network blocked journal hosts, so these
are abstracts from search indexes unless marked.

| Study | Read | Finding |
|---|---|---|
| [Jegadeesh and Wu, US closing auctions](https://consensus.app/papers/details/w:b78ae4fc-93bd-4fae-ab5c-00792a369cfb/) | introduction excerpt | About 24% of auction price impact reversed by next open, 83% in 3-5 days; the overnight trade earns 5.6 bp |
| [Bogousslavsky and Muravyev 2023, US](https://consensus.app/papers/details/w:07c103d3-b74b-4e7b-b5cf-2f694dd790d8/) | abstract | Auction price deviations revert quickly and completely |
| [Park, Suen and Wan, Hong Kong](https://consensus.app/papers/details/w:0210800c-8573-4d1f-b4a0-5a14e2a32723/) | abstract | A plain call auction invites manipulation; stronger overnight reversal on expiry and large-order days |
| [Memon et al. 2026, India](https://consensus.app/papers/details/w:75539065-39d8-457a-967d-4e2f3a7e08ca/) | abstract | Auction returns strongly reverse by next open (coefficient -0.34); 25 days only |
| [Comerton-Forde and Rindi, Europe](https://scispace.com/papers/trading-the-close-pg9z2mmdqcrs) | abstract | **Contrary:** auction returns permanent in liquid stocks, small reversal in less liquid ones |
| [Stepanova et al., Oslo](https://consensus.app/papers/details/w:b5c604c7-4540-40b4-a600-bb6407f21ae3/) | abstract (thesis) | Deviations reverse almost entirely overnight |

Our 22% (up moves) and 12% (down moves) are near or below the US 24%.

## 9. What history cannot tell, and what would settle it
| Unknown | Live evidence needed |
|---|---|
| Gain when sorting on the indicative price | Record expected match price and volume for all universe names at about 14:35, 14:40 and 14:44 daily; compare that list's gain with the final-price list |
| How stable the indicative ranking is | Overlap of the 14:40 list with the final list |
| Your own price impact and ATC queue | Cannot be learned on paper; only real orders would show it |
| Behaviour in a long bear market | Time |

**Pass mark for the live log, fixed now:** after 60 trading days, the indicative-price list averages more than
10 bp with t at least 2. Sixty days gives roughly a ±6 bp interval, so a true gain near 10 bp will stay unclear.
`paper.py` already saves the board snapshot; which field holds the expected price is still unverified.

## Reproduce
`validate.py` (planned tests) and `posthoc.py` (sections 2 note, 4 and 5 post hoc lines). Outputs in `results/`.
The breaker's other checks (beta, later exits, quintiles) were run in scratch scripts and are not in the repo.
