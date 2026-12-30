"""Download the three VCI series (capped at DATA_CAP) into data/ (gitignored)."""
import datetime as dt
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from data_cap import DATA_CAP            # noqa: E402
from fetch_vci_direct import fetch       # noqa: E402

to = int(dt.datetime.fromisoformat(DATA_CAP + "T23:00:00+07:00").timestamp())
(HERE / "data").mkdir(exist_ok=True)
for sym in ("VNINDEX", "VN30F1M", "VN30F2M"):
    df = fetch(sym, 10000, to=to)
    df[df.date <= DATA_CAP].to_csv(HERE / "data" / f"{sym}.csv", index=False)
    print(sym, len(df))
