"""Charts for the Medium draft, from computed results only (no vendor price series).
Run from anywhere after analyze.py, validate.py, posthoc.py: python3 closing_auction/medium/make_charts.py
The decile chart needs the local data snapshot; it writes deciles.csv so its numbers can be traced."""
import sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results"
sys.path.insert(0, str(HERE.parent))
import analyze as A

INK, GREY2, GRID, BLUE, ORANGE, GRAY = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#9c9c9c"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 14, "text.color": INK, "axes.labelcolor": GREY2,
                     "xtick.color": GREY2, "ytick.color": GREY2, "axes.edgecolor": GRID, "figure.facecolor": "white",
                     "savefig.facecolor": "white"})


def frame(title, source, size=(7, 6), top=0.80, bottom=0.17, left=0.11):
    fig, ax = plt.subplots(figsize=size, dpi=200)          # 1400 px wide: 2x of a 700 px column
    fig.subplots_adjust(left=left, right=0.97, top=top, bottom=bottom)
    fig.text(0.03, 0.97, title, fontsize=17, fontweight="bold", va="top", linespacing=1.3)
    fig.text(0.03, 0.025, source, fontsize=10.5, color=GREY2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    return fig, ax


def timeline():
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=200)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
    ax.text(0.3, 5.7, "You pick between two prices,\na night apart", fontsize=17, fontweight="bold", va="top", linespacing=1.3)
    y = 2.6
    ax.plot([0.5, 9.5], [y, y], color=GRAY, lw=2)
    ax.add_patch(plt.Rectangle((2.3, y - 0.25), 2.4, 0.5, color=BLUE, alpha=0.25, lw=0))
    ax.text(3.5, y + 0.55, "closing auction\norders collected", ha="center", fontsize=12, color=BLUE)
    for x, t, lab, c in ((2.3, "14:30", "last price\nbefore auction", GREY2), (4.7, "14:45", "one closing\nprice (A)", BLUE),
                         (8.5, "next morning", "opening\nprice (B)", ORANGE)):
        ax.plot([x], [y], "o", ms=12, color=c)
        ax.text(x, y - 0.5, t, ha="center", va="top", fontsize=13, fontweight="bold")
        ax.text(x, y - 1.05, lab, ha="center", va="top", fontsize=12, color=GREY2)
    ax.text(6.6, y + 0.2, "night", ha="center", fontsize=12, color=GREY2)
    ax.text(0.3, 0.2, "Schematic of HOSE hours. Source: HOSE trading regulation.", fontsize=10.5, color=GREY2)
    fig.savefig(HERE / "1_timeline.png"); plt.close(fig)


def deciles():
    P, cal = A.load_panel()
    X, _ = A.build(P, cal, A.universe(P, cal))
    X["ab"] = X.a - X.groupby("date").a.transform("mean")
    X["onm"] = X.on - X.groupby("date").on.transform("mean")
    X["dec"] = np.ceil(X.groupby("date").ab.rank(pct=True) * 10).clip(1, 10).astype(int)
    t = X.groupby(["date", "dec"])[["ab", "onm"]].mean().groupby("dec").mean() * 1e4
    t.round(2).to_csv(HERE / "deciles.csv")
    fig, ax = frame("Stocks pushed up in the auction\nlag the market overnight",
                    "Top ~100 HOSE stocks, Jan 2024 to Nov 2026. Source: VCI data, own calculation.",
                    bottom=0.21, left=0.13)
    ax.bar(t.index, t.onm, color=[ORANGE if v < 0 else BLUE for v in t.onm])
    ax.axhline(0, color=INK, lw=1)
    ax.set_xticks([1, 10], ["pushed down\nmost", "pushed up\nmost"])
    ax.set_ylabel("next overnight move vs market, bp")
    fig.savefig(HERE / "2_deciles.png"); plt.close(fig)


def by_year():
    rob = pd.read_csv(RES / "robustness.csv").set_index("test")
    ph = pd.read_csv(RES / "posthoc.csv").set_index("test")
    years = [2024, 2025, 2026]
    a = [rob.loc[f"year {y}", "gain_bp"] for y in years]
    b = [ph.loc[f"registered placebo, {y}", "bp"] for y in years]
    fig, ax = frame("The auction's extra effect over ordinary\nlate trading was small in 2024",
                    "Gain in basis points. 2026 runs to 17 Nov. Source: own calculation.", top=0.73, bottom=0.14)
    x = np.arange(3)
    for off, v, c, lab in ((-0.2, a, BLUE, "ranked on the auction move"), (0.2, b, GRAY, "ranked on the 14:15-14:30 move")):
        ax.bar(x + off, v, 0.38, color=c, label=lab)
        for xi, vi in zip(x + off, v):
            ax.text(xi, vi + 0.4, f"{vi:.1f}", ha="center", fontsize=12)
    ax.set_xticks(x, years); ax.set_ylim(0, 27)
    ax.legend(frameon=False, loc="upper left", fontsize=12, bbox_to_anchor=(0, 1.14))
    fig.savefig(HERE / "3_by_year.png"); plt.close(fig)


def sides():
    v = pd.read_csv(RES / "validation.csv").set_index("test")
    r = v.loc[["raw seller: all", "raw buyer: all"]]
    fig, ax = frame("Buyers saved money.\nSellers may not have.",
                    "Line: 95% confidence range. Jan 2024 to Nov 2026. Source: own calculation.", size=(7, 5.6), top=0.78, bottom=0.17)
    ax.bar([0, 1], r.bp, 0.55, color=[ORANGE, BLUE])
    ax.errorbar([0, 1], r.bp, yerr=[r.bp - r.ci_lo, r.ci_hi - r.bp], fmt="none", ecolor=INK, capsize=6, lw=1.5)
    for x, val in zip([0, 1], r.bp):
        ax.text(x + 0.31, val, f"{val:.1f}", va="center", fontsize=13)
    ax.axhline(0, color=INK, lw=1)
    ax.set_xlim(-0.5, 1.55)
    ax.set_xticks([0, 1], ["sell in the auction,\nnot next morning", "buy in the auction,\nnot next morning"])
    ax.set_ylabel("saving, bp (market not removed)")
    fig.savefig(HERE / "4_sides.png"); plt.close(fig)


if __name__ == "__main__":
    timeline(); deciles(); by_year(); sides()
    print(pd.read_csv(HERE / "deciles.csv").to_string(index=False))
