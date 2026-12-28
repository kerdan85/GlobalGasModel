# -*- coding: utf-8 -*-
"""
plot_fancy.py -- flow-style candidate figures (pure pandas/matplotlib).

  Y1_trade_alluvial.png   who supplies whom: exporter -> importer ribbons, first vs last model year
  Y2_displaced_sankey.png where the displaced US->Mexico gas goes (cumulative),
                          below vs above the leakage threshold

Run:  runfile("src/plot_fancy.py", wdir=os.getcwd())
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Rectangle
from src._nature_style import apply_nature_style, panel_label

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_OUT = os.path.join(_ROOT, "outputs")
_FIG = os.path.join(_OUT, "figures")

INK = "#3A3A38"
GROUP = {"USA": "North America", "CANADA": "North America",
         "RUSSIA": "Russia & Central Asia", "CENTRAL_ASIA": "Russia & Central Asia",
         "CASPIAN_REGION": "Russia & Central Asia",
         "QATAR": "Middle East", "GULF_STATES": "Middle East", "IRAN": "Middle East",
         "NORTH_AFRICA": "Africa", "SUBSAHARAN_AFRICA": "Africa",
         "AUSTRALIA": "Australia"}
GCOL = {"North America": "#A8705E", "Russia & Central Asia": "#5E7488",
        "Middle East": "#C2A45C", "Africa": "#6E8A74", "Australia": "#8C7A99"}
NICE = {"USA": "United States", "CANADA": "Canada", "RUSSIA": "Russia",
        "CENTRAL_ASIA": "Central Asia", "CASPIAN_REGION": "Caspian",
        "QATAR": "Qatar", "GULF_STATES": "Gulf States", "IRAN": "Iran",
        "NORTH_AFRICA": "North Africa", "SUBSAHARAN_AFRICA": "Sub-Saharan Africa",
        "AUSTRALIA": "Australia", "CHINA": "China", "EUROPE": "Europe",
        "SOUTH_ASIA": "South Asia", "SOUTHEAST_ASIA": "Southeast Asia",
        "NORTHEAST_ASIA": "Northeast Asia", "LATIN_AMERICA": "Latin America",
        "MEXICO": "Mexico"}


def ribbon(ax, x0, y0a, y0b, x1, y1a, y1b, color, alpha=0.55, z=2):
    """Smooth band from the segment [y0a,y0b] at x0 to [y1a,y1b] at x1."""
    xm = (x0 + x1) / 2.0
    verts = [(x0, y0a), (xm, y0a), (xm, y1a), (x1, y1a),
             (x1, y1b), (xm, y1b), (xm, y0b), (x0, y0b), (x0, y0a)]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
             Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), fc=color, ec="none", alpha=alpha, zorder=z))


def _flows(year):
    t = pd.read_csv(os.path.join(_OUT, "trade_flows.csv"))
    p = pd.read_csv(os.path.join(_ROOT, "data", "producers.csv"))
    m = dict(zip(p["Node"], p["MarketBus"]))
    t = t[t["Year"] == year].copy()
    t["src"] = t["From"].map(lambda n: m.get(n, n)).replace({"US_LNG": "USA"})
    t["dst"] = t["To"].map(lambda n: m.get(n, n))
    t = t[(t["src"] != t["dst"]) & (t["dst"] != "US_LNG") & (t["Flow"] > 1)]
    return t.groupby(["src", "dst"])["Flow"].sum().reset_index()


def _alluvial(ax, f, scale, src_order, dst_order, gap):
    xl, xr, bw = 0.0, 1.0, 0.035
    def stack(keys, col):
        pos, y = {}, 0.0
        for k in keys:
            h = f.loc[f[col] == k, "Flow"].sum() * scale
            if h <= 0:
                continue
            pos[k] = [y, y + h]; y += h + gap
        return pos, y - gap
    sp, hs = stack(src_order, "src"); dp, hd = stack(dst_order, "dst")
    top = max(hs, hd)
    for pos, h in ((sp, hs), (dp, hd)):           # centre both columns
        off = (top - h) / 2.0
        for k in pos:
            pos[k] = [pos[k][0] + off, pos[k][1] + off]
    cs = {k: v[0] for k, v in sp.items()}; cd = {k: v[0] for k, v in dp.items()}
    for s in src_order:
        for d in dst_order:
            v = f.loc[(f["src"] == s) & (f["dst"] == d), "Flow"].sum() * scale
            if v <= 0:
                continue
            col = GCOL.get(GROUP.get(s), "#9A9A96")
            hot = (d == "MEXICO")
            ribbon(ax, xl + bw, cs[s], cs[s] + v, xr - bw, cd[d], cd[d] + v, col,
                   alpha=0.85 if hot else 0.45, z=3 if hot else 2)
            cs[s] += v; cd[d] += v
    for k, (a, b) in sp.items():
        ax.add_patch(Rectangle((xl, a), bw, b - a, fc=GCOL.get(GROUP.get(k), "#9A9A96"), ec="none", zorder=4))
        ax.text(xl - 0.02, (a + b) / 2, NICE.get(k, k), ha="right", va="center", fontsize=6, color=INK)
    for k, (a, b) in dp.items():
        ax.add_patch(Rectangle((xr - bw, a), bw, b - a, fc="#6B6B68", ec="none", zorder=4))
        ax.text(xr + 0.02, (a + b) / 2, NICE.get(k, k), ha="left", va="center", fontsize=6,
                color=INK, fontweight="bold" if k == "MEXICO" else "normal")
    ax.set_xlim(-0.42, 1.36); ax.axis("off")
    return top


def trade_alluvial(years=None):
    if years is None:
        from src.config import YEARS
        years = (YEARS[0], YEARS[-1])
    fs = {y: _flows(y) for y in years}
    allf = pd.concat(fs.values())
    grp_rank = list(GCOL)
    src_order = sorted(allf["src"].unique(),
                       key=lambda s: (grp_rank.index(GROUP.get(s, "Australia")),
                                      -allf.loc[allf["src"] == s, "Flow"].sum()))
    dst_order = allf.groupby("dst")["Flow"].sum().sort_values(ascending=False).index.tolist()
    tot = max(f["Flow"].sum() for f in fs.values())
    scale = 1.0 / tot; gap = 0.018
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 4.4))
    tops = []
    for ax, y, lab in zip(axs, years, "ab"):
        tops.append(_alluvial(ax, fs[y], scale, src_order, dst_order, gap))
        ax.text(0.5, 1.0, f"{y}   ({fs[y]['Flow'].sum():,.0f} BCM traded)", transform=ax.transAxes,
                ha="center", va="bottom", fontsize=7, color=INK)
        ax.text(-0.02, 1.0, lab, transform=ax.transAxes, fontsize=8, fontweight="bold", va="bottom")
    ymax = max(tops)
    for ax in axs:
        ax.set_ylim(ymax + 0.01, -0.01)           # same scale; largest flows on top
    handles = [Rectangle((0, 0), 1, 1, fc=c, ec="none") for c in GCOL.values()]
    fig.legend(handles, GCOL.keys(), loc="lower center", ncol=5, fontsize=6.5,
               title="Exporting region", title_fontsize=6.5, handlelength=1.2, columnspacing=1.4)
    fig.tight_layout(rect=[0, 0.07, 1, 0.97])
    fig.savefig(os.path.join(_FIG, "Y1_trade_alluvial.png"), dpi=300)
    plt.close(fig)
    print("Y1 written")


def _pair(fs, titles, fname):
    """Two alluvial panels on a common scale and a common region order."""
    allf = pd.concat(fs)
    grp_rank = list(GCOL)
    src_order = sorted(allf["src"].unique(),
                       key=lambda s: (grp_rank.index(GROUP.get(s, "Australia")),
                                      -allf.loc[allf["src"] == s, "Flow"].sum()))
    dst_order = allf.groupby("dst")["Flow"].sum().sort_values(ascending=False).index.tolist()
    scale = 1.0 / max(f["Flow"].sum() for f in fs); gap = 0.018
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 4.4))
    tops = []
    for ax, f, title, lab in zip(axs, fs, titles, "ab"):
        tops.append(_alluvial(ax, f, scale, src_order, dst_order, gap))
        ax.text(0.5, 1.0, f"{title}   ({f['Flow'].sum():,.0f} BCM traded)", transform=ax.transAxes,
                ha="center", va="bottom", fontsize=7, color=INK)
        ax.text(-0.02, 1.0, lab, transform=ax.transAxes, fontsize=8, fontweight="bold", va="bottom")
    for ax in axs:
        ax.set_ylim(max(tops) + 0.01, -0.01)
    handles = [Rectangle((0, 0), 1, 1, fc=c, ec="none") for c in GCOL.values()]
    fig.legend(handles, GCOL.keys(), loc="lower center", ncol=5, fontsize=6.5,
               title="Exporting region", title_fontsize=6.5, handlelength=1.2, columnspacing=1.4)
    fig.tight_layout(rect=[0, 0.07, 1, 0.97])
    fig.savefig(os.path.join(_FIG, fname), dpi=300)
    plt.close(fig)
    print(fname, "written")


def scenario_alluvial(year=None, case="no carbon price", fname="Y3_scenario_alluvial.png"):
    """Reference vs sovereignty trade pattern in one year (default: last model
    year), from outputs/scenario_flows.csv (run_scenario_flows.py)."""
    p = os.path.join(_OUT, "scenario_flows.csv")
    if not os.path.exists(p):
        print("Y3 skipped: run run_scenario_flows.py first"); return
    d = pd.read_csv(p)
    year = int(d["Year"].max()) if year is None else year
    d = d[(d["Year"] == year) & (d["Case"] == case)]
    fs = [d[d["Scenario"] == s][["src", "dst", "Flow"]] for s in ("reference", "sovereignty")]
    _pair(fs, [f"Reference, {year}", f"Sovereignty, {year}"], fname)


def _case_label(c):
    """'carbon price $42/tCO2' -> mathtext-safe label with a subscript."""
    return c.replace("$", chr(92) + "$").replace("tCO2", "tCO$_2$")


def scenario_grid(year=None, fname="Y4_scenario_grid.png", rows=None):
    """Main-text figure: reference vs sovereignty trade pattern (columns) with
    no carbon price and with a carbon price on coal (rows), plus the change in
    US exports by destination. Needs outputs/scenario_flows.csv."""
    p = os.path.join(_OUT, "scenario_flows.csv")
    if not os.path.exists(p):
        print("Y4 skipped: run run_scenario_flows.py first"); return
    d = pd.read_csv(p)
    d_all = d.copy()
    year = int(d["Year"].max()) if year is None else year
    d = d[d["Year"] == year]
    seen = list(dict.fromkeys(d["Case"]))
    pref = ["no carbon price", "today's carbon prices",
            "EU price everywhere, combustion priced",
            "EU price everywhere, extraction also priced"]
    cases = [c for c in pref if c in seen] + sorted(c for c in seen if c not in pref)
    grid = [c for c in (rows or cases[:2]) if c in cases][:2]
    scen = ("reference", "sovereignty")
    fs = {(c, s): d[(d["Case"] == c) & (d["Scenario"] == s)][["src", "dst", "Flow"]]
          for c in cases for s in scen}
    allf = pd.concat(fs.values())
    grp_rank = list(GCOL)
    src_order = sorted(allf["src"].unique(),
                       key=lambda s: (grp_rank.index(GROUP.get(s, "Australia")),
                                      -allf.loc[allf["src"] == s, "Flow"].sum()))
    dst_order = allf.groupby("dst")["Flow"].sum().sort_values(ascending=False).index.tolist()
    scale = 1.0 / max(f["Flow"].sum() for f in fs.values()); gap = 0.018

    fig = plt.figure(figsize=(7.2, 9.4))
    gs = fig.add_gridspec(2, 2, hspace=0.09, wspace=0.05,
                          left=0.02, right=0.98, top=0.972, bottom=0.335)
    labels = iter("abcd"); tops, axs = [], []
    for r, c in enumerate(grid):
        for k, s in enumerate(scen):
            ax = fig.add_subplot(gs[r, k]); axs.append(ax)
            f = fs[(c, s)]
            tops.append(_alluvial(ax, f, scale, src_order, dst_order, gap))
            ctxt = _case_label(c)
            ax.text(0.5, 1.0, f"{s.capitalize()}, {ctxt}"
                              f"   ({f['Flow'].sum():,.0f} BCM)",
                    transform=ax.transAxes, ha="center", va="bottom", fontsize=6.5, color=INK)
            ax.text(-0.02, 1.0, next(labels), transform=ax.transAxes, fontsize=8,
                    fontweight="bold", va="bottom")
    for ax in axs:
        ax.set_ylim(max(tops) + 0.01, -0.01)

    # ---- e: CUMULATIVE change in US exports by destination over the horizon
    # (sovereignty minus reference, trapezoid over the solved years). Mexico,
    # whose imports are the displaced volume itself, is left out of the bars.
    from src.yeartab import integrate
    ax = fig.add_axes([0.12, 0.085, 0.84, 0.185])
    usa = d_all[d_all["src"] == "USA"]
    yrs = sorted(usa["Year"].unique())

    def _cum(c, s):
        t = (usa[(usa["Case"] == c) & (usa["Scenario"] == s)]
             .pivot_table(index="Year", columns="dst", values="Flow", aggfunc="sum")
             .reindex(yrs).fillna(0.0))
        return pd.Series({k: integrate(yrs, t[k].values) for k in t.columns})

    delta = pd.DataFrame({c: _cum(c, "sovereignty").sub(_cum(c, "reference"), fill_value=0.0)
                          for c in cases}).fillna(0.0)
    delta = delta.drop(index="MEXICO", errors="ignore")
    delta = delta[(delta.abs() > 5).any(axis=1)]
    delta = delta.loc[delta.abs().max(axis=1).sort_values(ascending=False).index]
    x = np.arange(len(delta)); w = 0.8 / len(cases)
    cols = ["#9A9A96", "#D9B7A9", "#A8705E", "#5E7488"]
    span = max(delta.values.max() - min(delta.values.min(), 0), 1.0)
    for i, c in enumerate(cases):
        v = delta[c].values
        off = (i - (len(cases) - 1) / 2) * w
        ax.bar(x + off, v, w, color=cols[i % 4], label=_case_label(c))
        for xi, vi in zip(x + off, v):
            if abs(vi) >= 5:
                ax.text(xi, vi + (0.02 * span if vi >= 0 else -0.02 * span), f"{vi:+.0f}",
                        ha="center", va="bottom" if vi >= 0 else "top", fontsize=5, color=INK)
    ax.axhline(0, color=INK, lw=0.6)
    ax.set_xticks(x); ax.set_xticklabels([NICE.get(k, k) for k in delta.index])
    ax.set_ylabel(f"Cumulative change in US gas exports,\n{yrs[0]}\u2013{yrs[-1]} (sovereignty minus reference, BCM)")
    lo, hi = min(delta.values.min(), 0), delta.values.max()
    ax.set_ylim(lo - 0.12 * span, hi + 0.15 * span)
    ax.legend(loc="upper right", frameon=False)
    ax.text(-0.115, 1.02, "e", transform=ax.transAxes, fontsize=8, fontweight="bold", va="bottom")
    handles = [Rectangle((0, 0), 1, 1, fc=c, ec="none") for c in GCOL.values()]
    fig.legend(handles, GCOL.keys(), loc="lower center", ncol=5, fontsize=6.5, frameon=False,
               title="Exporting region (panels a\u2013d)", title_fontsize=6.5,
               handlelength=1.2, columnspacing=1.4)
    fig.savefig(os.path.join(_FIG, fname), dpi=300)
    plt.close(fig)
    print(fname, "written")


def displaced_sankey():
    """Cumulative 2025-2050 fate of the displaced gas: no carbon price vs the
    highest carbon price in outputs/carbon_sweep_years.csv."""
    import numpy as np
    cs = pd.read_csv(os.path.join(_OUT, "carbon_sweep_years.csv"))
    lo_p, hi_p = cs["carbon_price_USD_tCO2"].min(), cs["carbon_price_USD_tCO2"].max()

    def cum(price):
        d = cs[cs["carbon_price_USD_tCO2"] == price].sort_values("Year")
        yy = d["Year"].values.astype(float)

        def tz(c):
            v = d[c].clip(lower=0).values.astype(float)
            return float(np.sum(0.5 * (v[1:] + v[:-1]) * np.diff(yy)))
        return tz("Displaced"), tz("MexDemandLoss"), tz("leak")
    cases = {"lo": cum(lo_p), "hi": cum(hi_p)}
    y0, y1 = int(cs["Year"].min()), int(cs["Year"].max())
    STEEL, SAND, GREY, BRICK = "#5E7488", "#CFC6B2", "#9A9A96", "#A8705E"
    fig, axs = plt.subplots(2, 1, figsize=(7.0, 4.6))
    bw = 0.03

    def node(ax, x, a, b, col, txt, side):
        ax.add_patch(Rectangle((x - bw / 2, a), bw, b - a, fc=col, ec="none", zorder=4))
        ax.text(x + (bw if side == "r" else -bw), (a + b) / 2, txt,
                ha="left" if side == "r" else "right", va="center", fontsize=6.5, color=INK)

    for ax, key, lab, title in (
            (axs[0], "lo", "a", "No carbon price"),
            (axs[1], "hi", "b", f"Carbon price on coal, \\${hi_p:.0f}/tCO$_2$")):
        D, loss, leak = cases[key]
        g = 0.07 * D
        ax.add_patch(Rectangle((0.5 - bw / 2, 0), bw, D, fc=INK, ec="none", zorder=5))
        ax.text(0.5, -0.03 * D, f"US\u2192Mexico pipeline gas displaced\n{D:.0f} BCM ({y0}\u2013{y1})",
                ha="center", va="bottom", fontsize=6.5, color=INK)
        # Mexican side (left): shale + demand priced out
        sh = D - loss
        ribbon(ax, 0.5 - bw / 2, 0, sh, 0.12 + bw / 2, -g / 2, sh - g / 2, STEEL)
        ribbon(ax, 0.5 - bw / 2, sh, D, 0.12 + bw / 2, sh + g / 2, D + g / 2, SAND, alpha=0.8)
        node(ax, 0.12, -g / 2, sh - g / 2, STEEL, f"Mexican shale\n{sh:.0f} BCM", "l")
        node(ax, 0.12, sh + g / 2, D + g / 2, SAND, f"Mexican demand\npriced out, {loss:.0f} BCM", "l")
        # US side (right): unproduced + re-exported
        un = D - leak
        ribbon(ax, 0.5 + bw / 2, 0, un, 0.88 - bw / 2, -g / 2, un - g / 2, GREY)
        ribbon(ax, 0.5 + bw / 2, un, D, 0.88 - bw / 2, un + g / 2, D + g / 2, BRICK, alpha=0.85)
        node(ax, 0.88, -g / 2, un - g / 2, GREY, f"US gas left\nunproduced, {un:.0f} BCM", "r")
        node(ax, 0.88, un + g / 2, max(D, un + 0.01 * D) + g / 2, BRICK,
             f"re-exported as LNG\n{leak:.0f} BCM ({100 * leak / D:.0f}%)", "r")
        ax.set_xlim(-0.12, 1.14); ax.set_ylim(D + 1.3 * g, -g - 0.17 * D); ax.axis("off")
        ax.text(-0.12, -g - 0.16 * D, lab, fontsize=8, fontweight="bold", va="top")
        ax.text(-0.08, -g - 0.16 * D, title, fontsize=7, va="top", color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(_FIG, "Y2_displaced_sankey.png"), dpi=300)
    plt.close(fig)
    print("Y2 written")


if __name__ == "__main__":
    apply_nature_style()
    trade_alluvial()
    displaced_sankey()
    scenario_alluvial()
    scenario_grid()
