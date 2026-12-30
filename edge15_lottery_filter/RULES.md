# Pre-registered rules: avoid lottery stocks (a filter), HOSE

Written, committed and pushed before any return of this filter was computed. Later changes: dated, at the bottom, saying
whether returns had been seen.

## Question
Does dropping "lottery" stocks from an equal-weight basket of liquid HOSE stocks beat keeping them, after costs?

## Source claims
- Low nominal price: Hoang et al. (2020) is cited as "cheap-priced stocks are overvalued and reverse". **Its abstract (the only
  part seen) says the opposite:** on HOSE, June 2009 to March 2018, cheaper stocks earned **higher** subsequent abnormal returns.
- "3+ limit-up days in a month earn 0.69% less the next month" (a public replication, 2017-2026): not read, unverified.
- An older study found the opposite sign for large daily gains: not identified or read.

## Already seen on this sample (not fresh)
Earlier projects on the same universe and prices (2012-2026): liquid losers kept lagging; cheap price-to-book stocks trailed;
a near-52-week-high basket led until late 2019; equal weight about 8% a year. These lean towards low-priced stocks doing
badly. No limit-up count or nominal-price filter has been tested.

## Universe, at the last session of each month s
HOSE member; >= 252 sessions since first price; traded >= 40 of the last 60; median daily matched value over 60 sessions
>= VND 1 billion (raw price = adjusted x HOSE raw/adjusted factor from a half-year sample dated <= s). Delisted names kept.

## The filter
**Main rule (limit-up only):** drop a stock with **3 or more limit-up closes in the last 21 sessions**. A limit-up close: daily
adjusted return >= +6.5% and close at the day's high (>= +4.5% before 2013-01-15, when the limit was 5%).

**Why the price part is not in the main rule:** the brief says to use unadjusted prices for it. Month-end unadjusted closes are
not stored (only twice a year), so per the brief the limit-up part alone is the main rule. Information only: the lowest fifth
by *reconstructed* price (adjusted x latest half-year factor, wrong after a split or stock dividend since that sample), alone
and combined with the limit-up part.

## Comparison and trading
Equal weight of the filtered universe against equal weight of the full universe, both rebalanced monthly, both paying their
own trades. Trade at the close of the next session; price limits, retries, T+2, suspensions, delisting and -100% write-off of
never-again-traded names as in the earlier projects. Sale money reused once settled (buys 2 sessions after sales).
**Cost: 2.7 bp on buys, 12.7 bp on sales** (15.4 bp round trip). Slippage: none, as in the earlier basket studies.

## Pass (all four), otherwise KILL
1. Mean monthly (filtered net - full net) > 0 with Newey-West t >= 2 (lag floor(4 (T/100)^(2/9))).
2. Positive in both halves (split at the middle month).
3. Positive at 40 bp round trip (20 / 20).
4. Positive without its best 5 months.
No tuning after a fail. Data stops at 2026-11-17.

## Information only
Each filter alone and combined; return of the dropped stocks; how often a stock is dropped; overlap with a limit-up selling
rule. (The rule being paper tested was not given to this session, so only the overlap is described.)
