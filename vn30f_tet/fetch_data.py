"""Download VCI daily bars (capped at DATA_CAP) into vn30f_tet/data/ (gitignored). No auth, read only."""
import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from data_cap import DATA_CAP                      # noqa: E402
from fetch_vci_direct import fetch, fetch_raw_json, parse, VCIDirectError  # noqa: E402

CAP_TS = int(dt.datetime.fromisoformat(DATA_CAP + "T23:00:00+07:00").timestamp())


def get(symbol, n=10000):
    df = fetch(symbol, n, to=CAP_TS)
    return df[df["date"] <= DATA_CAP]


def prepend_cafef(path):
    """VN-Index closes before VCI's first bar, from CafeF (free). Calendar and close only."""
    rows = []
    for year in range(2000, 2005):                  # the endpoint caps one query at about a year
        for page in range(1, 40):
            j = requests.get("https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx",
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=60,
                             params=dict(Symbol="VNINDEX", StartDate=f"01/01/{year}", EndDate=f"12/31/{year}",
                                         PageIndex=page, PageSize=100)).json()["Data"]["Data"]
            if not j:
                break
            rows += j
    c = pd.DataFrame(rows)
    c = pd.DataFrame(dict(date=pd.to_datetime(c.Ngay, format="%d/%m/%Y"), close=c.GiaDongCua.astype(float)))
    c = c.drop_duplicates("date").sort_values("date")
    v = pd.read_csv(path, parse_dates=["date"])
    m = c.merge(v[["date", "close"]], on="date", suffixes=("_cafef", "_vci"))
    print(f"CafeF vs VCI overlap {len(m)}, >5bp mismatches "
          f"{((m.close_cafef / m.close_vci - 1).abs() > 5e-4).sum()}")
    old = c[c.date < v.date.min()]
    pd.concat([old, v]).to_csv(path, index=False)
    print(f"prepended {len(old)} bars from {old.date.min().date()}")


if __name__ == "__main__":
    out = HERE / "data"
    out.mkdir(exist_ok=True)
    for sym in sys.argv[1:] or ["VNINDEX", "VN30", "VN30F1M", "VN30F2M"]:
        try:
            df = get(sym)
        except (VCIDirectError, ValueError) as e:
            print(f"{sym}: FAILED {e}")
            continue
        df.to_csv(out / f"{sym}.csv", index=False)
        print(f"{sym}: {len(df)} bars {df.date.min().date()} .. {df.date.max().date()}")
    if len(sys.argv) == 1:
        prepend_cafef(out / "VNINDEX.csv")
