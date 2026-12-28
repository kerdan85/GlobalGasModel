# ==========================================================
# run_scenario_flows.py
# Region-to-region trade flows for BOTH scenarios (reference and sovereignty),
# so they can be compared side by side.
#
#   runfile("run_scenario_flows.py", wdir=os.getcwd())
#
# run_model.py exports flows for the sovereignty case only. This solves the
# snapshot years for the reference and the sovereignty case, with no carbon
# price and under regional carbon prices (data/carbon_prices.csv; today's
# levels, and every importing region at the European price under combustion
# accounting and with extraction counted), and writes
#   outputs/scenario_flows.csv   (Case, Scenario, Year, src, dst, Flow)
# then draws outputs/figures/Y4_scenario_grid.png (main-text figure) and the
# two-panel Y3_scenario_alluvial*.png (about a minute).
# ==========================================================
import pandas as pd
from src import config
from src.experiment_core import solve_case

_PR = pd.read_csv("data/carbon_prices.csv", comment="#").set_index("Region")["Price"].to_dict()
_EU = {r: float(_PR["EUROPE"]) for r in _PR}
CASES = {
    "no carbon price": {},
    "today's carbon prices": {"regional_carbon": _PR},
    "EU price everywhere, combustion priced": {"regional_carbon": _EU},
    "EU price everywhere, extraction also priced": {"regional_carbon": _EU,
                                                    "carbon_accounting": "lifecycle"},
}
GRID_ROWS = ("no carbon price", "EU price everywhere, combustion priced")


def main():
    prod = pd.read_csv("data/producers.csv")
    m = dict(zip(prod["Node"], prod["MarketBus"]))
    rows = []
    for case, p in CASES.items():
        for scenario in ("reference", "sovereignty"):
            built = {}
            # every counterfactual year, so that panel e of the grid can show the
            # CUMULATIVE change in US exports on the same basis as the leakage share
            for y in config.ESL_YEARS:
                n, built = solve_case(y, scenario, p, built)
                for l in n.links.index:
                    fl = float(n.links_t.p0[l].sum())
                    s = m.get(n.links.loc[l, "bus0"], n.links.loc[l, "bus0"])
                    d = m.get(n.links.loc[l, "bus1"], n.links.loc[l, "bus1"])
                    if s != d and d != "US_LNG" and fl > 1.0:
                        rows.append(dict(Case=case, Scenario=scenario, Year=y,
                                         src="USA" if s == "US_LNG" else s, dst=d, Flow=fl))
    out = (pd.DataFrame(rows).groupby(["Case", "Scenario", "Year", "src", "dst"], as_index=False)["Flow"]
           .sum().round(2))
    out.to_csv("outputs/scenario_flows.csv", index=False)
    print("Written to outputs/scenario_flows.csv")
    from src._nature_style import apply_nature_style
    from src.plot_fancy import scenario_alluvial, scenario_grid
    apply_nature_style()
    scenario_alluvial()
    scenario_alluvial(case=GRID_ROWS[1], fname="Y3_scenario_alluvial_EUprice.png")
    scenario_grid(rows=GRID_ROWS)


if __name__ == "__main__":
    main()
