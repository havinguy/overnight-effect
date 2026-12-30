# 3. Market regime: **DROP**

**Condition:** sell the morning after a ceiling close when the regime filter's state that day is bear
(`claude/vnindex-regime-filter`, committed daily series); keep to month-end when bull.

| | value |
|---|---|
| Triggered positions, 2018-08 to 2026-10 | 3,165 (1,307 sell, 1,858 keep) |
| Gain over always keeping (**decides**) | **-103 bp, t -1.60** |
| First / second half | -83 bp / -128 bp |
| At 30 and 40 bp round trip | -103 bp |
| Against always selling | -27 bp, t -0.4 |

Selling in bear states did worse than keeping. This is not evidence that the opposite rule works: t is -1.6, and
turning the condition round after seeing it would be tuning.

**Checks.** Blind rebuild: identical (-103.4 bp, t -1.60), DROP. It read the filter's code and found no look-ahead
in the state for day t; it did not refit the model.

**Limits.** The source filter itself was KILL. History already seen. Numbers: `results/regime.csv`.
