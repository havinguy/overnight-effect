"""Coverage only: no return is read. Run before RULES.md was committed."""
import collections
import numpy as np
import pandas as pd
from common import ROOT
from engine import month_ends
from panel import load
from value import accounts, liquid, book_to_market

if __name__ == "__main__":
    P = load()
    acc = {j: accounts(c) for j, c in enumerate(P["codes"])}
    rows = []
    for s in month_ends(P["cal"]):
        if P["cal"][s].month != 5 or P["cal"][s].year < 2012:
            continue
        el = liquid(P, s)
        why = collections.Counter(book_to_market(P, j, s, acc)[1] for j in el)
        bm = [v for v in (book_to_market(P, j, s, acc)[0] for j in el) if v]
        rows.append({"signal": str(P["cal"][s].date()), "liquid": len(el), "usable": why["ok"],
                     "share": why["ok"] / len(el) if el else 0, "median_price_to_book": float(1 / np.median(bm)) if bm else None,
                     **{k: v for k, v in why.items() if k != "ok"}})
    df = pd.DataFrame(rows).fillna(0)
    df.to_csv(ROOT / "results" / "coverage.csv", index=False, float_format="%.3f")
    print(df.to_string(index=False))
