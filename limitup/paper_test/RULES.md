# Paper test of the limit-up selling rule: rules (2026-12-30)

Written and pushed during the 30 December session, before any price from that day was read. No orders, no
broker, no schedule. It tests the frozen framework sale rule ([../framework/RULES.md](../framework/RULES.md))
on days that did not exist when the rule was chosen. No result is reported for 18 November to 29 December 2026.

## Cases

- **First signal date:** 2026-12-30.
- **Case:** a HOSE stock closes at its ceiling on signal date t (volume > 0), and the median matched value of its
  previous 20 sessions (t excluded) is at least VND 10 billion. HOSE, ceiling and reference price as in
  [../RULES.md](../RULES.md) amendment 1. Every such stock-day is a case; nobody has to hold it.
- **Moved from HNX:** a stock whose limits were on the 10% band (ceiling/floor between 1.18 and 1.28) in more
  than half of its last 20 rows before 2026-12-28. Logged and shown apart. **Not in the verdict.**

## Sale

- Order: VND 10m at the ceiling close, rounded down to lots of 100. **This decides.** VND 50m is also reported.
  A stock too dear for one lot is counted and left out.
- First session after t on which the stock trades and is not locked at the floor all day (high <= floor).
- ATO; the part above 10% of the 09:15 minute bar is sold at up to 10% of each later minute's volume until
  09:29 (minute close); what is left is sold at the next traded minute.
- **Fits:** the whole order is sold by 09:29 on the first session after t. A halt, a floor lock or no trade that
  day means it did not fit.

## Measure

Percent per case, against the ceiling close:

- **Decides:** `(1 - 0.0025) * H - m`, where H is the sale price over the ceiling close (exchange reference
  adjusts dividends and rights) and m is VN-Index open on the sale day over VN-Index close on t, minus 1.
- Also: **open only** (daily open); **09:15-09:29** volume-weighted minute closes (same sale day); **next close**
  (close of the first session after t that trades); **5-session hold** (close of the 5th market session after t,
  or the next traded one). The last two subtract the VN-Index close-to-close move to the same day.
- Mean over cases; standard error clustered by signal date.

## Verdict: one only

- A **signal date** is a date with at least one case in the verdict set.
- The verdict is taken on the first 60 signal dates, once their sales are done. If 60 are not reached by
  2027-06-30, it is taken on all signal dates up to then. Fewer than 30 by then: **NOT ENOUGH DATA**.
- **FAILS:** mean of the deciding measure (10m) is zero or below.
- **HOLDS UP:** mean at least +1.0%, t at least 2, and the 10m order fits in at least 90% of cases.
- **WEAKER:** anything else.
- At 30 signal dates the command reports progress (counts) only. It shows no mean before the verdict.
- No tuning. These rules do not change after the first run.

## Data and bookkeeping

- Source: VCI (daily price history, 1-minute bars, VN-Index), which the earlier work used. Every run rebuilds the
  log from the first signal date. A day is used only after 15:30 Vietnam time, when the session is over.
- Anything the source does not return is listed as missing, never skipped silently. A sale with no minute data
  stays open; after 10 sessions it is left out of the mean, counted as not fitting, and listed.
- A sale still not done 20 sessions after t is marked at the last close and listed.
- The per-case log, prices and volumes stay on this machine (gitignored). Git gets the rules, code, tests and a
  status file: counts, failures and a hash of the finished rows. A changed hash for the same finished rows means
  the source revised its history, and is reported.

## Amendment 1 (2026-12-30, before the close of the first signal date; no case existed)

- **Sale cost: 0.127%** (0.027% brokerage with the exchange fee included, plus the 0.1% sales tax) replaces 0.25%
  in every measure, including the deciding one. Asked for by the owner: use the cheapest trading cost available.
- **This makes the test slightly easier to pass**, by about 0.12 points on the mean. The +1.0% bar and every other
  rule are unchanged.
- The deciding measure is also reported at the old 0.25% cost. That figure does not decide.
- The 0.027% rate was supplied as DNSE's and VPBankS's published fee. It was not confirmed here from a broker's own
  page.

## Amendment 2 (2026-12-30, before the close of the first signal date; no case existed)

- **Moved from HNX** is now the 299 names in [moved_from_hnx.txt](moved_from_hnx.txt), replacing the price-band test
  above, which missed some stocks under VND 5,000. The list was supplied as the press list under Decision
  122/QD-SGDCKVN; it was not checked here against the decision itself.
- **Correction to amendment 1:** the lower cost eases the test by **under 0.01 points**, not 0.12. The deciding
  measure is `(1 - cost) * H - m`, so the cost scales the price difference H (a few percent), not the whole sale.

## Amendment 3 (2026-12-31): how data is fetched, nothing else

Cases, sale rule, costs, pass marks and dates are unchanged. No case had been logged.

- Every Vietcap request (daily rows, minute bars, VN-Index, symbol list), retries included, goes one at a time with at
  least 10 seconds after the previous one. A refusal (HTTP 401, 403, 429) stops the run.
- **Daily run:** HOSE stocks (and listed HNX movers) with a 20-session median traded value of at least VND 5bn at the
  last full scan, plus every stock with a saved case. The first list is seeded from the snapshot through 2026-11-17.
- **Full scan:** every listed stock, on Fridays after the close (also when there is no list or the last full scan is
  8 or more days old). The log is rebuilt from the first signal date each run, so it picks up what a daily run missed.
  A case found late this way counts like any other.
- **The verdict is taken only on a full scan** without fetch failures. Row hashes are recorded and compared only on
  full scans. Stocks left out of a daily run are not reported as missing.
- A stock that was below VND 5bn at the last full scan and jumps above VND 10bn in the following days is seen only at
  the next full scan.
