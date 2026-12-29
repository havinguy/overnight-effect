"""Data checks that use no strategy return: coverage, vendor agreement, share counts against an independent record."""
import json
import numpy as np
import pandas as pd
from common import DATA, ROOT
from panel import load, vci, capital_rows, DATA_CAP
from study import build

P = load()
F, signals, cov = build(P)
cal = P["cal"]
out = {"codes_with_hose_history": len(P["codes"]) + len(P["missing"]), "codes_missing_prices": P["missing"]}
gone = {x["code"].strip() for x in json.load(open(DATA / "hose_cancel.json")) if x.get("code")}
listed = {x["code"].strip() for x in json.load(open(DATA / "hose_listed.json")) if x.get("code")}
dead = [c for c in P["codes"] if c in gone and c not in listed]
out["delisted_from_hose_in_panel"] = len(dead)

# 1. VCI volume and price moves against HOSE's own unadjusted record
vol_n = vol_ok = ret_n = ret_ok = 0
for c in P["codes"]:
    p = vci(DATA / "vci" / f"{c}.json")
    h = json.load(open(DATA / "hose" / f"{c}.json"))
    for half in h["halves"].values():
        rows = sorted(half["rows"], key=lambda r: r["date"])
        prev = None
        for r in rows:
            d = pd.Timestamp(r["date"])
            if d > pd.Timestamp(DATA_CAP) or d not in p.index or not r["mainVolume"]:
                prev = None
                continue
            vol_n += 1
            vol_ok += abs(p.at[d, "v"] - r["mainVolume"]) <= 0.01 * r["mainVolume"]
            if prev is not None and p.index.get_loc(d) == p.index.get_loc(prev[0]) + 1:
                raw = r["closePrice"] / prev[1] - 1
                adj = p.at[d, "c"] / p.at[prev[0], "c"] - 1
                ret_n += 1
                ret_ok += abs(raw - adj) < 0.002
            prev = (d, r["closePrice"])
out["volume_match_within_1pct"] = [int(vol_ok), vol_n]
out["daily_return_match_within_0.2pt"] = [int(ret_ok), ret_n]

# 2. paid-in capital: CafeF against Vietcap, same quarter
n = ok = 0
for c in P["codes"]:
    f1, f2 = DATA / "cdkt" / f"{c}.json", DATA / "bs" / f"{c}.json"
    if f1.exists() and f2.exists():
        a = {(x["year"], x["q"]): x["cap"] for x in json.load(open(f1))}
        for x in json.load(open(f2))["quarters"]:
            k = (x["yearReport"], x["lengthReport"])
            if a.get(k) and x.get("bsa80"):
                n += 1
                ok += abs(a[k] / x["bsa80"] - 1) < 0.01
out["capital_cafef_vs_vietcap_within_1pct"] = [ok, n]

# 3. share counts used by the study against the project's VN30 point-in-time index files (independent, HOSE-published)
pit = pd.read_csv(ROOT.parent / "data" / "vn30_pit_membership.csv")
pit = pit[pit["source"] == "pdf"]
diff = []
for r in pit.itertuples():
    d = pd.Timestamp(r.effective_date)
    rows = capital_rows(r.ticker, DATA)
    sh = None
    for end, pub, s in rows:
        if pub <= d and (d - end).days <= 450:
            sh = s
    if sh:
        diff.append(sh / r.shares - 1)
diff = np.array(diff)
out["shares_vs_vn30_index_files"] = {"n": len(diff), "within_1pct": float((np.abs(diff) < 0.01).mean()),
                                     "stale_lower": float((diff < -0.01).mean()), "higher": float((diff > 0.01).mean()),
                                     "median_diff": float(np.median(diff)), "p05": float(np.percentile(diff, 5))}
out["first_signal"] = str(cal[signals[0]].date())
out["share_coverage_min_after_start"] = float(min(cov[s] for s in signals))
(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / "data_check.json").write_text(json.dumps(out, indent=1, default=float))
print(json.dumps({k: v for k, v in out.items() if k != "codes_missing_prices"}, indent=1, default=float))
print("missing", len(P["missing"]), [m["code"] for m in P["missing"]][:40])
