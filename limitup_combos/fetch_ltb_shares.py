"""Combination 2 share counts: run the source project's own fetch scripts (its pacing) into a gitignored dir.

Usage: python3 limitup_combos/fetch_ltb_shares.py SOURCE_SRC_DIR DATA_DIR {fetch_shares|fetch_cdkt}
SOURCE_SRC_DIR holds low_turnover_basket/src from branch claude/quirky-archimedes-2buvx1.
"""
import runpy
import sys
from pathlib import Path

src, data, script = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, str(src))
import common  # noqa: E402

common.DATA = data
runpy.run_path(str(src / f"{script}.py"), run_name="__main__")
