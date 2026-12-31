"""Logic tests on made-up prices. Usage: python3 src/test_limitup_paper_test.py"""
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import limitup_paper_test as pt  # noqa: E402
from limitup_backtest import limits  # noqa: E402

DAYS = [d.date().isoformat() for d in pd.bdate_range("2026-11-02", periods=120)]
T = DAYS.index("2027-01-11")


def stock(moves=None, days=DAYS, value=2e10):
    rows, ref = [], 20_000.0
    for i, day in enumerate(days):
        ceil, floor = (float(x[0]) for x in limits(np.array([ref]), np.array([day])))
        m = (moves or {}).get(i, {})
        o = h = l = c = ref
        kind = m.get("kind")
        if kind == "ceiling":
            h = c = ceil
        elif kind == "floorlock":
            o = h = l = c = floor
        o = m.get("open", o)
        c = m.get("close", c)
        h, l = max(h, o, c), min(l, o, c)
        v = 0 if kind == "halt" else 1_000_000
        rows.append({"date": day, "ref": ref, "ceiling": ceil, "floor": floor, "open": o if v else 0, "high": h, "low": l,
                     "close": c, "volume": v, "value": value})
        ref = c
    return pt.prepare(pd.DataFrame(rows))


INDEX = pd.DataFrame({"date": DAYS, "open": 1010.0, "close": 1000.0})


def bars(volume=1_000_000, o=100.0, later=()):
    rows = [("09:15", o, o, volume)] + [(t, c, c, v) for t, c, v in later]
    return pd.DataFrame(rows, columns=["time", "o", "c", "v"])


def run(d, minutes=None, last=DAYS[-1], sym="AAA"):
    c = pt.evaluate({sym: d}, INDEX, minutes or (lambda s, x: bars()), pt.FIRST, last)
    return c[c["size"] == 10].reset_index(drop=True)


def test_measure_at_the_open():
    c = run(stock({T: {"kind": "ceiling"}, T + 1: {"open": 22_000}}))
    r = c.iloc[0]
    h = 22_000 / 21_400 - 1
    assert r.status == "done" and r.fits and r.sale_date == DAYS[T + 1]
    assert abs(r.rule - ((1 - pt.FEE) * h - 0.01)) < 1e-9 and abs(r.open_only - r.rule) < 1e-9


def test_nothing_before_first_date_or_after_last():
    early = DAYS.index("2026-12-29")
    d = stock({early: {"kind": "ceiling"}, T: {"kind": "ceiling"}})
    assert list(run(d).date) == [DAYS[T]]
    c = run(d, last=DAYS[T])
    assert c.status.iat[0] == "open" and c[pt.MEASURES].isna().all(axis=1).iat[0], "no look past the last finished day"


def test_result_does_not_depend_on_later_rows():
    d = stock({T: {"kind": "ceiling"}, T + 1: {"open": 22_000}})
    changed = stock({T: {"kind": "ceiling"}, T + 1: {"open": 22_000}, T + 8: {"open": 15_000}, T + 9: {"kind": "halt"}})
    pd.testing.assert_frame_equal(run(d), run(changed))


def test_floor_lock_and_halt_do_not_fit():
    c = run(stock({T: {"kind": "ceiling"}, T + 1: {"kind": "floorlock"}})).iloc[0]
    assert c.sale_date == DAYS[T + 2] and not c.fits and c.rule < -0.05
    c = run(stock({T: {"kind": "ceiling"}, T + 1: {"kind": "halt"}})).iloc[0]
    assert c.sale_date == DAYS[T + 2] and not c.fits


def test_paced_sale_and_fit():
    d = stock({T: {"kind": "ceiling"}, T + 1: {"open": 21_400}})     # 10m at 21,400 is 400 shares
    thin = lambda s, x: bars(volume=1_000, later=[("09:16", 99.0, 1_000), ("09:30", 90.0, 10_000)])
    r = run(d, thin).iloc[0]
    assert not r.fits, "only 200 shares by 09:29"
    ratio = (100 * 100 + 99 * 100 + 90 * 200) / 400 / 100
    assert abs(r.rule - ((1 - pt.FEE) * (ratio - 1) - 0.01)) < 1e-9


def test_missing_minutes_waits_then_drops():
    d = stock({T: {"kind": "ceiling"}})
    none = lambda s, x: None
    assert run(d, none, last=DAYS[T + 3]).status.iat[0] == "waiting_minute"
    assert run(d, none).status.iat[0] == "dropped_no_minute"


def test_liquidity():
    assert run(stock({T: {"kind": "ceiling"}}, value=9e9)).empty


def test_hnx_group_is_the_listed_names():
    names = (pt.DIR / "moved_from_hnx.txt").read_text().split()
    assert len(names) == len(set(names)) == 299 == len(pt.MOVED)
    d = stock({T: {"kind": "ceiling"}})                      # same prices: only the name decides
    assert run(d, sym="PVS").group.iat[0] == "moved_from_hnx"
    assert run(d, sym="AAA").group.iat[0] == "main"
    cases = pd.concat([run(d, sym="PVS"), run(d, sym="AAA")])
    assert pt.verdict(cases, DAYS[-1], True)["signal_dates"] == 1 and set(cases.group) == {"main", "moved_from_hnx"}
    assert pt.verdict(run(d, sym="PVS"), DAYS[-1], True)["signal_dates"] == 0, "moved names stay out of the verdict"


