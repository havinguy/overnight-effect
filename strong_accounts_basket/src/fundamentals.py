"""F-score per code and financial year, with the date it became public (RULES.md)."""
import json
import numpy as np
import pandas as pd
from common import DATA, ROOT

ST = ROOT / "data" / "statements_20261230"
QT = ROOT / "data" / "quarters_20261230"
FIN = json.load(open(ROOT / "results" / "sectors.json"))["financial"]


def layout(code, d):
    """Which CafeF template a firm files: bank, broker or ordinary (insurers use the ordinary balance-sheet codes)."""
    rows = d["cdkt"].values()
    if any("411.1" in r for r in rows) and any(r.get("HDKD_46") is not None for r in d["lctt"].values()):
        return "broker"
    if FIN.get(code) == "8300":
        return "bank"
    if FIN.get(code) == "8500":
        return "insurer"
    return "ordinary"


CODES = {"ordinary": {"ta": "270", "ni": "60", "cfo": "HDKD_20", "issue": "HDTC_31", "rev": "10", "eq": "410"},
         "insurer": {"ta": "270", "ni": "60", "cfo": "HDKD_20", "issue": "HDTC_31", "rev": "1", "eq": "410"},
         "broker": {"ta": "270", "ni": "200", "cfo": "HDKD_46", "issue": "HDTC_55", "rev": "20", "eq": "410"},
         "bank": {"ta": "300", "ni": "21", "cfo": "HDKD_27", "issue": "HDTC_40", "rev": "3", "eq": "500"}}


def year_end_offset(code, d, lay):
    """Quarters by which financial year Y ends after 31 December of Y."""
    f = QT / f"{code}.json"
    if not f.exists():
        return 0
    rev = CODES[lay]["rev"]
    q = {}
    for key, row in json.load(open(f)).items():
        y, n = (int(x) for x in key.split("-"))
        if 1 <= n <= 4 and row.get(rev) not in (None, 0):
            q[y * 4 + n - 1] = row[rev]
    err = {}
    for off in (0, -1, 1, -2, 2):
        e = []
        for y, row in d["kqkd"].items():
            a = row.get(rev)
            idx = [int(y) * 4 + k + off for k in range(4)]
            if a and all(i in q for i in idx):
                e.append(abs(sum(q[i] for i in idx) / a - 1))
        if len(e) >= 3:
            err[off] = float(np.median(e))
    if not err:
        return 0
    best = min(err, key=lambda k: (err[k], abs(k)))
    return best


def cash_flow_fields(row, c):
    """(operating cash flow, share-issue cash). Direct-method statements total operations in HDKD_9 and book share
    issues in HDTC_22; CafeF shows 0 under the indirect codes for them."""
    direct = (not row.get("HDKD_20") and row.get("HDKD_9") and c["cfo"] == "HDKD_20"
              and any(row.get(f"HDKD_{i}") not in (None, 0) for i in (2, 3, 4))
              and not any(row.get(f"HDKD_{i}") not in (None, 0) for i in range(10, 20)))
    if direct:
        return row.get("HDKD_9"), row.get("HDTC_22")
    return row.get(c["cfo"]), row.get(c["issue"])


def score(code, data=DATA, blank_is_missing=False):
    """[{year, end, public, f, cfo_ta, equity, n_missing}] for every scorable financial year."""
    f = ST / f"{code}.json"
    if not f.exists():
        return [], 0
    d = json.load(open(f))
    if not d["cdkt"]:
        return [], 0
    lay = layout(code, d)
    c = CODES[lay]
    off = year_end_offset(code, d, lay)
    pub = {}
    b = data / "bs" / f"{code}.json"
    if b.exists():
        for x in json.load(open(b)).get("years", []):
            if x.get("yearReport") and x.get("publicDate"):
                pub[int(x["yearReport"])] = pd.Timestamp(x["publicDate"][:10])
    get = lambda k, y, code_: (d[k].get(str(y)) or {}).get(code_)
    out = []
    for y in sorted(int(y) for y in d["cdkt"]):
        ta = [get("cdkt", y - i, c["ta"]) for i in range(3)]
        ni = [get("kqkd", y - i, c["ni"]) for i in range(2)]
        cfo, issue = cash_flow_fields(d["lctt"].get(str(y)) or {}, c)
        if blank_is_missing and cfo == 0:                        # CafeF writes a missing statement as zeros
            cfo = None
        if any(v is None or v <= 0 for v in ta) or any(v is None for v in ni) or cfo is None or (cfo == 0 and ni[0] == 0):
            continue
        roa, roa_prev = ni[0] / ta[1], ni[1] / ta[2]
        s = [roa > 0, cfo > 0, roa > roa_prev, cfo > ni[0]]
        lev = gm = cr = turn = None
        if lay == "ordinary" and code not in FIN:
            avg = [(ta[0] + ta[1]) / 2, (ta[1] + ta[2]) / 2]
            debt = [(get("cdkt", y - i, "338") or 0) + (get("cdkt", y - i, "339") or 0) for i in range(2)]
            lev = debt[0] / avg[0] < debt[1] / avg[1] - 1e-12
            ca = [get("cdkt", y - i, "100") for i in range(2)]
            cl = [get("cdkt", y - i, "310") for i in range(2)]
            if all(ca) and all(cl):
                cr = ca[0] / cl[0] > ca[1] / cl[1]
            sales = [get("kqkd", y - i, "10") for i in range(2)]
            gp = [get("kqkd", y - i, "20") for i in range(2)]
            if all(v and v > 0 for v in sales):
                turn = sales[0] / avg[0] > sales[1] / avg[1]
                if all(v is not None for v in gp):
                    gm = gp[0] / sales[0] > gp[1] / sales[1]
        eq_ok = None if issue is None else issue <= 0
        signals = s + [lev, cr, eq_ok, gm, turn]
        total = sum(0.5 if v is None else float(bool(v)) for v in signals)
        end = pd.Timestamp(y, 12, 31) + pd.offsets.MonthEnd(3 * off) if off else pd.Timestamp(y, 12, 31)
        public = pub.get(y)
        if public is None or public < end:
            public = end + pd.Timedelta(days=120)
        out.append({"year": y, "end": end, "public": public, "f": total, "cfo_ta": cfo / ta[1],
                    "equity": get("cdkt", y, c["eq"]), "n_missing": sum(v is None for v in signals), "offset": off})
    return out, off
