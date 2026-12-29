"""POST HOC checks raised by the adversarial review (not in VALIDATION_PLAN.md). -> results/posthoc.csv"""
import sys
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze as A
import validate as V


def main():
    P, cal = A.load_panel()
    X, _ = A.build(P, cal, A.universe(P, cal))
    X = V.features(X, P, cal)
    wide = lambda c: P.pivot(index="date", columns="sym", values=c).reindex(cal)
    idx = pd.MultiIndex.from_arrays([X.date, X.sym])
    on_all = np.log(wide("O").shift(-1) / wide("C"))
    on_all = on_all.where(on_all.abs() <= 0.075)
    # trailing means use nights ending on or before day t (the night t-1 -> t is known on t)
    for name, frame in (("on60", on_all.shift(1)), ("a60", np.log(wide("C") / wide("P1430")).shift(1))):
        X[name] = frame.rolling(60, min_periods=20).mean().stack().reindex(idx).values
    Y = X.dropna(subset=["on60", "a60"]).copy()
    Y["on_dm"], Y["a_dm"], Y["minus_on60"] = Y.on - Y.on60, Y.a - Y.a60, -Y.on60
    Y["from_1430"] = np.log(Y.O_next / Y.P1430)
    X["from_1430"] = np.log(X.O_next / X.P1430)

    rows = []
    add = lambda test, g: rows.append(V.row("post hoc", test, g.g))
    add("main rule, same days as the controls", A.daily_gains(Y))
    add("return minus stock's trailing 60-night mean", A.daily_gains(Y, ret="on_dm"))
    add("sort minus stock's trailing 60-day auction mean", A.daily_gains(Y, sig="a_dm"))
    add("both demeaned", A.daily_gains(Y, sig="a_dm", ret="on_dm"))
    add("sort only on minus trailing overnight mean (no auction information)", A.daily_gains(Y, sig="minus_on60"))
    add("auction-mean sort, demeaned return", A.daily_gains(Y, sig="past_a", ret="on_dm"))
    gm, gp = A.daily_gains(X), A.daily_gains(X, sig="placebo", ret="from_1430")
    add("placebo sort, gain measured from the 14:30 price", gp)
    rows.append(V.row("post hoc", "main minus that placebo", (gm.g - gp.g).dropna()))
    gp0 = A.daily_gains(X, sig="placebo")
    d = (gm.g - gp0.g).dropna()
    for y in sorted(d.index.year.unique()):
        rows.append(V.row("post hoc", f"main minus registered placebo, {y}", d[d.index.year == y]))
        rows.append(V.row("post hoc", f"registered placebo, {y}", gp0.g[gp0.g.index.year == y]))

    R = pd.DataFrame(rows)
    R.round(4).to_csv(A.OUT / "posthoc.csv", index=False)
    print(R.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
