# Fill test at VND 40m and 50m: plan (2026-12-29)

Committed before any number at these sizes was computed. It adds to [VALIDATION.md](VALIDATION.md) and does not
change that verdict. **Not a blind test:** a post hoc run had already shown that the 09:15-09:29 window holds
more volume than the 09:15 bar (at VND 0.1bn and up). Minute bars cannot prove that a real order fills.

## Data and sizing

Same 3,339 events (exit days 2023-09-11 to 2026-11-17) and minute files as Q1. No new download.
A position of V = VND 40m or 50m is `floor(V / (100 * raw ceiling close on day t))` board lots of 100 shares.
Events where that is zero lots are counted and excluded. Minute volumes are raw shares.

## Orders

1. **Whole, at the open:** all shares against the 09:15 bar (auction plus first-minute trades).
2. **Split over 09:15-09:29:** n = V / piece size (10m or 5m), capped at the number of lots; lots shared as
   evenly as possible; piece i (0..n-1) sent in minute 09:15 + floor(15 i / n).
3. **Split but all in the opening auction:** the same total size in the same auction, so it is the whole order.
   Shown for completeness, not counted as an improvement.

## Measures and pass marks

- **Fits:** the order, or a piece in its own minute, is at most 10% of the shares traded. A minute with no trade
  fails. For a split order, the event fits only if every piece fits.
- **Pass:** fits in at least 90% of events. **Fail:** under 75%. **Partly:** between. Shown for all events and
  for median daily value >= VND 10bn; the all-events figure decides.
- Descriptive, no mark: the share of events where the order or every piece is at most 100% of the minute's volume
  (at least that many shares did trade); exits that open at the ceiling against the rest; how often a piece size
  is under one lot; what the position rounds to.

## Price received (split orders)

Piece 0 at the 09:15 bar open (the auction price), later pieces at their minute's close; a minute with no trade
takes the next traded minute. Stricter version: later pieces at their minute's low. Both as a ratio to the 09:15
open, applied to the daily return, then the usual 0.25% costs and market move (still measured open to open).
**Price holds** if the mean gain over selling at the ceiling close is > 0, t >= 2 (clustered by date) and
mean - 10 bp > 0.
