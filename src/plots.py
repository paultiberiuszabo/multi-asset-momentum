"""The four README charts."""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter, ScalarFormatter

COLORS = {"Momentum": "#257de0", "SPY": "#f47230", "60/40": "#00b894"}
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#c2c2c2",
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "axes.axisbelow": True,
    "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "legend.frameon": False,
    "figure.figsize": (9, 4.5), "savefig.dpi": 150,
})


def growth_chart(returns):
    fig, ax = plt.subplots(layout="constrained")
    for name in returns:
        ax.plot((1 + returns[name]).cumprod(), color=COLORS[name], lw=1.8, label=name)
    ax.set_yscale("log")
    ax.set_yticks([0.5, 1, 2, 4, 8])
    ax.yaxis.set_major_formatter(ScalarFormatter())
    ax.minorticks_off()
    ax.set(title="Growth of $1 after costs", ylabel="Value (log scale)")
    ax.legend()
    return fig


def drawdown_chart(returns):
    fig, ax = plt.subplots(layout="constrained")
    for name in returns:
        wealth = (1 + returns[name]).cumprod()
        ax.plot(wealth / wealth.cummax().clip(lower=1) - 1, color=COLORS[name], lw=1.3, label=name)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set(title="Drawdown: loss from the previous peak", ylabel="Drawdown")
    ax.legend(loc="lower right")
    return fig


def crisis_chart(crisis):
    fig, ax = plt.subplots(layout="constrained")
    x, width = np.arange(len(crisis)), 0.26
    for i, name in enumerate(crisis):
        bars = ax.bar(x + (i - 1) * (width + 0.02), crisis[name], width,
                      color=COLORS[name], label=name)
        ax.bar_label(bars, labels=[f"{v:+.1%}" for v in crisis[name]], padding=3, color=INK)
    ax.axhline(0, color="#c2c2c2", lw=1)
    ax.set_xticks(x, crisis.index)
    ax.margins(y=0.12)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set(title="Returns in three stress years", ylabel="Calendar-year return")
    ax.legend(loc="lower right")
    return fig


def bootstrap_chart(resampled, no_skill, observed):
    fig, ax = plt.subplots(layout="constrained")
    bins = np.linspace(min(no_skill.min(), resampled.min()), max(no_skill.max(), resampled.max()), 60)
    ax.hist(no_skill, bins, color="#c2c2c2", alpha=0.8, label="No-skill world (mean removed)")
    ax.hist(resampled, bins, histtype="step", lw=2, color=COLORS["Momentum"], label="Resampled history")
    ax.axvline(observed, color=INK, lw=1.5, ls="--", label=f"Actual Sharpe = {observed:.2f}")
    ax.set(title="Could it be luck? Sharpe ratios from 5,000 bootstrap histories",
           xlabel="Sharpe ratio", ylabel="Number of histories")
    ax.legend(fontsize=9)
    return fig
