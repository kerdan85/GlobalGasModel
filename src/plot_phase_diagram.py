# -*- coding: utf-8 -*-
"""
plot_phase_diagram.py -- 2-D policy phase diagram of Energy Sovereignty Leakage.

Reads outputs/phase_diagram.csv (written by run_phase_diagram.py) and draws mean
cumulative 2025-2050 ESL over (carbon price, reliability premium), with the cell values
printed and a contour marking the switch-on level.

Output: outputs/figures/X3_phase_diagram.png
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from src._nature_style import apply_nature_style

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THRESHOLD = 10.0     # ESL (%) contour drawn as the switch-on frontier


def plot_phase_diagram(csv=None, out=None):
    apply_nature_style()
    csv = csv or os.path.join(_ROOT, "outputs", "phase_diagram.csv")
    out = out or os.path.join(_ROOT, "outputs", "figures", "X3_phase_diagram.png")
    df = pd.read_csv(csv)
    piv = df.pivot(index="reliability_premium", columns="carbon_price", values="ESL").sort_index()
    X, Y, Z = piv.columns.values, piv.index.values, piv.values
    cmap = LinearSegmentedColormap.from_list("esl", ["#F4F4F2", "#E9D9CF", "#C99A86", "#8E4B3A"])
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    im = ax.pcolormesh(X, Y, Z, cmap=cmap, vmin=0, vmax=max(40, np.nanmax(Z)), shading="nearest")
    if np.nanmax(Z) > THRESHOLD > np.nanmin(Z):
        ax.contour(X, Y, Z, levels=[THRESHOLD], colors="#222", linewidths=1.0, linestyles="--")
    for i, y in enumerate(Y):
        for j, x in enumerate(X):
            ax.text(x, y, f"{Z[i, j]:.0f}", ha="center", va="center", fontsize=5.5,
                    color="white" if Z[i, j] > 25 else "#333")
    ax.set_xlabel("Carbon price on coal (\\$/tCO$_2$)")
    ax.set_ylabel("Reliability premium (\\$/MMBtu)")
    cb = fig.colorbar(im, ax=ax, pad=0.02)
    cb.set_label("Cumulative leakage (%), 2025\u20132050")
    cb.outline.set_visible(False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(True)
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    plot_phase_diagram()
