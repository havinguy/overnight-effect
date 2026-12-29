"""Features per month-end, sample start, and the signal calendar (RULES.md 'Sample')."""
import numpy as np
import pandas as pd
from engine import features, eligible, month_ends


def build(P):
    ends = [s for s in month_ends(P["cal"]) if P["cal"][s] >= pd.Timestamp("2012-12-01")]
    F = {s: features(P, s) for s in ends}
    cov = pd.Series({s: (len(eligible(F[s])) / F[s]["ok"].sum() if F[s]["ok"].sum() else 0.0) for s in ends})
    bad = [s for s in ends if cov[s] < 0.90]
    start = [s for s in ends if not bad or s > max(bad)]
    # a signal is usable only if its own trade date and the next one both lie inside the data
    T = len(P["cal"])
    if not start:
        raise SystemExit("share coverage never reaches 90%: the data cannot support the test")
    signals = [s for s in start if s + 1 < T]
    return F, signals, cov
