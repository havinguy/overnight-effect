"""Charts for limitup/strategy/REPORT.md, from committed aggregate CSVs only."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

D = Path(__file__).resolve().parent.parent / "limitup" / "strategy"
BLUE, ORANGE, GRAY, GRID, TEXT = "#257de0", "#f47230", "#9c9c9c", "#e6e6e6", "#191919"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": TEXT, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": GRID})

r = pd.read_csv(D / "results_50m.csv").set_index("case")
g = pd.read_csv(D / "posthoc_fill_rate.csv")
pts = {0.0: r.mean_bp["pessimistic 0%"], 1.0: r.mean_bp["pessimistic 100%"], **dict(zip(g.fill_rate, g.mean_bp))}
x = sorted(pts)
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot([v * 100 for v in x], [pts[v] / 100 for v in x], "o-", color=BLUE)
ax.plot(25, r.mean_bp["pessimistic"] / 100, "o", color=ORANGE, ms=11, label="deciding case (25%)")
ax.axhline(0, color=GRAY, lw=1)
ax.grid(axis="y", color=GRID)
ax.set_xlabel("share of unlocked ceiling closes where your buy fills, %")
ax.set_ylabel("average net return per trade, %")
ax.set_title("Whether buying makes money depends on how often you get filled", loc="left")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(D / "chart_fill_rate.png", dpi=150)

years = [str(y) for y in range(2011, 2027)]
fig, ax = plt.subplots(figsize=(8, 4.3))
for off, case, color, label in ((-0.2, "all-filled", GRAY, "all orders filled"), (0.2, "pessimistic", ORANGE, "harsh fills (decides)")):
    ax.bar([i + off for i in range(len(years))], [r.loc[case, f"mean_net_bp_{y}"] / 100 for y in years], 0.4,
           color=color, label=label)
ax.axhline(0, color=TEXT, lw=0.8)
ax.grid(axis="y", color=GRID)
ax.set_xticks(range(len(years)), ["'" + y[2:] for y in years])
ax.set_ylabel("average net return per trade, %")
ax.set_title("Buy at the ceiling, sell at the first open T+2 allows", loc="left")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(D / "chart_by_year.png", dpi=150)
