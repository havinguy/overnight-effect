"""Logic tests on made-up prices (no market data). Usage: python3 src/test_limitup_strategy.py"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import limitup_strategy as st  # noqa: E402
from limitup_backtest import limits  # noqa: E402

DAYS = [d.date().isoformat() for d in pd.bdate_range("2020-01-01", periods=60)]


def stock(moves: dict | None = None, days=DAYS, volume=1_000_000):
    """Flat stock at 20,000; moves[i] overrides day i with a dict of kind/open/volume."""
    rows, ref = [], 20_000.0
    for i, day in enumerate(days):
        ceiling, floor = (float(x[0]) for x in limits(np.array([ref]), np.array([day])))
        o = h = l = c = ref
        m = (moves or {}).get(i, {})
        kind = m.get("kind")
        if kind == "closed":
            h = c = ceiling
        elif kind == "locked":
            o = h = l = c = ceiling
        elif kind == "failed":
            h = ceiling
        elif kind == "floorlock":
            o = h = l = c = floor
        o = m.get("open", o)
        h, l = max(h, o), min(l, o)
        v = 0 if kind == "halt" else m.get("volume", volume)
        rows.append((day, o if v else 0, h, l, c, ref, ceiling, floor, v, v * c))
        ref = c
    return pd.DataFrame(rows, columns=st.COLS)


def prepared(**stocks):
    index = pd.DataFrame({"date": DAYS, "open": 1000.0, "close": 1000.0})
    return st.prepare(stocks, index)


def plan_for(d, b=30):
    s, days = prepared(AAA=d)
    return st.exit_plan(s["AAA"], b, days, {x: i for i, x in enumerate(days)})


def test_t2():
    d = stock({30: {"kind": "closed"}, 31: {"open": 22_000}, 33: {"open": 21_000}})
    status, k, *_ = plan_for(d)
    assert (status, k) == ("sold", 33), "first sellable open is b+3, not b+1"


def test_floor_lock_and_halt():
    assert plan_for(stock({30: {"kind": "closed"}, 33: {"kind": "floorlock"}}))[1] == 34
    assert plan_for(stock({30: {"kind": "closed"}, 33: {"kind": "halt"}, 34: {"kind": "halt"}}))[1] == 35


def test_floor_lock_loss_is_carried():
    plan = plan_for(stock({30: {"kind": "closed"}, 33: {"kind": "floorlock"}}))
    assert plan[2] < 0.94, "the locked day's fall stays in the position"


def test_stops_trading():
    assert plan_for(stock({30: {"kind": "closed"}}, days=DAYS[:32]))[0] == "lost"
    assert plan_for(stock({30: {"kind": "closed"}}, days=DAYS[:32]))[1] == 32, "the slot is freed after the last row"
    assert st.net_return(("lost", 0, 0.0, 0.0, 0.0), 100, 1.0) == -(1 + st.BUY_FEE)


def test_volume_cap():
    plan = ("sold", 0, 1.10, 1.00, 1_000)          # 10% of volume = 100 shares at the open
    assert abs(st.net_return(plan, 200, 1.0) - (1.05 * (1 - st.SELL_FEE) - (1 + st.BUY_FEE))) < 1e-12


def test_fill_cases():
    assert st.fills("locked", "all-filled", 0.9) and not st.fills("locked", "pessimistic", 0.0)
    assert st.fills("failed", "pessimistic", 0.99) and not st.orderable("failed", "all-filled")
    assert st.fills("closed", "pessimistic", 0.2) and not st.fills("closed", "pessimistic", 0.3)


def test_candidate_kinds():
    s, days = prepared(AAA=stock({25: {"kind": "closed"}, 30: {"kind": "locked"}, 35: {"kind": "failed"}}))
    ceil, other = st.candidates(s, days)
    assert [ceil[DAYS[i]][0][2] for i in (25, 30, 35)] == ["closed", "locked", "failed"]
    assert DAYS[24] in other and DAYS[25] not in other and DAYS[10] not in other, "needs 20 earlier sessions"


def test_slots_full_and_unfilled():
    s, days = prepared(**{f"S{i:02d}": stock({30: {"kind": "closed"}}) for i in range(8)})
    ceil, _ = st.candidates(s, days)
    sim = st.simulate(s, days, ceil, "all-filled", 50e6, np.random.default_rng(0), {})
    assert len(sim["trades"]) == 5, "no more than five positions"
    assert sim["final"] < 50e6, "flat prices lose the costs"
    none = st.simulate(s, days, ceil, "pessimistic 0%", 50e6, np.random.default_rng(0), {})
    assert none["trades"] == [] and none["final"] == 50e6


def test_slot_reuse_on_sale_day():
    moves = {30: {"kind": "closed"}}
    s, days = prepared(**{f"S{i}": stock(moves) for i in range(5)}, LATE=stock({33: {"kind": "closed"}}))
    ceil, _ = st.candidates(s, days)
    sim = st.simulate(s, days, ceil, "all-filled", 50e6, np.random.default_rng(0), {})
    assert [t[0] for t in sim["trades"]][-1] == "LATE" and len(sim["trades"]) == 6


def test_end_to_end_runs_and_respects_cap():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "prices").mkdir()
        for i in range(8):
            stock({25 + i: {"kind": "closed"}, 28 + i: {"open": 21_000}}).to_csv(root / "prices" / f"S{i}.csv", index=False)
        pd.DataFrame({"date": DAYS + ["2027-01-04"], "open": 1000, "close": 1000}).to_csv(root / "VNINDEX.csv", index=False)
        v = st.run(st.CsvLoader(root), root / "out", draws=5)
        assert v in {"PASS", "KILL", "NOT SHOWN"} and (root / "out" / "results_50m.csv").exists()


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    for name, fn in tests:
        fn()
        print("ok", name)
    print(f"{len(tests)} tests passed")
