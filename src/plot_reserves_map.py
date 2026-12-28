# ==========================================================
# plot_reserves_map.py
#
# World map of unconventional (shale) gas resources. Default design (main):
# proportional symbols sized by technically-recoverable resource (TRR) and
# coloured by development status, on an Equal Earth projection, with a ranked
# bar chart of the same data. The earlier choropleth is kept as main_classic().
# The paper's focus countries -- the United States and Mexico -- are accented.
#
# This is an ORIGINAL figure built from public data
# (EIA/ARI technically-recoverable shale resource estimates;
# Energy Institute Statistical Review). It is not a reproduction
# of any copyrighted infographic.
#
# Dependencies (install on your machine):
#     pip install geopandas matplotlib shapely pandas
# World geometry is loaded from geopandas' bundled dataset, or
# downloaded once from the Natural Earth CDN if not bundled.
#
# Run (working dir = project root):
#     python -m src.plot_reserves_map
# Output: outputs/figures/Fig_unconventional_gas_map.{png,pdf}
# ==========================================================

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src._nature_style import apply_nature_style
apply_nature_style()
from matplotlib.patches import Patch, Rectangle

# Resolve output dir to the PROJECT ROOT (one level up from src/),
# so the figure lands in <root>/outputs/figures regardless of the
# working directory Spyder/Python is launched from.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_OUTDIR = os.path.join(_ROOT, "outputs", "figures")

# ----------------------------------------------------------
# Data: shale-gas technically-recoverable resource (TRR, tcm)
# and development status, keyed by ISO-3166 alpha-3 code.
# Sources: EIA/ARI (2013) world shale assessment; status after
# Energy Institute Statistical Review. Values are public and
# approximate -- adjust/extend as needed.
# ----------------------------------------------------------
STATUS_PRODUCER   = "Producing shale gas"
STATUS_PLANNED    = "Development planned"
STATUS_FRONTIER   = "Undeveloped"
STATUS_CONV       = "Conventional-gas potential"

DATA = {
    # iso3: (shale_gas_tcm, status)
    "USA": (17.6, STATUS_PRODUCER),
    "CAN": (16.2, STATUS_PRODUCER),
    "CHN": (31.6, STATUS_PRODUCER),
    "ARG": (22.7, STATUS_PRODUCER),
    # Australia: unconventional output is coal-seam gas; shale is undeveloped
    "AUS": (12.2, STATUS_FRONTIER),
    "MEX": (15.4, STATUS_FRONTIER),
    "DZA": (20.0, STATUS_FRONTIER),
    "ZAF": (11.0, STATUS_FRONTIER),
    "POL": (4.1,  STATUS_FRONTIER),
    "TUR": (0.7,  STATUS_FRONTIER),
    "GBR": (0.7,  STATUS_FRONTIER),
    # Saudi Arabia omitted: no assessed national resource (the 600 tcf figure
    # is an unofficial ministerial estimate, not in the EIA assessments).
    "ARE": (5.8,  STATUS_PLANNED),
    # Shale gas only. Russia's shale (285 tcf) is undeveloped -> frontier; its
    # (much larger) conventional gas is not shown. Conventional-only countries
    # (Iran, Qatar, Mozambique, Tanzania) were dropped: the figure is shale only.
    "RUS": (8.1,  STATUS_FRONTIER),
    "BRA": (6.9,  STATUS_FRONTIER),   # EIA/ARI 2013: 245 tcf
}

# Sequential warm (YlOrBr-style) ramp for development status: darkest =
# current producer, fading to light for frontier/conventional. Reads as
# "development intensity" and sits clearly against a cool ocean.
FILL = {
    STATUS_PRODUCER: "#99340a",   # dark burnt orange
    STATUS_PLANNED:  "#e6550d",   # orange
    STATUS_FRONTIER: "#fdae6b",   # light orange
    STATUS_CONV:     "#fee6ce",   # pale tan
}
NODATA     = "#dfe3e6"   # light warm grey land (contrasts with the ocean)
OCEAN      = "#cde0ea"   # soft blue ocean panel
LAND_EDGE  = "#4a4f54"   # dark grey country borders -> continents stay visible
ACCENT     = "#2b2b2b"   # US / Mexico accent edge (near-black, stands out on warm fills)

