"""E1VFVN30 daily close and volume from VCI (one request), cut at 2026-11-17. Cache data/price.csv."""
import sys
from pathlib import Path
import pandas as pd
import requests
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
import fetch_vci_direct as F  # noqa: E402

r = requests.post(F.URL, headers=F.HEADERS, timeout=60, json={"timeFrame": "ONE_DAY", "symbols": ["E1VFVN30"],
                  "to": 1794873600, "countBack": 6000})
r.raise_for_status()
j = r.json()
d = (j["data"] if isinstance(j, dict) else j)[0]
t = pd.to_datetime(pd.Series(d["t"]).astype(int), unit="s") + pd.Timedelta(hours=7)
p = pd.DataFrame({"date": t.dt.strftime("%Y-%m-%d"), "close": d["c"], "volume": d["v"]})
p = p[p.date <= "2026-11-17"]
p.to_csv(HERE / "data" / "price.csv", index=False)
ret = p.close.pct_change()
print(len(p), p.date.iloc[0], p.date.iloc[-1], "daily moves beyond 7.5%:", p.date[ret.abs() > 0.075].tolist())
