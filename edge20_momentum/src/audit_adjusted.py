"""Audit, not part of the verdict: repeat the main rules on VCI's own adjusted closes (the edge-15 kind of series)
and on exchange-reference / vendor-reference / unadjusted chains. Needs SNAPSHOT/vci_adj/<CODE>.csv.gz (date, close).

Writes ../results/audit_adjusted.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

import panel
import run as R
from engine import month_ends, simulate

OUT = Path(__file__).resolve().parent.parent / "results"


def with_series(P, kind):
    """Replace adjusted closes (and scale open/high/low with them); names without a series keep the registered one."""
    cal, C = P["cal"], P["c"].copy()
    used = 0
    for j, code in enumerate(P["codes"]):
        if kind == "vci":
            a = pd.read_csv(panel.SNAP / "vci_adj" / f"{code}.csv.gz")
            if not len(a):
                continue
            s = a.set_index(pd.DatetimeIndex(a.date)).close
            s = s[~s.index.duplicated()].reindex(cal)
        else:
            d = pd.read_csv(panel.SNAP / "strategy_input" / "prices" / f"{code}.csv.gz")
            d = d[(d.date <= panel.CUT) & (d.volume > 0) & (d.close > 0)].sort_values("date").drop_duplicates("date")
            x = d.close.to_numpy(float)
            if kind == "vendor":
                base = np.where(d.ref > 0, d.ref, d.close.shift().fillna(d.close))
                x = x[0] * np.cumprod(np.where(np.arange(len(d)) == 0, 1.0, x / base))
            s = pd.Series(x, index=pd.DatetimeIndex(d.date)).reindex(cal)
        col = np.where(np.isfinite(C[:, j]), s.to_numpy(float), np.nan)
        traded = np.isfinite(C[:, j])
        col[traded] = pd.Series(col[traded]).ffill().bfill().to_numpy()
        C[:, j] = col
        used += 1
    k = C / P["c"]
    return {**P, "c": C, "h": P["h"] * k, "l": P["l"] * k, "o": P["o"] * k}, used


def main():
    base = panel.load()
    rows = []
    for name, kind in (("registered (exchange reference)", None), ("VCI adjusted close", "vci"),
                       ("vendor reference field", "vendor"), ("unadjusted prices", "raw")):
        P, used = (base, len(base["codes"])) if kind is None else with_series(base, kind)
        if kind == "vci":
            a, b = base["c"], P["c"]
            with np.errstate(all="ignore"):
                ra, rb = a[1:] / pd.DataFrame(a).ffill().to_numpy()[:-1] - 1, b[1:] / pd.DataFrame(b).ffill().to_numpy()[:-1] - 1
            ok = np.isfinite(ra) & np.isfinite(rb)
            print("daily returns differing from VCI adjusted by > 0.5 point:", round(float((np.abs(ra - rb)[ok] > 0.005).mean()), 4),
                  "| mean daily return bp: registered", round(float(ra[ok].mean() * 1e4), 2), "VCI", round(float(rb[ok].mean() * 1e4), 2))
        rows.append({"price series": name, "codes_using_it": used, **R.audit_row(P)})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "audit_adjusted.csv", index=False, float_format="%.6f")
    print(df.T.to_string())


if __name__ == "__main__":
    main()