# countries to label with their TRR (largest holders + focus)
LABELS = ["USA", "MEX", "CAN", "ARG", "CHN", "AUS", "DZA", "SAU", "ZAF", "RUS"]
ISO_NAME = {"USA": "United States", "MEX": "Mexico", "CAN": "Canada",
            "ARG": "Argentina", "CHN": "China", "AUS": "Australia",
            "DZA": "Algeria", "SAU": "Saudi Arabia", "ZAF": "South Africa",
            "RUS": "Russia"}


def load_world():
    import geopandas as gpd
    # 1) bundled dataset (older geopandas)
    try:
        return gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
    except Exception:
        pass
    # 2) Natural Earth CDN (downloaded once; needs internet)
    url = ("https://naciscdn.org/naturalearth/110m/cultural/"
           "ne_110m_admin_0_countries.zip")
    return gpd.read_file(url)


def iso_column(world):
    for c in ("iso_a3", "ISO_A3", "ISO_A3_EH", "ADM0_A3", "SOV_A3"):
        if c in world.columns:
            return c
    raise KeyError("no ISO-3 column found in world geometry")


# ----------------------------------------------------------
# Redesigned figure (default): proportional-symbol map + ranked bars
# ----------------------------------------------------------
STATUS_ORDER = (STATUS_PRODUCER, STATUS_PLANNED, STATUS_FRONTIER)
COL = {STATUS_PRODUCER: "#33566E",    # deep steel blue
       STATUS_PLANNED:  "#7E9DB5",    # light steel
       STATUS_FRONTIER: "#B0614A",    # brick (Mexico's class)
       STATUS_CONV:     "#C9BFA6"}    # sand
TINT = {STATUS_PRODUCER: "#D5DEE5", STATUS_PLANNED: "#E3EAEF",
        STATUS_FRONTIER: "#F0DCD5", STATUS_CONV: "#EFEADD"}
LAND, EDGE, INK = "#ECEBE7", "#FFFFFF", "#2E2E2C"
NAMES = dict(ISO_NAME, POL="Poland", TUR="T\u00fcrkiye", GBR="United Kingdom",
             ARE="UAE", BRA="Brazil", IRN="Iran", QAT="Qatar", MOZ="Mozambique", TZA="Tanzania")
# label offsets in points (dx, dy) to keep names clear of neighbouring symbols
OFFSET = {"USA": (-36, -8), "MEX": (-32, -14), "CAN": (24, 18), "ARG": (26, -6),
          "CHN": (34, 10), "AUS": (-30, -14), "DZA": (-30, 12), "ARE": (30, -12),
          "ZAF": (-28, 4), "RUS": (28, 12)}


def _project(world):
    """Equal Earth if the local PROJ supports it, else Robinson, else lon/lat."""
    for crs in ("+proj=eqearth +datum=WGS84", "ESRI:54030"):
        try:
            return world.to_crs(crs)
        except Exception:
            continue
    return world.to_crs("EPSG:4326")