def test_five_session_hold_and_next_close():
    r = run(stock({T: {"kind": "ceiling"}, T + 1: {"close": 21_800}, T + 5: {"close": 23_000}})).iloc[0]
    assert abs(r.next_close - (1 - pt.FEE) * (21_800 / 21_400 - 1)) < 1e-9
    assert abs(r.hold_5 - (1 - pt.FEE) * (23_000 / 21_400 - 1)) < 1e-9


def fake(n_dates, value, fit=True, status="done"):
    dates = [d.date().isoformat() for d in pd.bdate_range(pt.FIRST, periods=n_dates)]
    rows = [{"date": d, "sym": s, "group": "main", "size": 10, "status": status, "sale_date": d, "fits": fit,
             **{m: value + (0.001 if s == "A" else -0.001) + (i % 3) * 0.001 for m in [*pt.MEASURES, "rule_fee25"]}}
            for i, d in enumerate(dates) for s in "AB"]
    return pd.DataFrame(rows)


def test_verdicts():
    last = "2027-05-01"
    assert pt.verdict(fake(59, 0.02), last, True)["verdict"] is None
    assert "mean_pct" not in pt.verdict(fake(45, 0.02), last, True), "no mean before the verdict"
    assert pt.verdict(fake(60, 0.02), last, True)["verdict"] == "HOLDS UP"
    assert pt.verdict(fake(60, 0.02, fit=False), last, True)["verdict"] == "WEAKER"
    assert pt.verdict(fake(60, 0.005), last, True)["verdict"] == "WEAKER"
    assert pt.verdict(fake(60, -0.01), last, True)["verdict"] == "FAILS"
    assert pt.verdict(fake(29, 0.02), pt.DEADLINE, True)["verdict"] == "NOT ENOUGH DATA"
    assert pt.verdict(fake(40, 0.02), pt.DEADLINE, True)["verdict"] == "HOLDS UP"
    assert pt.verdict(fake(60, 0.02), last, False)["verdict"] is None, "missing data blocks the verdict"
    assert pt.verdict(fake(60, 0.02, status="open"), last, True)["verdict"] is None


def test_twenty_session_limit():
    stuck = {T: {"kind": "ceiling"}, **{T + i: {"kind": "halt"} for i in range(1, 26)}}
    r = run(stock(stuck)).iloc[0]
    assert r.status == "marked_unsold" and r.sale_date is None, "a trade after session 20 is not the sale"


def test_verdict_completeness_and_deadline():
    assert pt.verdict(fake(10, 0.02), pt.DEADLINE, False)["verdict"] is None, "no verdict on an incomplete run"
    late = fake(200, 0.02)                                     # signal dates run well past 30 June 2027
    assert pt.verdict(late, "2027-09-30", True)["dates_used"] == 60
    assert pt.verdict(late, "2027-09-30", True)["signal_dates"] == sum(d <= pt.DEADLINE for d in late.date.unique())


def test_sale_cost():
    r = run(stock({T: {"kind": "ceiling"}, T + 1: {"open": 22_000}})).iloc[0]
    h = 22_000 / 21_400 - 1
    assert pt.FEE == 0.00127
    assert abs(r.rule - ((1 - 0.00127) * h - 0.01)) < 1e-9 and abs(r.rule_fee25 - ((1 - 0.0025) * h - 0.01)) < 1e-9
    assert "mean_pct_at_0.25_cost_not_deciding" in pt.verdict(fake(60, 0.02), "2027-05-01", True)


def test_pacing_includes_retries():
    import time
    import requests
    calls = []

    class Fake(pt.Paced):
        pass

    real = requests.Session.request
    requests.Session.request = lambda self, *a, **k: (calls.append(time.monotonic()), type("R", (), {"status_code": 500})())[1]
    try:
        p = Fake(gap=0.2)
        for _ in range(3):
            p.get("http://x")
        p.post("http://x")
        assert min(b - a for a, b in zip(calls, calls[1:])) >= 0.19 and p.count == 4
        requests.Session.request = lambda self, *a, **k: type("R", (), {"status_code": 429})()
        try:
            p.get("http://x")
            raise AssertionError("a refusal must stop the run")
        except SystemExit:
            pass
    finally:
        requests.Session.request = real


def test_full_scan_days_and_daily_list():
    have = {"daily_list": ["AAA"], "last_full_scan": "2027-01-08"}
    assert pt.is_full_scan(dt.date(2027, 1, 15), have), "Friday"
    assert not pt.is_full_scan(dt.date(2027, 1, 12), have)
    assert pt.is_full_scan(dt.date(2027, 1, 18), have), "a missed Friday is made up"
    assert pt.is_full_scan(dt.date(2027, 1, 12), {})
    data = {"AAA": stock(value=6e9), "BBB": stock(value=4e9), "PVS": stock(value=6e9)}
    assert pt.daily_list(data) == ["AAA", "PVS"]


def test_finished_day():
    assert pt.last_finished(dt.datetime(2026, 12, 30, 15, 29)) == "2026-12-29"
    assert pt.last_finished(dt.datetime(2026, 12, 30, 15, 30)) == "2026-12-30"
    assert pt.last_finished(dt.datetime(2026, 12, 31, 9, 0)) == "2026-12-30"


def test_gaps_reported():
    d = stock()
    assert pt.gaps({"AAA": d}, DAYS) == []
    assert pt.gaps({"AAA": d[d.date != DAYS[T]].reset_index(drop=True)}, DAYS) == [("AAA", DAYS[T])]


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    for name, fn in tests:
        fn()
        print("ok", name)
    print(f"{len(tests)} tests passed")
