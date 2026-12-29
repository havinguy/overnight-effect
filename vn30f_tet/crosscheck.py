"""Second source (VNDirect dchart) and committed results/ files vs the VCI download. Data check only."""
import datetime as dt
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results"
UA = {"User-Agent": "Mozilla/5.0"}


def vnd(sym):
    j = requests.get("https://dchart-api.vndirect.com.vn/dchart/history", headers=UA, timeout=60, params=dict(
        resolution="D", symbol=sym, **{"from": 946684800, "to": 1794934800})).json()
    d = pd.to_datetime(j["t"], unit="s", utc=True).tz_convert("Asia/Ho_Chi_Minh").tz_localize(None).normalize()
    s = pd.Series([float(x) for x in j["c"]], index=d).sort_index()
    return s[s.index <= "2026-11-17"]


def compare(name, a, b):
    k = a.index.intersection(b.index)
    bad = k[(a[k] / b[k] - 1).abs() > 5e-4]
    only_a = a.index.difference(b.index)
    only_b = b.index[(b.index >= a.index.min()) & (b.index <= a.index.max())].difference(a.index)
    print(f"{name}: overlap {len(k)}, close mismatches >5bp {len(bad)}, only first {len(only_a)}, only second {len(only_b)}")
    return bad, only_a, only_b


if __name__ == "__main__":
    out = []
    for sym in ["VNINDEX", "VN30", "VN30F1M", "VN30F2M"]:
        v = pd.read_csv(HERE / "data" / f"{sym}.csv", parse_dates=["date"]).set_index("date")["close"]
        try:
            w = vnd(sym)
            w.rename_axis("date").rename("close").to_csv(HERE / "data" / f"vndirect_{sym}.csv")
            print(sym, "vndirect", w.index.min().date(), w.index.max().date(), len(w))
            bad, oa, ob = compare(f"VCI vs VNDirect {sym}", v, w)
            out += [dict(check=f"{sym} VCI-vs-VNDirect", date=d.date(), kind="close_mismatch", diff_bp=(v[d] / w[d] - 1) * 1e4) for d in bad]
            out += [dict(check=f"{sym} VCI-vs-VNDirect", date=d.date(), kind="only_vci") for d in oa[oa >= w.index.min()]]
            out += [dict(check=f"{sym} VCI-vs-VNDirect", date=d.date(), kind="only_vndirect") for d in ob]
        except Exception as e:  # noqa: BLE001
            print(sym, "vndirect FAILED", e)
        f = {"VNINDEX": "VNINDEX_decomposed.csv", "VN30": "VN30_decomposed.csv",
             "VN30F1M": "level_c_equity_curves.csv"}.get(sym)
        if f:
            r = pd.read_csv(RES / f, parse_dates=["date"]).set_index("date")["close"]
            bad, oa, ob = compare(f"VCI vs committed {f}", v[v.index >= r.index.min()], r)
            out += [dict(check=f"{sym} VCI-vs-committed", date=d.date(), kind="close_mismatch", diff_bp=(v[d] / r[d] - 1) * 1e4) for d in bad]
            out += [dict(check=f"{sym} VCI-vs-committed", date=d.date(), kind="only_vci") for d in oa]
            out += [dict(check=f"{sym} VCI-vs-committed", date=d.date(), kind="only_committed") for d in ob]
    (HERE / "results").mkdir(exist_ok=True)
    pd.DataFrame(out).to_csv(HERE / "results" / "data_mismatches.csv", index=False, float_format="%.1f")
