"""Shared chart design system - every figure in the report reads as one system.

Conventions
  * Title (bold, left) + subtitle (grey, the 'so what' in numbers) above the plot.
  * A 'Takeaway' caption box under every chart (every chart states what it shows).
  * Grid on the value axis only; no top/right spines; direct labels instead of legends where possible.
  * Colour carries meaning, never decoration:
      BLUE  = neutral / main series      ORANGE = elevated churn risk
      GREEN = healthy / retained         GREY   = context, not significant
    Countries keep one fixed colour in every chart (France blue, Germany orange, Spain green).
Palette = validated categorical slots (light mode). Static PNGs for print: no hover layer needed.
"""
import textwrap
import matplotlib.pyplot as plt
from matplotlib import font_manager

BLUE, ORANGE, GREEN, YELLOW = "#257de0", "#f47230", "#00a37a", "#f2a600"
AQUA = GREEN
GREY, GREY_LIGHT = "#aab4be", "#e9edf1"
INK, INK2, GRID = "#1f2933", "#5f6b76", "#e6e9ed"
GEO_C = {"France": BLUE, "Germany": ORANGE, "Spain": GREEN}
TEXT, TEXT2 = INK, INK2  # backwards-compatible names

_fonts = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ["Segoe UI", "Calibri", "Arial", "DejaVu Sans"] if f in _fonts), "DejaVu Sans")

plt.rcParams.update({
    "font.family": FONT, "font.size": 10, "figure.dpi": 110, "savefig.dpi": 180, "savefig.bbox": "tight",
    "savefig.pad_inches": 0.25, "figure.facecolor": "white",
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 10,
    "axes.titlecolor": INK, "axes.labelcolor": INK2, "axes.labelsize": 9.5, "axes.edgecolor": "#c5ccd3",
    "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "xtick.major.size": 0, "ytick.major.size": 0, "text.color": INK,
    "legend.frameon": False, "legend.fontsize": 9, "lines.solid_capstyle": "round",
})


def header(fig, title, subtitle=None, top=None):
    """Figure-level title + subtitle, left-aligned to the figure edge."""
    if top is None:  # multi-panel figures carry panel titles, so they need more headroom
        top = 0.79 if len(fig.axes) > 1 else 0.84
    fig.subplots_adjust(top=top)
    fig.text(0.012, 0.985, title, fontsize=14.5, fontweight="bold", color=INK, va="top", ha="left")
    if subtitle:
        fig.text(0.012, 0.915, subtitle, fontsize=10.2, color=INK2, va="top", ha="left")


def caption(fig, text, width=None):
    """'Takeaway' box under the chart. Wraps to the figure width."""
    w = width or int(fig.get_figwidth() * 15.5)
    body = textwrap.fill("Takeaway: " + text, w)
    fig.text(0.012, -0.015, body, ha="left", va="top", fontsize=9.6, color=INK, linespacing=1.4,
             bbox=dict(boxstyle="round,pad=0.55", fc="#eef4fc", ec="#cfe0f5", lw=0.8))


def value_grid(ax, axis="y"):
    """Grid on the value axis only."""
    ax.grid(False)
    ax.grid(True, axis=axis, color=GRID, lw=0.8)


def pct_axis(ax, axis="y"):
    from matplotlib.ticker import FuncFormatter
    f = FuncFormatter(lambda v, _: f"{v:.0f}%")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(f)