def main():
    import numpy as np
    os.makedirs(_OUTDIR, exist_ok=True)
    world = load_world()
    iso = iso_column(world)
    world = world[world[iso] != "ATA"].copy()
    world = _project(world)
    world["status"] = world[iso].map(lambda k: DATA.get(k, (None, None))[1])
    world["fill"] = world["status"].map(TINT).fillna(LAND)

    fig = plt.figure(figsize=(7.2, 3.5))
    gs = fig.add_gridspec(1, 2, width_ratios=[3.05, 1.0], wspace=0.02,
                          left=0.005, right=0.985, top=0.94, bottom=0.12)
    ax = fig.add_subplot(gs[0])

    # ---- a: map -------------------------------------------------------
    world.plot(ax=ax, color=world["fill"], edgecolor=EDGE, linewidth=0.3, zorder=1)
    # outline the focus countries, dropping small islands (Hawaii etc.)
    focus = world[world[iso].isin(["USA", "MEX"])].explode(index_parts=False)
    focus = focus[focus.area > 0.05 * focus.area.max()]
    focus.boundary.plot(ax=ax, edgecolor=INK, linewidth=0.7, zorder=2)

    K = 22.0                                   # symbol area (pt^2) per tcm
    for code, (tcm, status) in sorted(DATA.items(), key=lambda kv: -kv[1][0]):
        sub = world[world[iso] == code]
        if sub.empty or tcm <= 0:
            continue
        # anchor on the largest polygon (avoids Alaska / overseas territories)
        geom = sub.geometry.iloc[0]
        if geom.geom_type == "MultiPolygon":
            geom = max(geom.geoms, key=lambda g: g.area)
        pt = geom.representative_point()
        ax.scatter([pt.x], [pt.y], s=K * tcm, color=COL[status], alpha=0.9,
                   edgecolor="white", linewidth=0.6, zorder=4)
        if tcm >= 8:
            ax.annotate(f"{tcm:.0f}", (pt.x, pt.y), ha="center", va="center",
                        fontsize=5.5, color="white", fontweight="bold", zorder=5)
        if code in OFFSET:
            dx, dy = OFFSET[code]
            ax.annotate(NAMES.get(code, code), (pt.x, pt.y), xytext=(dx, dy),
                        textcoords="offset points", ha="left" if dx > 0 else "right",
                        va="center", fontsize=6,
                        fontweight="bold" if code in ("USA", "MEX") else "normal",
                        color=INK, zorder=6,
                        arrowprops=dict(arrowstyle="-", color="#8A8A86", lw=0.4,
                                        shrinkA=1,
                                        shrinkB=(K * tcm / np.pi) ** 0.5 + 0.5))
    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.margins(0.01)
    ax.text(0.0, 1.0, "a", transform=ax.transAxes, fontsize=8, fontweight="bold",
            va="bottom")

    # status key: one row under the map
    handles = [Patch(facecolor=COL[s], edgecolor="none", label=s) for s in STATUS_ORDER]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.02, 0.03),
               ncol=3, frameon=False, fontsize=5.5, handlelength=1.0,
               columnspacing=1.2, handletextpad=0.5)
    # size key: three reference circles in the empty south-east Pacific
    ax.text(0.02, 0.36, "Shale-gas resource", transform=ax.transAxes,
            fontsize=5.5, color=INK, va="center")
    for xf, v in zip((0.035, 0.095, 0.175), (5, 15, 30)):
        ax.scatter([xf], [0.22], s=K * v, transform=ax.transAxes, color="#B8B8B4",
                   edgecolor="white", linewidth=0.6, zorder=4, clip_on=False)
        ax.text(xf, 0.07, f"{v} tcm", transform=ax.transAxes, fontsize=5.5,
                color=INK, ha="center", va="center")

    # ---- b: ranked resource -------------------------------------------
    bx = fig.add_subplot(gs[1])
    rows = sorted(((c, v[0], v[1]) for c, v in DATA.items() if v[0] > 0),
                  key=lambda r: r[1])
    y = np.arange(len(rows))
    bx.barh(y, [r[1] for r in rows], color=[COL[r[2]] for r in rows], height=0.72)
    for yi, r in zip(y, rows):
        bx.text(r[1] + 0.6, yi, f"{r[1]:.0f}" if r[1] >= 1 else f"{r[1]:.1f}",
                va="center", fontsize=5.5, color=INK)
    bx.set_yticks(y)
    bx.set_yticklabels([NAMES.get(r[0], r[0]) for r in rows], fontsize=5.5)
    for lab, r in zip(bx.get_yticklabels(), rows):
        if r[0] in ("USA", "MEX"):
            lab.set_fontweight("bold")
    bx.set_xlim(0, max(r[1] for r in rows) * 1.18)
    bx.set_xlabel("Technically recoverable shale gas (tcm)", fontsize=5.5)
    bx.tick_params(axis="x", labelsize=5.5, length=2)
    bx.tick_params(axis="y", length=0)
    for s in ("top", "right", "left"):
        bx.spines[s].set_visible(False)
    bx.text(-0.42, 1.0, "b", transform=bx.transAxes, fontsize=8, fontweight="bold",
            va="bottom")

    png = os.path.join(_OUTDIR, "Fig_unconventional_gas_map.png")
    plt.savefig(png, dpi=300)
    plt.close(fig)
    print(f"Wrote {png}")


