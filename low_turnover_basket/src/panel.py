"""Load a snapshot into date x code matrices. Everything at row t is usable at the close of t, except HOSE `last`,
which the engine only reads for t > last (the stock has already left)."""
import datetime as dt, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from common import DATA, ROOT

sys.path.insert(0, str(ROOT.parent / "src"))
from data_cap import DATA_CAP  # noqa: E402  (project data boundary)

VN = dt.timezone(dt.timedelta(hours=7))


def vci(path):
    d = json.load(open(path))
    if not d.get("t"):
        return None
    idx = pd.to_datetime([dt.datetime.fromtimestamp(int(t), VN).date() for t in d["t"]])
    df = pd.DataFrame({k: np.asarray(d[k], float) for k in "ohlcv"}, index=idx)
    return df[~df.index.duplicated(keep="last")].sort_index()


def capital_rows(code, data):
    """[(period_end, public_date, shares)] ascending by period end; bad values cleaned with past values only."""
    rows = {}
    f = data / "cdkt" / f"{code}.json"
    if f.exists():
        for x in json.load(open(f)):
            if 1 <= x["q"] <= 4:
                end = pd.Timestamp(x["year"], 3 * x["q"], 1) + pd.offsets.MonthEnd(0)
                rows[end] = (end + pd.Timedelta(days=90), x["cap"])
    f = data / "bs" / f"{code}.json"
    if f.exists():
        j = json.load(open(f))
        for kind in ("years", "quarters"):              # quarters win where both exist
            for x in j.get(kind, []):
                q = x.get("lengthReport") if kind == "quarters" else 4
                if not x.get("yearReport") or q not in (1, 2, 3, 4):
                    continue
                end = pd.Timestamp(int(x["yearReport"]), 3 * q, 1) + pd.offsets.MonthEnd(0)
                pub = pd.Timestamp(x["publicDate"][:10]) if x.get("publicDate") else None
                if pub is None or pub < end:
                    pub = end + pd.Timedelta(days=90 if kind == "quarters" else 120)
                cap = x.get("bsa80") or x.get("bsa175")
                if cap and cap > 0:
                    rows[end] = (pub, cap)
    out, prev = [], None
    for end in sorted(rows):
        pub, cap = rows[end]
        if not cap or cap <= 0:
            continue
        if prev and cap < 0.5 * prev:
            cap = prev
        prev = cap
        out.append((end, pub, cap / 10_000))
    return out


def load(data: Path = DATA, end: str = DATA_CAP):
    codes = json.load(open(data / "codes.json"))
    ix = vci(data / "vci" / "VNINDEX.json")
    ix = ix[ix.index <= end]
    cal = ix.index[ix.index >= "2010-01-01"]
    cols, keep, meta, missing = {k: [] for k in "ohlcv"}, [], {}, []
    for c in codes:
        hf = data / "hose" / f"{c}.json"
        if not hf.exists():
            raise SystemExit(f"HOSE record not downloaded for {c}")
        h = json.load(open(hf))
        if not h["total"] or h["first"] > end:
            continue
        p = vci(data / "vci" / f"{c}.json") if (data / "vci" / f"{c}.json").exists() else None
        if p is not None:
            p = p[p.index <= end]
        if p is None or p.empty:
            missing.append({"code": c, "hose_first": h["first"], "hose_last": h["last"]})
            continue
        r = p.reindex(cal)
        r["v"] = r["v"].fillna(0.0)
        first_price = p.index[0]
        samples = []                                      # (date, k = HOSE raw close / VCI adjusted close)
        for half in h["halves"].values():
            best = None
            for x in half["rows"]:
                d = pd.Timestamp(x["date"])
                if d in p.index and x.get("closePrice") and (x.get("mainVolume") or 0) > 0 and d <= pd.Timestamp(end):
                    if best is None or d > best[0]:
                        best = (d, x["closePrice"] / p.at[d, "c"])
            if best:
                samples.append(best)
        for k in "ohlcv":
            cols[k].append(r[k].to_numpy())
        keep.append(c)
        meta[c] = {"first": pd.Timestamp(h["first"]), "last": pd.Timestamp(h["last"]), "first_price": first_price,
                   "k": sorted(samples), "cap": capital_rows(c, data)}
    M = {k: np.column_stack(v) for k, v in cols.items()}
    return {"cal": cal, "codes": keep, "meta": meta, "index": ix["c"].reindex(cal).to_numpy(), "missing": missing, **M}
