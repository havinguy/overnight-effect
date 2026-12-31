# Edge 11: drift after a cash dividend notice (HOSE)

## Verdict: KILL
Buying the close after the notice and holding 10 sessions did not beat the market. All four marks fail.

| Monthly series, 15.4 bp | Result |
|---|---|
| Trades | 166 |
| Mean monthly excess; Newey-West t | +0.01%; 0.13 |
| First half; second half | +0.03%; -0.01% |
| At 30 bp; at 40 bp | -0.01%; -0.03% |
| Without the best 5% of months | -0.12% |
| Per trade: mean; month-clustered t | +0.04%; 0.09 |

**Leak before the notice (not tradable):** the 10 sessions ending before the notice made +1.32% per trade over
the benchmark (t = 6.9, 1,494 trades, before knowing a notice was coming).

## What is questionable
- **Narrow sample.** Excluding notices whose ex-date falls in the window leaves only long-lead notices, about a
  tenth of them. This does not say what happens after dividend notices in general.
- **"Notice" means the exchange's record-date notice.** An earlier company announcement is not tested.
- **One design change before any result:** weight per position capped at 20%. Equal weighting also fails
  (t = 1.2). I had seen edge 5's result on the same events.
- **One data repair after the first result** (VCI traded value, see RULES.md). First run: 134 trades, KILL.
- **Notice dates** for these trades could not be matched to the cached HOSE feed; the sample check is edge 5's.
- **Survivorship** and the adjusted-price proxy before 2024-07-22: as edge 5.

Stock dividends and bonus shares: -0.12% a month. 5 sessions: +0.04%. 20 sessions: 16 trades, too few.
A separate agent rebuilt it from the rules: 166 trades, t = 0.14, KILL.
