"""Book-to-market exactly as in RULES.md. A signal at row s uses nothing public after cal[s]."""
import json
import numpy as np
import pandas as pd
from common import DATA, ROOT
from engine import FLOOR

ST = ROOT / "data" / "statements_20261230"
FIN = json.load(open(ROOT / "results" / "sectors.json"))["financial"]
# Quarters by which financial year Y ends after 31 December of Y, for firms known not to use the calendar year.
# SBT, LSS and NHS: July-June, labelled by the starting year (NHS assumed, which can only delay its accounts). HSG: October-September, labelled by the ending year.
OFFSET = {"SBT": 2, "LSS": 2, "NHS": 2, "HSG": -1}


def layout(code, d):
    if any("411.1" in r for r in d["cdkt"].values()) and any(r.get("HDKD_46") is not None for r in d["lctt"].values()):
        return "broker"
    return "bank" if FIN.get(code) == "8300" else "ordinary"


FIELDS = {"ordinary": ("410", "429", "411"), "broker": ("410", "418", "411.1"), "bank": ("500", "700", "411")}


def accounts(code, data=DATA):
    """[{end, public, equity (parent), shares}] per financial year with a balance sheet."""
    f = ST / f"{code}.json"
    if not f.exists():
        return []
    d = json.load(open(f))
    if not d["cdkt"]:
        return []
    eq, nci, cap = FIELDS[layout(code, d)]
    pub = {}
    b = data / "bs" / f"{code}.json"
    if b.exists():
        for x in json.load(open(b)).get("years", []):
            if x.get("yearReport") and x.get("publicDate"):
                pub[int(x["yearReport"])] = pd.Timestamp(x["publicDate"][:10])
    out = []
    for y, row in sorted(d["cdkt"].items()):
        y = int(y)
        if y < 2005 or not row.get(eq) or not row.get(cap):
            continue
        end = pd.Timestamp(y, 12, 31) + pd.offsets.MonthEnd(3 * OFFSET.get(code, 0)) if OFFSET.get(code) else pd.Timestamp(y, 12, 31)
        public = pub.get(y)
        if public is None or public < end:
            public = end + pd.Timedelta(days=120)
        parent = row[eq] - max(row.get(nci) or 0, 0)
        out.append({"year": y, "end": end, "public": public, "equity": parent, "shares": row[cap] / 10_000})
    return out


def liquid(P, s):
    """Rules 1-3 of the earlier studies."""
    cal, codes, meta = P["cal"], P["codes"], P["meta"]
    day, el = cal[s], []
    if s < 252:
        return el
    c60, v60 = P["c"][s - 59:s + 1], P["v"][s - 59:s + 1]
    traded = (v60 > 0).sum(0)
    for j, code in enumerate(codes):
        m = meta[code]
        if not (m["first"] <= day <= m["last"]) or traded[j] < 40 or m["first_price"] > cal[s - 251]:
            continue
        k = sample(m, day)
        if k is None:
            continue
        if np.median(np.nan_to_num(c60[:, j]) * v60[:, j]) * k >= FLOOR:
            el.append(j)
    return el


def sample(m, day):
    """Latest HOSE raw/adjusted factor dated on or before `day`."""
    k = None
    for d, val in m["k"]:
        if d > day:
            break
        k = (d, val)
    return None if k is None else k[1]


def factor_at(m, day):
    """The factor for a balance-sheet date: the latest sample dated on or before it and no older than 200 days."""
    k = None
    for d, val in m["k"]:
        if d > day:
            break
        if (day - d).days <= 200:
            k = val
    return k


def book_to_market(P, j, s, acc):
    """(value, reason). Market value at s = shares at the balance date x raw/adjusted factor at that date x adjusted close(s),
    so later splits and stock dividends cancel out."""
    day = P["cal"][s]
    best = None
    for a in acc[j]:
        if a["public"] <= day and a["end"] > day - pd.DateOffset(months=30) and (best is None or a["end"] > best["end"]):
            best = a
    if best is None:
        return None, "no public balance sheet within 30 months"
    k = factor_at(P["meta"][P["codes"][j]], best["end"])
    if k is None:
        return None, "no HOSE price at the balance date"
    col = P["c"][max(s - 59, 0):s + 1, j]
    col = col[~np.isnan(col)]
    if not len(col):
        return None, "no recent price"
    if best["equity"] <= 0:
        return None, "negative book equity"
    return best["equity"] / (best["shares"] * k * col[-1]), "ok"
