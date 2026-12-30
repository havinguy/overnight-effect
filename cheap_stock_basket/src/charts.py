"""Report charts, drawn from computed results only."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from common import ROOT

INK, GREY2, GRID, BLUE, ORANGE, GREY = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#9c9c9c"
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "xtick.color": GREY2, "ytick.color": GREY2,
                     "font.size": 15, "axes.edgecolor": GRID})


def frame(title, sub):
    fig, ax = plt.subplots(figsize=(8, 6), dpi=100)
    fig.subplots_adjust(left=0.1, right=0.96, top=0.77, bottom=0.14)
    fig.text(0.03, 0.96, title, fontsize=19, fontweight="bold", va="top")
    fig.text(0.03, 0.885, sub, fontsize=13, color=GREY2, va="top", linespacing=1.35)
    fig.text(0.03, 0.02, "Source: backtest of HOSE stocks (data: HOSE, Vietcap, CafeF).", fontsize=11, color=GREY2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    return fig, ax


def save(fig, name):
    fig.savefig(ROOT / "results" / name, dpi=200, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    m = pd.read_csv(ROOT / "results" / "monthly_returns.csv", parse_dates=["trade", "end"])
    fig, ax = frame("Cheap stocks trailed the mix", "Value of 1 unit invested from June 2013, after costs (log scale)")
    for col, name, c in (("basket", "Cheapest fifth", ORANGE), ("ew", "Equal weight", BLUE), ("index", "VN-Index", GREY)):
        v = (1 + m[col]).cumprod()
        ax.plot(m["end"], v, color=c, lw=2.2, label=f"{name} (ends {v.iloc[-1]:.2f})")
    ax.set_yscale("log")
    ax.set_yticks([0.5, 1, 2, 4, 8], ["0.5", "1", "2", "4", "8"])
    ax.minorticks_off()
    ax.set_ylim(0.45, 12)
    ax.legend(frameon=False, fontsize=13, loc="upper left")
    save(fig, "chart_value.png")

    g = pd.read_csv(ROOT / "results" / "by_holding_year.csv", index_col=0)
    d = (g["basket"] - g["ew"]) * 100
    fig, ax = frame("A few big years each way", "Cheapest fifth minus equal weight, percentage points,\nby holding year (June to May)")
    ax.bar(range(len(d)), d, width=0.65, color=[BLUE if v > 0 else ORANGE for v in d])
    for i, v in enumerate(d):
        ax.text(i, v + (1 if v > 0 else -1), f"{v:+.0f}", ha="center", va="bottom" if v > 0 else "top", fontsize=11)
    ax.axhline(0, color=INK, lw=1)
    ax.set_ylim(min(d.min(), 0) - 10, max(d.max(), 0) + 10)
    ax.set_xticks(range(len(d)), [f"{str(y)[2:]}\n-{(y + 1) % 100:02d}" for y in d.index], fontsize=11)
    save(fig, "chart_by_year.png")
