"""One look for all figures: serif type, thin axes, two main colours and grey."""
from __future__ import annotations

BLUE, ORANGE, INK, MUTED, BAND, PALE = "#2a6db0", "#e07b28", "#222222", "#6b7280", "#e8eaed", "#b8c0ca"

RC = {"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"], "mathtext.fontset": "stix",
      "font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED, "text.color": INK,
      "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "axes.titlesize": 11.5, "axes.titlelocation": "left",
      "legend.frameon": False, "legend.fontsize": 10, "savefig.dpi": 220, "axes.unicode_minus": True}


def pyplot():
    """Matplotlib without a window, in the look of the project."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update(RC)
    return plt


def save(fig, path):
    fig.savefig(path, bbox_inches="tight", pad_inches=0.06)
    fig.clf()
