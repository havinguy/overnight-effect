# 1. Past losers: **DROP**

**Condition:** sell the morning after a ceiling close only if the stock is in a live 10-name loser cohort
(`claude/loser-basket`); otherwise keep to month-end.

| | value |
|---|---|
| Triggered positions | 4,014 (427 sell, 3,587 keep) |
| Gain over always keeping (**decides**) | **+10.9 bp, t 1.17** (needed 2.7) |
| First / second half | +32.8 bp / +4.7 bp |
| At 30 and 40 bp round trip | unchanged, +10.9 bp |
| Against always selling | +57 bp, t 0.8 |

It fails only the t bar. Losers that hit the ceiling are not shown to be the ones worth selling.

**Checks.** Blind rebuild from the rules: DROP, +9.8 bp, t 1.04, 428 sell cases. No look-ahead found in the
condition (cohorts are fixed before day t). The rebuild did not audit the framework positions, which were checked
in the framework work.

**Limits.** History already seen. The mean is over all positions, so it is small by construction when few sell.
Numbers: `results/losers.csv`.
