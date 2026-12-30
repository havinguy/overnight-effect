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
    fig, ax = frame("Buying recent losers lost money", "Value of 1 unit invested, after costs (log scale)")
    for col, name, c in (("basket", "Loser basket", ORANGE), ("ew", "Equal weight", BLUE), ("index", "VN-Index", GREY)):
        v = (1 + m[col]).cumprod()
        ax.plot(m["end"], v, color=c, lw=2.2, label=f"{name} (ends {v.iloc[-1]:.2f})")
    ax.set_yscale("log")
    ax.set_yticks([0.1, 0.25, 0.5, 1, 2, 4], ["0.1", "0.25", "0.5", "1", "2", "4"])
    ax.minorticks_off()
    ax.set_ylim(0.085, 7)
    ax.legend(frameon=False, fontsize=13, loc="upper left")
    save(fig, "chart_value.png")

    d = json.load(open(ROOT / "results" / "posthoc_by_month.json"))
    fig, ax = frame("Losers kept lagging after they were picked",
                    "Average return of the 10 worst stocks minus the eligible average, by month\nafter the ranking month. Before costs. Looked at after the verdict.")
    vals = [d[f"month_{h}"]["losers_minus_eligible"] * 100 for h in range(1, 7)]
    ax.bar(range(1, 7), vals, width=0.6, color=[ORANGE if h in (2, 3) else GREY for h in range(1, 7)])
    for h, v in zip(range(1, 7), vals):
        ax.text(h, v - 0.05, f"{v:+.1f}%", ha="center", va="top", fontsize=13)
    ax.axhline(0, color=INK, lw=1)
    ax.set_ylim(min(vals) - 0.35, 0.3)
    ax.set_xticks(range(1, 7), ["1\nskipped", "2\nheld", "3\nheld", "4", "5", "6"])
    save(fig, "chart_by_month.png")
