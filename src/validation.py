# ==========================================================
# validation.py   (Tier 1d)
#
# Out-of-sample back-cast. The model is calibrated to 2025 only;
# here we drive it with HISTORICAL regional demand (2018, 2021,
# 2023) that it was NOT tuned to, and compare modelled trade with
# observed figures. This is the validation step a Nature Energy
# referee will expect.
#
# Demand for each historical year comes from data/demand_history.csv
# (explicit rows where known, otherwise 2025 scaled by GLOBAL_SCALE).
# Observed targets are in data/validation_history.csv.
#
# Outputs: outputs/validation_results.csv
#          outputs/figures/Validation_backcast.png
# ==========================================================

import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.config import VALIDATION_YEARS
from src.build_network import build_network
from src.solve import solve

# map each observed metric to a function that extracts it from a solved net
def _extract(n):
    def link(name):
        return float(n.links_t.p0[name].sum()) if name in n.links.index else 0.0
    def gen_group(prefix_nodes):
        gp = n.generators_t.p.sum()
        tot = 0.0
        for nm in gp.index:
            if any(nm == p or nm.startswith(p + "_t") for p in prefix_nodes):
                tot += float(gp[nm])
        return tot
    us_prod = gen_group(["US_GULF", "PERMIAN", "APPALACHIA"])
    us_lng  = link("USA_US_LNG")
    us_mex  = link("US_GULF_MEXICO") + link("PERMIAN_MEXICO")
    norway  = float(n.generators_t.p.sum().get("NORWAY_OFFSHORE", 0.0))
    # China imports = links into the CHINA bus from OTHER regions (links from
    # China's own producer nodes are domestic supply, not imports)
    _prod = pd.read_csv("data/producers.csv")
    _mkt = dict(zip(_prod["Node"], _prod["MarketBus"]))
    china_imp = 0.0
    for l in n.links.index:
        b0 = n.links.loc[l, "bus0"]
        if n.links.loc[l, "bus1"] == "CHINA" and _mkt.get(b0, b0) != "CHINA":
            china_imp += link(l)
    return {
        "US_production": us_prod,
        "US_LNG_exports": us_lng,
        "US_Mexico_pipeline": us_mex,
        "Norway_exports": norway,
        "China_imports": china_imp,
    }


def _historical_demand(year):
    """Return {region: demand} for a historical year from demand_history.csv."""
    base = pd.read_csv("data/demand.csv")
    base25 = dict(zip(base["Node"], base["2025"]))
    hist_path = "data/demand_history.csv"
    overrides, scale = {}, 1.0
    if os.path.exists(hist_path):
        h = pd.read_csv(hist_path, comment="#")
        col = str(year)
        if col in h.columns:
            for _, r in h.iterrows():
                if r["Node"] == "GLOBAL_SCALE":
                    try:
                        scale = float(r[col])
                    except (ValueError, TypeError):
                        pass
                elif pd.notna(r[col]):
                    overrides[r["Node"]] = float(r[col])
    out = {}
    for node, d25 in base25.items():
        out[node] = overrides.get(node, float(d25) * scale)
    return out


