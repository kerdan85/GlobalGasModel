# ==========================================================
# plot_thresholds.py
#
# Builds Fig. "ESL_thresholds" (file name kept for the LaTeX bundle): leakage
# as a DOSE-RESPONSE to the two forces that carry delivered US LNG past the
# coal-parity price:
#   (a) the reliability premium  (from outputs/esl_results_by_regime.csv)
#   (b) a carbon price on coal   (from outputs/carbon_sweep.csv)
#
# Line  = cumulative leakage share, integral(leak)/integral(displaced), 2025-2050
# Band  = interquartile range of the single-year leakage shares
# Dots  = single-year shares (panel a; panel b if carbon_sweep_years.csv exists)
# The single-year spread is shown honestly: which year a marginal market tips
# is not robust, the cumulative share is.
#
#   runfile("src/plot_thresholds.py", wdir=os.getcwd())
# Output: outputs/figures/ESL_thresholds.png
# ==========================================================

import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src._nature_style import apply_nature_style
from src.yeartab import cumulative_share
apply_nature_style()

PT = "#B9B4AA"      # single-year points
MEAN = "#8E4B3A"    # cumulative line
BAND = "#C99A86"    # interquartile band


def _root():
    """Find the repo root (the dir containing outputs/ or data/), so the
    script works whether it lives in src/ or the root, run from anywhere."""
    here = os.path.dirname(os.path.abspath(__file__))
    for c in (os.getcwd(), here, os.path.dirname(here)):
        if os.path.isdir(os.path.join(c, "outputs")) or os.path.isdir(os.path.join(c, "data")):
            return c
    return os.getcwd()


def _p(*parts):
    return os.path.join(_root(), *parts)


def _cum(g):
    return cumulative_share(g)


def _panel(ax, long, xcol, xlabel, letter, summary=None):
    """long: per-year ledger with column xcol; summary: optional table with
    xcol, cum_ESL, ESL_p25, ESL_p75 (used when the per-year file is absent)."""
    if long is not None:
        act = long[long["Displaced"] > 0.5]
        ax.scatter(act[xcol], act["ESL_pct"].clip(-5, 105), color=PT, s=7, lw=0,
                   zorder=2, label="single years")
        xs = sorted(long[xcol].unique())
        cum = [_cum(long[long[xcol] == x]) for x in xs]
        q = act.groupby(xcol)["ESL_pct"].quantile([0.25, 0.75]).unstack().reindex(xs)
        lo, hi = q[0.25].values, q[0.75].values
    else:
        s = summary.sort_values(xcol)
        xs, cum, lo, hi = s[xcol].values, s["cum_ESL"].values, s["ESL_p25"].values, s["ESL_p75"].values
    ax.fill_between(xs, lo, hi, color=BAND, alpha=0.35, lw=0, zorder=1,
                    label="interquartile range of years")
    ax.plot(xs, cum, "o-", color=MEAN, lw=1.6, ms=3.5, zorder=4,
            label="cumulative, 2025\u20132050")
    ax.axhline(0, color="black", lw=0.5)
    ax.set_ylim(-5, 105)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Energy Sovereignty Leakage (%)")
    ax.set_title(letter, loc="left", fontweight="bold")


def plot_thresholds():
    os.makedirs(_p("outputs", "figures"), exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0))

    fa = _p("outputs", "esl_results_by_regime.csv")
    if os.path.exists(fa):
        _panel(ax[0], pd.read_csv(fa), "reliability_premium",
               "Reliability premium (\\$/MMBtu)", "a")
        ax[0].legend(loc="upper left", frameon=False)
    else:
        ax[0].text(0.5, 0.5, "esl_results_by_regime.csv\nnot found",
                   ha="center", va="center", transform=ax[0].transAxes)

    fb, fby = _p("outputs", "carbon_sweep.csv"), _p("outputs", "carbon_sweep_years.csv")
    if os.path.exists(fby):
        _panel(ax[1], pd.read_csv(fby), "carbon_price_USD_tCO2",
               "Coal-only carbon price (\\$/tCO$_2$)", "b")
    elif os.path.exists(fb):
        _panel(ax[1], None, "carbon_price_USD_tCO2",
               "Coal-only carbon price (\\$/tCO$_2$)", "b", summary=pd.read_csv(fb))
    else:
        ax[1].text(0.5, 0.5, "carbon_sweep.csv\nnot found",
                   ha="center", va="center", transform=ax[1].transAxes)

    plt.tight_layout()
    out = _p("outputs", "figures", "ESL_thresholds.png")
    plt.savefig(out, dpi=300)
    plt.close(fig)
    print(f"Saved {out}")


if __name__ == "__main__":
    plot_thresholds()
