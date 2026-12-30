# Edge 2: trend filter on VN-Index (verdict: KILL)

See REPORT.md and RULES.md. No price files are included.

    pip install numpy pandas requests
    python3 trend_filter.py --fetch   # download from VCI, cut at 2026-11-17
    python3 trend_filter.py
    python3 rebuild.py                # independent rebuild
