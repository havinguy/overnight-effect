"""Charts for the limit-up Medium draft. Reads committed aggregate CSVs only (no vendor price series).
Usage: python3 src/limitup_medium_charts.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

D = Path(__file__).resolve().parent.parent / "limitup"
OUT = D / "medium"
TEXT, SEC, GRID, BLUE, ORANGE, GRAY = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#9c9c9c"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "text.color": TEXT, "axes.labelcolor": SEC,
                     "xtick.color": SEC, "ytick.color": SEC, "axes.edgecolor": GRID, "figure.facecolor": "white"})


def frame(title: str, source: str, size=(6.4, 6.0)):
    fig = plt.figure(figsize=size)
    fig.text(0.04, 0.965, title, fontsize=16, fontweight="bold", va="top", linespacing=1.3)
    fig.text(0.04, 0.025, source, fontsize=9.5, color=SEC, va="bottom", linespacing=1.4)
    return fig


def clean(ax, grid="y"):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.grid(axis=grid, color=GRID)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)


def diagram():
    fig = frame("Same shares, one sale:\nsell at the ceiling, or wait one night?", "Illustration of the rule tested. Not to scale.")
    ax = fig.add_axes([0, 0.08, 1, 0.74])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")

    def box(x, y, text, color):
        ax.add_patch(FancyBboxPatch((x, y), 3.9, 2.1, boxstyle="round,pad=0.1", fc="white", ec=color, lw=2.2))
        ax.text(x + 1.95, y + 1.05, text, ha="center", va="center", fontsize=12.5)

    box(0.4, 6.9, "Day 1, at the close\nyour stock is at the\nceiling price", TEXT)
    box(0.4, 1.0, "Choice A\nsell now,\nat the ceiling", GRAY)
    box(5.7, 1.0, "Choice B\nsell at the next\nmorning's open", BLUE)
    arrow = dict(arrowstyle="-|>", lw=2, mutation_scale=18)
    ax.annotate("", (2.35, 3.35), (2.35, 6.7), arrowprops=dict(color=GRAY, **arrow))
    ax.annotate("", (7.65, 3.35), (4.55, 7.4), arrowprops=dict(color=BLUE, **arrow))
    ax.text(7.0, 6.2, "hold\novernight", color=BLUE, ha="left", fontsize=12.5)
    save(fig, "1_choice.png")


def by_year(r):
    y = r[r.group == "year"]
    lo, hi = y.mean_bp.min() / 100, y.mean_bp.max() / 100
    fig = frame(f"Waiting one night did better\nin all {len(y)} years tested",
                "Average extra return of selling at the next open instead of the ceiling\nclose, after costs and the "
                "market's move. HOSE, 2011 to 17 Nov 2026.\nSource: limitup/results.csv")
    ax = fig.add_axes([0.11, 0.2, 0.86, 0.62])
    ax.bar(range(len(y)), y.mean_bp / 100, color=BLUE, width=0.72)
    ax.set_xticks(range(len(y)), ["'" + str(n)[2:] for n in y.name], fontsize=10.5)
    ax.set_yticks([0, 1, 2, 3])
    ax.set_yticklabels(["0%", "1%", "2%", "3%"])
    clean(ax)
    for i in (y.mean_bp.to_numpy().argmin(), y.mean_bp.to_numpy().argmax()):
        v = y.mean_bp.iloc[i] / 100
        ax.text(i, v + 0.06, f"{v:.1f}%", ha="center", fontsize=11)
    ax.set_ylim(0, hi * 1.15)
    save(fig, "2_by_year.png")


def placebo(r):
    v = r.set_index("name").mean_bp / 100
    a, b = v["all events"], v["placebo up days"]
    fig = frame("Rising days that stopped short of the\nceiling showed almost no gain",
                "Average extra return from waiting one night, after costs and the\nmarket's move. HOSE, 2011 to 17 Nov "
                "2026.\nSource: limitup/results.csv", size=(6.4, 5.2))
    ax = fig.add_axes([0.06, 0.24, 0.9, 0.52])
    ax.bar([0, 1], [a, b], color=[BLUE, GRAY], width=0.6)
    ax.set_xticks([0, 1], ["Closed at\nthe ceiling", "Rose, but below\nthe ceiling"], color=TEXT)
    for i, val in enumerate([a, b]):
        ax.text(i, val + 0.04, f"{val:.2f}%", ha="center", fontsize=15, fontweight="bold")
    ax.set_ylim(0, a * 1.2)
    ax.set_yticks([])
    clean(ax, "x")
    ax.grid(False)
    save(fig, "3_placebo.png")


def fills():
    q = pd.read_csv(D / "validation_q1.csv", header=None, index_col=0)[1]
    sizes = [0.1, 0.5, 1.0, 5.0]
    vals = [q[f"order_{s}bn_le_10pct"] * 100 for s in sizes]
    fig = frame("The catch: the first minute often failed\nmy order size test",
                "Share of cases where the order was at most 10% of the value traded in\nthe first minute (09:15) of the "
                f"sale day. {int(q['events']):,} cases, Sep 2023 to Nov 2026.\nSource: limitup/validation_q1.csv")
    ax = fig.add_axes([0.27, 0.2, 0.68, 0.6])
    ax.barh(range(4), vals, color=ORANGE, height=0.62)
    ax.set_yticks(range(4), ["VND 100m", "VND 500m", "VND 1bn", "VND 5bn"], color=TEXT)
    ax.invert_yaxis()
    for i, v in enumerate(vals):
        ax.text(v + 2, i, f"{v:.0f}%", va="center", fontsize=13)
    ax.axvline(90, color=TEXT, lw=1.5, ls="--")
    ax.text(88, 3.0, "pass mark\nfor VND 100m:\n90%", ha="right", va="center", fontsize=11)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    clean(ax, "x")
    ax.spines["bottom"].set_visible(False)
    save(fig, "4_fills.png")


def main():
    OUT.mkdir(exist_ok=True)
    r = pd.read_csv(D / "results.csv")
    diagram()
    by_year(r)
    placebo(r)
    fills()


if __name__ == "__main__":
    main()
