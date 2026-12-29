# Jump-model regime filter on VN-Index (verdict: KILL)

See REPORT.md and RULES.md. Price files are not included; DATA_SHA256SUMS lists the original input hashes.

To rebuild `data/`, run from this folder (assumes it sits inside the overnight-effect repo):

    mkdir -p data
    cp ../results/{VNINDEX_decomposed,VN30_decomposed,level_c_equity_curves,futures_roll_gap_inserted_rows}.csv data/
    pip install jumpmodels==0.1.1 numpy pandas scikit-learn matplotlib requests
    python3 regime_filter.py --fetch

`--fetch` downloads VNINDEX, VN30F1M and VN30F2M from VCI. It returns the latest history, so the three
`*_vci.csv` hashes in `DATA_SHA256SUMS` will not match the original run, and an unfinished bar for today
may be included. The study itself ends 2026-11-17.
