# VN30F basis backtest

See `REPORT.md` for the verdict and rules.

## Price data is not in this folder
Vendor price files and the tables that carry prices row by row were removed, because nobody has checked
whether VNDirect's terms allow republishing. `REPORT.md` still refers to `raw/`; that folder is now created locally.

## Download again and rerun
From the repo root:

    pip install -r basis_backtest/requirements.txt
    python3 basis_backtest/basis_backtest.py

If `basis_backtest/raw/` is missing, the script downloads it from

    https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol=<SYMBOL>&from=1483228800&to=1798329600

for `VN30`, `VN30F1M` and `VN30F2M`, and saves `raw/<SYMBOL>.json`. It then writes `results/daily_panel.csv`,
`results/weekly_panel.csv` and `results/data_mismatches.csv`. All of these are git-ignored; do not commit them.

The vendor may revise history. The reported run used files whose SHA-256 starts with:

| File | SHA-256 prefix |
|---|---|
| VN30.json | b3dcb635113e48a3 |
| VN30F1M.json | 927b3d1037387346 |
| VN30F2M.json | b5bcecc36e2e0b66 |

The script prints these prefixes on every run.
