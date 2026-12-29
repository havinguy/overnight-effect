"""Download VCI daily bars (capped at DATA_CAP) into vn30f_tet/data/ (gitignored). No auth, read only."""
import datetime as dt
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from data_cap import DATA_CAP                      # noqa: E402
from fetch_vci_direct import fetch, fetch_raw_json, parse, VCIDirectError  # noqa: E402

CAP_TS = int(dt.datetime.fromisoformat(DATA_CAP + "T23:00:00+07:00").timestamp())


def get(symbol, n=10000):
    df = fetch(symbol, n, to=CAP_TS)
    return df[df["date"] <= DATA_CAP]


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
