# 2. Low turnover near 52-week high: **DROP**

**Test:** the source basket (`claude/quirky-archimedes-2buvx1`, 20 stocks, monthly), with and without selling a
holding the morning after a ceiling close. 142 months from December 2014; 434 ceiling sales.

| mean monthly difference (15.4 bp costs, weights) | all | first half | second half |
|---|---|---|---|
| with rule - same basket without (**must pass**) | **-0.16%** (t -1.5) | -0.07% | -0.26% |
| with rule - equal weight (**must pass**) | **+0.39%** (t 0.8) | +0.80% | -0.03% |

At 30 and 40 bp: -0.18% and -0.19% against the plain basket; +0.34% and +0.30% against equal weight.

Yearly growth: with the rule 10.7%, without it 12.6%, equal weight 3.7%. At VND 50m with 100-share lots: 4.3% with
the rule, 5.2% without; over 2,000 buys could not afford one lot, so read these as information only.

**The selling rule made this basket worse.** It takes winners out until the next monthly rebalance.

**Checks**
- With the overlay off, the trading loop reproduces the source engine exactly (difference 0).
- Blind rebuild from the rules: DROP, -0.19% (t -1.8) and +0.35% (t 0.9). It started in December 2012 (166 months,
  520 ceiling sales), as the source did; mine starts in December 2014. The difference is how share coverage was
  counted; both give the same verdict.
- No look-ahead in the ceiling sale. The source's own conventions carry a little: its forced exit uses the last
  HOSE date, and share capital is today's version of past filings.

**Deviations and limits.** The source's 90% share-coverage rule, applied to this data, starts the sample in 2014
(CafeF has no capital figures for securities firms before late 2015). Prices and HOSE membership come from the
limit-up snapshot, not the source's. The source basket had itself failed its own test (KILL). History already seen.
Numbers: `results/basket_lowturn*.csv`.
