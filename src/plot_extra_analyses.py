# -*- coding: utf-8 -*-
"""
plot_extra_analyses.py -- candidate additional figures (pure pandas/matplotlib;
reads existing outputs, no model solve).

  X1_climate_scissors.png   net climate effect of leakage vs upstream methane
  X2_fate_of_freed_gas.png  where the displaced gas goes (mass-balance split)
  X4_complete_pricing.png   asymmetric vs lifecycle-complete carbon price
  extra_headline_numbers.csv  cumulative relocated gas / emissions, 2025-2050

(X3, the 2-D policy phase diagram, needs a model sweep: run_phase_diagram.py)

Run:  runfile("src/plot_extra_analyses.py", wdir=os.getcwd())
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src._nature_style import apply_nature_style, panel_label

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_OUT = os.path.join(_ROOT, "outputs")
_FIG = os.path.join(_OUT, "figures")

# lifecycle intensities (Methods): I_gas = A + B*r ; coal fixed
A = 74.5
B = {"GWP100": 6.1, "GWP20": 16.8}
I_COAL = {"GWP100": 108.0, "GWP20": 126.0}
MT = 0.036                       # (gCO2e/MJ x BCM) -> Mt CO2e
R_LO, R_C, R_HI = 1.5, 2.5, 3.7
C100, C20 = "#1b7f72", "#c7901f"
SAGE, BRICK, GREY, SAND = "#6E8A74", "#A8705E", "#9A9A96", "#CFC6B2"


def _trapz(years, vals):
    """Integrate an annual rate sampled at (possibly non-annual) years -> BCM."""
    y, v = np.asarray(years, float), np.asarray(vals, float)
    return float(np.sum(0.5 * (v[1:] + v[:-1]) * np.diff(y)))


def _cases():
    """Per-year ledgers for the central case (no carbon price) and the highest
    carbon price in the sweep, from outputs/carbon_sweep_years.csv."""
    cs = pd.read_csv(os.path.join(_OUT, "carbon_sweep_years.csv"))
    lo_p, hi_p = cs["carbon_price_USD_tCO2"].min(), cs["carbon_price_USD_tCO2"].max()
    lo = cs[cs["carbon_price_USD_tCO2"] == lo_p].sort_values("Year")
    hi = cs[cs["carbon_price_USD_tCO2"] == hi_p].sort_values("Year")
    return lo, hi, float(hi_p)


def climate_scissors():
    """Net climate effect of the leaked gas (marginal ledger: each leaked unit
    displaces coal one-for-one) as a function of the upstream methane rate."""
    lo, hi, hi_p = _cases()
    span = float(lo["Year"].max() - lo["Year"].min())
    L_lo = _trapz(lo["Year"], lo["leak"]) / span      # mean leak, BCM/yr
    L_hi = _trapz(hi["Year"], hi["leak"]) / span
    r = np.linspace(0, 6, 300)
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    ax.axvspan(R_LO, R_HI, color="0.86", alpha=0.6, zorder=0)
    ax.axhline(0, color="#222", lw=0.8, zorder=2)
    ax.axvline(R_C, color="0.5", ls=":", lw=0.9, zorder=1)
    for h, col, lab in (("GWP20", C20, "20-year GWP"), ("GWP100", C100, "100-year GWP")):
        ax.plot(r, L_hi * (A + B[h] * r - I_COAL[h]) * MT, color=col, lw=1.8, zorder=4,
                label=f"{lab}, carbon price \\${hi_p:.0f}/tCO$_2$")
        ax.plot(r, L_lo * (A + B[h] * r - I_COAL[h]) * MT, color=col, lw=1.2, ls="--", zorder=4,
                label=f"{lab}, no carbon price")
        r0 = (I_COAL[h] - A) / B[h]
        ax.scatter([r0], [0], s=24, color=col, edgecolor="white", lw=0.6, zorder=5)
        ax.annotate(f"{r0:.1f}%", (r0, 0), xytext=(4, -9), textcoords="offset points",
                    fontsize=6.5, color=col)
    y0, y1 = ax.get_ylim()
    ax.fill_between(r, 0, y1, color=BRICK, alpha=0.06, zorder=0)
    ax.fill_between(r, y0, 0, color=SAGE, alpha=0.08, zorder=0)
    ax.set_ylim(y0, y1); ax.set_xlim(0, 6)
    ax.text(0.1, y1 * 0.9, "leakage raises emissions", fontsize=6.5, color=BRICK, va="top")
    ax.text(0.1, y0 * 0.93, "leakage lowers emissions", fontsize=6.5, color=SAGE, va="bottom")
    ax.text((R_LO + R_HI) / 2, y0 * 0.97, "measured range", ha="center", va="bottom",
            fontsize=6, color="0.4")
    ax.set_xlabel("Upstream methane-leakage rate (% of throughput)")
    ax.set_ylabel("Net emissions change from leakage\n(Mt CO$_2$e yr$^{-1}$, 2025\u20132050 mean)")
    ax.legend(loc="lower right", fontsize=5.5)
    fig.tight_layout()
    fig.savefig(os.path.join(_FIG, "X1_climate_scissors.png"), dpi=300)
    plt.close(fig)
    print(f"X1 written (mean leak {L_lo:.1f} BCM/yr central, {L_hi:.1f} at ${hi_p:.0f}/tCO2)")


def fate_of_freed_gas():
    """Mass-balance split of the displaced US->Mexico volume.
    Mexican side : displaced imports = domestic shale + demand priced out.
    US side      : freed gas = re-exported (leak) + left unproduced."""
    lo, hi, hi_p = _cases()
    er = lo[lo["Displaced"] > 0.5]
    yrs = er["Year"].astype(int).tolist()
    disp, leak, loss = er["Displaced"].values, er["leak"].clip(lower=0).values, er["MexDemandLoss"].values
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 3.0), gridspec_kw=dict(width_ratios=[1, 1, 0.62]))
    x = np.arange(len(yrs)); w = 0.66
    tick = dict(rotation=90) if len(yrs) > 6 else {}

    ax = axs[0]                                   # Mexican side
    ax.bar(x, disp - loss, w, color="#5E7488", label="replaced by Mexican shale")
    ax.bar(x, loss, w, bottom=disp - loss, color=SAND, label="demand priced out")
    ax.set_xticks(x); ax.set_xticklabels(yrs, **tick)
    ax.set_ylabel("BCM yr$^{-1}$"); ax.legend(loc="upper left")
    panel_label(ax, "a")
    ax.set_title("How Mexico replaces the imports", loc="left", fontsize=7)

    ax = axs[1]                                   # US side, central case
    ax.bar(x, disp - leak, w, color=GREY, label="left unproduced")
    ax.bar(x, leak, w, bottom=disp - leak, color=BRICK, label="re-exported (leakage)")
    ax.set_xticks(x); ax.set_xticklabels(yrs, **tick); ax.legend(loc="upper left")
    ax.set_ylim(0, disp.max() * 1.25)
    panel_label(ax, "b")
    ax.set_title("Fate of the freed US gas (no carbon price)", loc="left", fontsize=7)

    ax = axs[2]                                   # cumulative: central vs carbon-priced
    for xi, d in zip((0, 1), (lo, hi)):
        D = _trapz(d["Year"], d["Displaced"]); l = _trapz(d["Year"], d["leak"].clip(lower=0))
        ax.bar(xi, D - l, w, color=GREY); ax.bar(xi, l, w, bottom=D - l, color=BRICK)
        ax.text(xi, D * 1.02, f"{100 * l / D:.0f}%", ha="center", fontsize=6, color=BRICK)
        top = D
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["no carbon\nprice", f"\\${hi_p:.0f}/tCO$_2$\non coal"])
    ax.set_ylabel("BCM, cumulative 2025\u20132050")
    ax.set_ylim(0, top * 1.2)
    panel_label(ax, "c")
    ax.set_title("Cumulative", loc="left", fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(_FIG, "X2_fate_of_freed_gas.png"), dpi=300)
    plt.close(fig)
    print("X2 written")


def complete_pricing():
    """Fig. 6. (a) Leakage under carbon prices as they exist, by region, for two
    carbon-accounting rules (outputs/realistic_pricing.csv, from
    run_realistic_pricing.py). (b) A uniform carbon price under three designs,
    the coal-only design being an upper bound (outputs/pricing_designs.csv,
    from run_reviewer_robustness.py)."""
    p_real = os.path.join(_OUT, "realistic_pricing.csv")
    p_des = os.path.join(_OUT, "pricing_designs.csv")
    if not (os.path.exists(p_real) and os.path.exists(p_des)):
        print("X4 skipped: run run_realistic_pricing.py and run_reviewer_robustness.py first")
        return
    STEEL, LIGHT = "#5E7488", "#A9B4BE"
    real = pd.read_csv(p_real); des = pd.read_csv(p_des)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.2),
                                 gridspec_kw=dict(width_ratios=[1.15, 1.0]))

    # ---- a: regional prices, two accounting rules
    levels = ["no carbon price", "today's regional prices", "regional prices x2",
              "regional prices x3", "all regions at EU price"]
    labels = ["no carbon\nprice", "today's\nprices", "today's\n\u00d72",
              "today's\n\u00d73", "all regions\nat EU price"]
    comb = real[real.Accounting.str.startswith("combustion")].set_index("Level").cum_ESL
    life = real[real.Accounting.str.startswith("including")].set_index("Level").cum_ESL
    w = 0.38
    for i, lv in enumerate(levels):
        if lv == "no carbon price":
            ax.bar(i, comb[lv], 2 * w, color="#C9C9C5")
            ax.text(i, comb[lv] + 0.8, f"{comb[lv]:.0f}", ha="center", fontsize=6)
            continue
        ax.bar(i - w / 2, comb[lv], w, color=BRICK,
               label="combustion only (regular)" if i == 1 else None)
        ax.bar(i + w / 2, life[lv], w, color=STEEL,
               label="including extraction" if i == 1 else None)
        ax.text(i - w / 2, comb[lv] + 0.8, f"{comb[lv]:.0f}", ha="center", fontsize=6)
        ax.text(i + w / 2, life[lv] + 0.8, f"{life[lv]:.0f}", ha="center", fontsize=6)
    ax.set_xticks(range(len(levels))); ax.set_xticklabels(labels, fontsize=6)
    ax.set_ylabel("Energy Sovereignty Leakage (%)\n(cumulative 2025\u20132050)", fontsize=6.5)
    ax.set_ylim(0, 75); ax.tick_params(axis="y", labelsize=6)
    ax.legend(loc="upper left", title="Carbon accounting", fontsize=6,
              title_fontsize=6, frameon=False)
    ax.set_title("a", loc="left", fontweight="bold", fontsize=8)

    # ---- b: uniform price, three designs
    styles = [("coal-only", "o-", BRICK, "coal only (upper bound)"),
              ("both life-cycle", "s--", STEEL, "life cycle, both fuels"),
              ("coal + gas LC", "^:", LIGHT, "coal combustion + gas life cycle")]
    for key, fmt, col, lab in styles:
        d = des[des.Design == key]
        bx.plot(d.carbon_price, d.cum_ESL, fmt, color=col, ms=3.5, label=lab)
    bx.set_xlabel("Uniform carbon price (\\$/tCO$_2$)", fontsize=6.5)
    bx.set_ylim(0, 75); bx.tick_params(labelsize=6)
    bx.legend(loc="upper left", fontsize=6, frameon=False)
    bx.set_title("b", loc="left", fontweight="bold", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(_FIG, "X4_complete_pricing.png"), dpi=300)
    plt.close(fig)
    print("X4 written")


def headline_numbers():
    """Cumulative relocated gas and (marginal-ledger) emissions over the model
    horizon, without a carbon price and at the highest carbon price swept."""
    lo, hi, hi_p = _cases()
    rows = []
    for name, d in (("no carbon price", lo), (f"carbon price ${hi_p:.0f}/tCO2", hi)):
        D = _trapz(d["Year"], d["Displaced"]); cum = _trapz(d["Year"], d["leak"].clip(lower=0))
        rows += [dict(case=name, item="cumulative gas displaced from US-Mexico trade (BCM)", value=round(D, 0)),
                 dict(case=name, item="cumulative gas relocated abroad (BCM)", value=round(cum, 0)),
                 dict(case=name, item="cumulative leakage share (%)", value=round(100 * cum / D, 1))]
        for rr in (R_LO, R_C, R_HI):
            for h in ("GWP100", "GWP20"):
                rows.append(dict(case=name, item=f"cumulative net emissions, methane {rr}%, {h} (Mt CO2e)",
                                 value=round(cum * (A + B[h] * rr - I_COAL[h]) * MT, 0)))
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(_OUT, "extra_headline_numbers.csv"), index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    apply_nature_style()
    os.makedirs(_FIG, exist_ok=True)
    climate_scissors()
    fate_of_freed_gas()
    complete_pricing()
    headline_numbers()