def main_classic():
    os.makedirs(_OUTDIR, exist_ok=True)
    world = load_world()
    iso = iso_column(world)
    world = world[world[iso] != "ATA"]  # drop Antarctica

    world["status"] = world[iso].map(lambda k: DATA.get(k, (None, None))[1])
    world["fill"] = world["status"].map(FILL).fillna(NODATA)

    # Flat, equirectangular (Plate Carree) view: keep the native lon/lat CRS so
    # the map is a clean RECTANGULAR world with straight meridians -- no curved
    # Robinson edges. The projection is therefore the identity.
    world = world.to_crs("EPSG:4326")

    def proj(lon, lat):
        return lon, lat

    fig, ax = plt.subplots(figsize=(13, 6.6))
    # soft blue ocean panel + a light graticule give a clean cartographic base
    ax.add_patch(Rectangle((-180, -58), 360, 143, facecolor=OCEAN,
                           edgecolor="#9fb8c6", lw=0.8, zorder=0))
    for gl in range(-120, 181, 60):
        ax.plot([gl, gl], [-58, 85], color="#b9d0dc", lw=0.4, zorder=0)
    for gt in range(-30, 61, 30):
        ax.plot([-180, 180], [gt, gt], color="#b9d0dc", lw=0.4, zorder=0)
    # every country gets a dark thin border so continents read clearly
    world.plot(ax=ax, color=world["fill"], edgecolor=LAND_EDGE, linewidth=0.35,
               zorder=1)
    focus = world[world[iso].isin(["USA", "MEX"])]
    focus.boundary.plot(ax=ax, edgecolor=ACCENT, linewidth=1.6, zorder=3)

    # labels with TRR (representative points are already in Robinson coords)
    for code in LABELS:
        sub = world[world[iso] == code]
        if sub.empty:
            continue
        pt = sub.geometry.representative_point().iloc[0]
        tcm, _ = DATA[code]
        txt = f"{ISO_NAME.get(code, code)}\n{tcm:.0f} tcm" if tcm > 0 else ISO_NAME.get(code, code)
        ax.annotate(txt, xy=(pt.x, pt.y), ha="center", va="center",
                    fontsize=7.5, fontweight="bold", color="#1a1a1a",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white",
                              ec="#bbbbbb", lw=0.5, alpha=0.92), zorder=5)

    # --- regional gas hub prices: the arbitrage that drives leakage ---
    # Illustrative recent $/MMBtu levels (Henry Hub cheap; Asian/European
    # LNG dear). VERIFY levels before submission.
    prices = [(-70, 12, "Henry Hub\n~\\$2.5", "#145a8a"),
              (12, 60, "Europe TTF\n~\\$10", "#0e6b5c"),
              (150, 28, "Asia JKM\n~\\$12", "#6c3483")]
    for lon, lat, lab, col in prices:
        x, y = proj(lon, lat)
        ax.annotate(lab, xy=(x, y), ha="center", va="center", fontsize=7.5,
                    style="italic", color=col, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.28", fc="white", ec=col,
                              lw=1.0, alpha=0.95))
    ax.set_axis_off()
    ax.set_xlim(-182, 182)
    ax.set_ylim(-58, 85)      # trim deep south / far north
    ax.set_aspect(1.15)       # gentle flat aspect (equirectangular world)
    # title + subtitle stacked clear of the map (no overlap)
    ax.text(0, 1.10, "Unconventional gas is a global resource",
            transform=ax.transAxes, fontsize=15, fontweight="bold", va="bottom")
    ax.text(0, 1.035,
            "Shale-gas resource (tcm) and development status by country; regional "
            "hub prices show the west-to-east arbitrage that drives re-export",
            transform=ax.transAxes, fontsize=9, color="#555555", va="bottom")

    legend = [Patch(facecolor=FILL[s], edgecolor="white", label=s)
              for s in (STATUS_PRODUCER, STATUS_PLANNED, STATUS_FRONTIER, STATUS_CONV)]
    legend.append(Patch(facecolor=NODATA, edgecolor="white", label="No major assessed resource"))
    legend.append(Patch(facecolor="white", edgecolor=ACCENT, label="Study focus (US, Mexico)"))
    ax.legend(handles=legend, loc="lower left", frameon=False, fontsize=8,
              bbox_to_anchor=(0.0, 0.0), ncol=1)

    ax.text(1.0, -0.02, "Data: EIA/ARI world shale assessment; Energy Institute Statistical Review.",
            transform=ax.transAxes, ha="right", va="top", fontsize=7, color="#888888")

    plt.tight_layout()
    png = os.path.join(_OUTDIR, "Fig_unconventional_gas_map_v1.png")
    plt.savefig(png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {png}")


if __name__ == "__main__":
    main()