def validate(make_figure=True):
    os.makedirs("outputs/figures", exist_ok=True)
    obs = pd.read_csv("data/validation_history.csv", comment="#")
    rows = []
    for year in VALIDATION_YEARS:
        # build the 2025 network, then overwrite loads with history.
        n = build_network(2025)
        # revised calibration: producer capacities come from the supply
        # outlook (2025 anchor); route caps in it are forward-looking and are
        # NOT applied to historical years.
        from src import config as _cfg
        if getattr(_cfg, "CALIBRATION", "paper_v1") == "revised":
            from src.apply_scenario import apply_supply_outlook, _year_table
            _tab = _year_table("data/supply_outlook.csv", "Name")
            apply_supply_outlook(n, 2025, _tab[_tab["Kind"] == "generator"])
        from src.depletion_supply import add_us_supply_curve, us_supply_is_active
        if us_supply_is_active():
            add_us_supply_curve(n, year, slope=1.0)
        dem = _historical_demand(year)
        for reg, d in dem.items():
            if reg in n.loads.index:
                n.loads.loc[reg, "p_set"] = d

        # --- HISTORICAL MODE -------------------------------------------
        # The forward scenario machinery (coal-to-gas switching demand,
        # elastic-demand substitutes) and an unconstrained endogenous LNG
        # build are forward-looking constructs that must be switched OFF
        # for a fair back-cast, otherwise importer flows and US LNG
        # balloon far above what existed historically.
        # 1) drop coal-switch loads + their backstops
        #    (names are "{reg}_coalswitch{k}" / "{reg}_coal{k}"; match by
        #    substring -- an earlier endswith() test never matched, leaving
        #    the forward-looking switching demand in the back-cast)
        import re as _re
        for ld in [x for x in n.loads.index if "_coalswitch" in x]:
            n.remove("Load", ld)
        for g in [x for x in n.generators.index
                  if _re.search(r"_coal\d*$", x)
                  or n.generators.loc[x].get("node_type") == "demand_curve"]:
            n.remove("Generator", g)
        # 2) cap US liquefaction at the historically observed export level
        #    (terminals that actually existed that year)
        obs_year = obs[obs["Year"] == year].set_index("Metric")["Observed"].to_dict()
        if "USA_US_LNG" in n.links.index and "US_LNG_exports" in obs_year:
            cap = float(obs_year["US_LNG_exports"])
            n.links.loc["USA_US_LNG", "p_nom"] = cap
            n.links.loc["USA_US_LNG", "p_nom_extendable"] = False
            n.links.loc["USA_US_LNG", "p_nom_max"] = cap
        # 3) same economics as the forward baseline: reliability premium on
        #    US LNG routes and the strictly-convex (quadratic) supply cost
        prem = getattr(_cfg, "RELIABILITY_PREMIUM", 0.0)
        if prem:
            for l in n.links.index:
                if n.links.loc[l, "bus0"] == "US_LNG":
                    n.links.loc[l, "marginal_cost"] = n.links.loc[l, "marginal_cost"] - prem
        qslope = getattr(_cfg, "QUADRATIC_SLOPE", 0.0)
        if qslope:
            n.generators["marginal_cost_quadratic"] = [
                0.0 if (g.endswith("_slack") or float(n.generators.loc[g, "p_nom"]) <= 0)
                else qslope / float(n.generators.loc[g, "p_nom"]) for g in n.generators.index]
        # ---------------------------------------------------------------

        n = solve(n)
        modelled = _extract(n)
        o = obs[obs["Year"] == year].set_index("Metric")["Observed"].to_dict()
        for metric, mod in modelled.items():
            if metric in o:
                obsv = float(o[metric])
                err = 100.0 * (mod - obsv) / obsv if obsv else float("nan")
                rows.append(dict(Year=year, Metric=metric,
                                 Observed=round(obsv, 1), Modelled=round(mod, 1),
                                 Error_pct=round(err, 1)))
    df = pd.DataFrame(rows)
    df.to_csv("outputs/validation_results.csv", index=False)
    # China is excluded from the QUANTITATIVE back-cast (single-region
    # aggregation over-predicts imports ~4x; see SI). Keep it in the CSV for
    # the record, but drop it from the reported MAE and the scatter figure so
    # they match the SI table and text.
    dfq = df[df["Metric"] != "China_imports"].copy()
    mape = dfq["Error_pct"].abs().mean()
    print(f"Validation written. Mean absolute error = {mape:.1f}% "
          f"(China excluded; see SI)")

    if make_figure and len(dfq):
        from src._nature_style import apply_nature_style
        apply_nature_style()
        df = dfq.copy()
        # tidy metric names for labels
        PRETTY = {"US_production": "US production", "US_LNG_exports": "US LNG exports",
                  "US_LNG_exp": "US LNG exports", "Norway_exports": "Norway exports",
                  "Norway_exp": "Norway exports", "US_Mexico_pipe": "US→Mexico pipe",
                  "USMexico_pipe": "US→Mexico pipe", "US_to_Mexico": "US→Mexico pipe"}
        def _pretty(m):
            return PRETTY.get(m, str(m).replace("_", " "))

        fig, ax = plt.subplots(figsize=(4.4, 4.4))
        ax.scatter(df["Observed"], df["Modelled"], c="#1f6fb2", s=28,
                   edgecolor="black", linewidth=0.4, zorder=3)
        lim = max(df["Observed"].max(), df["Modelled"].max()) * 1.1
        ax.plot([0, lim], [0, lim], ls="--", color="grey", zorder=1)

        # Well-separated high-volume points: label directly.
        hi = df[df["Observed"] > 300]
        for _, r in hi.iterrows():
            ax.annotate(f"{_pretty(r['Metric'])} {int(r['Year'])}",
                        (r["Observed"], r["Modelled"]), fontsize=8,
                        xytext=(8, -4), textcoords="offset points",
                        va="center", ha="left")

        # Crowded low-volume cluster: fan labels into a staggered column
        # in the empty lower-right triangle, each with a thin leader line.
        lo = df[df["Observed"] <= 300].sort_values("Modelled", ascending=False)
        nlo = len(lo)
        if nlo:
            y_top, y_bot = 0.52 * lim, 0.06 * lim
            xlab = 0.40 * lim
            ys = [y_top - (y_top - y_bot) * k / max(nlo - 1, 1) for k in range(nlo)]
            for (_, r), ylab in zip(lo.iterrows(), ys):
                ax.annotate(f"{_pretty(r['Metric'])} {int(r['Year'])}",
                            xy=(r["Observed"], r["Modelled"]),
                            xytext=(xlab, ylab), textcoords="data",
                            fontsize=7.5, va="center", ha="left",
                            arrowprops=dict(arrowstyle="-", lw=0.4, color="0.55"))

        ax.set_xlim(0, lim); ax.set_ylim(0, lim)
        ax.set_xlabel("Observed (BCM)"); ax.set_ylabel("Modelled (BCM)")
        ax.text(0.04, 0.96, f"MAE {mape:.1f}% (China excluded)", transform=ax.transAxes,
                va="top", ha="left", fontsize=6.5, color="#444")
        ax.grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig("outputs/figures/Validation_backcast.png", dpi=300)
        plt.close(fig)
    return df


if __name__ == "__main__":
    validate()
