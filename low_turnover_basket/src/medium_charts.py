"""Charts for medium/post.md, drawn only from computed results (no vendor price series)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from common import ROOT

INK, GREY2, GRID, BLUE, ORANGE, GREY = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#9c9c9c"
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": GREY2, "xtick.color": GREY2,
                     "ytick.color": GREY2, "font.size": 17, "axes.edgecolor": GRID})
OUT = ROOT / "medium"
SOURCE = "Source: author's backtest of HOSE stocks (data: HOSE, Vietcap, CafeF)."


def frame(title, sub):
    fig, ax = plt.subplots(figsize=(8, 7.2), dpi=100)
    fig.subplots_adjust(left=0.11, right=0.96, top=0.74, bottom=0.14)
    fig.text(0.03, 0.965, title, fontsize=21, fontweight="bold", va="top", linespacing=1.25)
    fig.text(0.03, 0.845, sub, fontsize=15, color=GREY2, va="top", linespacing=1.35)
    fig.text(0.03, 0.025, SOURCE, fontsize=12, color=GREY2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    m = pd.read_csv(ROOT / "results" / "monthly_returns.csv", parse_dates=["trade", "end"])
    ph = json.load(open(ROOT / "results" / "posthoc.json"))
    half = len(m) // 2

    cum = m["excess"].cumsum() * 100
    fig, ax = frame("The basket built its lead early,\nthen swung without a clear trend",
                    "Running total of monthly return minus the equal-weight\nmix, after costs, in percentage points")
    x = m["end"]
    ax.plot(x[:half], cum[:half], color=BLUE, lw=2.5)
    ax.plot(x[half - 1:], cum[half - 1:], color=ORANGE, lw=2.5)
    split = m["trade"].iloc[half]
    ax.axvline(split, color=GREY, lw=1.5, ls="--")
    ax.axhline(0, color=GREY, lw=1)
    top = max(cum.max() * 1.15, 110)
    ax.set_ylim(min(cum.min() - 5, -5), top)
    ax.text(split, top * 0.98, "late 2019  ", ha="right", va="top", fontsize=14, color=GREY2)
    ax.text(x.iloc[half // 4], cum.iloc[half - 1] * 0.9, "first half", color=INK, fontsize=16)
    ax.text(x.iloc[half + 8], 20, "second half", color=INK, fontsize=16)
    ax.xaxis.set_major_locator(mdates.YearLocator(3))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    save(fig, "1_running_lead.png")

    fig, ax = frame("A clear lead to late 2019,\nnone detectable afterwards",
                    "Average monthly lead over the equal-weight mix, after\ncosts (%). Thin lines are 95% confidence intervals.")
    for i, (key, col) in enumerate((("first_half", BLUE), ("second_half", ORANGE))):
        d = ph[key]
        mean, lo, hi = d["mean"] * 100, d["nw_ci95"][0] * 100, d["nw_ci95"][1] * 100
        ax.bar(i, mean, width=0.5, color=col)
        ax.errorbar(i, mean, yerr=[[mean - lo], [hi - mean]], color=INK, lw=1.5, capsize=8)
        ax.text(i + 0.28, mean, f"{mean:+.2f}%", va="center", fontsize=18, fontweight="bold")
    ax.axhline(0, color=INK, lw=1)
    ax.set_xticks([0, 1], ["2013 to\nlate 2019", "late 2019\nto 2026"])
    ax.set_xlim(-0.55, 1.65)
    save(fig, "2_two_halves.png")

    fig, ax = frame("It gained on the mix in falling\nmonths and lost in rising ones",
                    "Average monthly lead over the equal-weight mix, after\ncosts (%), by which way the mix moved (checked later)")
    vals = [ph["excess_down_months"] * 100, ph["excess_up_months"] * 100]
    ax.bar([0, 1], vals, width=0.5, color=[BLUE, ORANGE])
    for i, v in enumerate(vals):
        ax.text(i, v + (0.12 if v > 0 else -0.12), f"{v:+.1f}%", ha="center", va="bottom" if v > 0 else "top",
                fontsize=19, fontweight="bold")
    ax.axhline(0, color=INK, lw=1)
    ax.set_ylim(min(vals) - 0.7, max(vals) + 0.7)
    ax.set_xticks([0, 1], [f"{ph['down_months']} falling\nmonths", f"{ph['up_months']} rising\nmonths"])
    save(fig, "3_up_and_down.png")
