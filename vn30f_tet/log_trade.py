"""Fill the paper log by hand-entered prices; computes gross/net bp. Paper only.

  python3 vn30f_tet/log_trade.py 2027 --entry 1850.0 --exit 1870.5 [--worst 1840] [--note "..."]
Enter --entry on the entry day; run again with --exit on the exit day.
"""
import argparse
import csv
import datetime as dt
from pathlib import Path

LOG = Path(__file__).resolve().parent / "paper_log.csv"

ap = argparse.ArgumentParser()
ap.add_argument("year")
ap.add_argument("--entry", type=float)
ap.add_argument("--exit", type=float)
ap.add_argument("--worst", type=float)
ap.add_argument("--note")
a = ap.parse_args()
with LOG.open() as f:
    rows = list(csv.DictReader(f))
r = next(x for x in rows if x["tet_year"] == a.year)
if a.entry is not None:
    r["entry_close"], r["status"] = a.entry, "open"
    r["signal_logged_on"] = dt.date.today().isoformat()
if a.worst is not None:
    r["worst_close_between"] = a.worst
if a.note:
    r["slippage_note"] = a.note
if a.exit is not None:
    gross = (a.exit / float(r["entry_close"]) - 1) * 1e4
    r.update(exit_close=a.exit, gross_bp=f"{gross:.1f}", net_bp=f"{gross - float(r['cost_bp']):.1f}", status="closed")
with LOG.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(r)
