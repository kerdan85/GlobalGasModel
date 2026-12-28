# ==========================================================
# run_scenario_flows.py
# Region-to-region trade flows for BOTH scenarios (reference and sovereignty),
# so they can be compared side by side.
#
#   runfile("run_scenario_flows.py", wdir=os.getcwd())
#
# run_model.py exports flows for the sovereignty case only. This solves the
# snapshot years for the reference and the sovereignty case, with no carbon
# price and with a $42/tCO2 carbon price on coal, and writes
#   outputs/scenario_flows.csv   (Case, Scenario, Year, src, dst, Flow)
# then draws outputs/figures/Y4_scenario_grid.png (main-text figure) and the
# two-panel Y3_scenario_alluvial*.png (about a minute).
# ==========================================================
import pandas as pd
from src import config
from src.experiment_core import solve_case

CASES = {"no carbon price": {}, "carbon price $42/tCO2": {"coal_parity": 10.5}}


def main():
    prod = pd.read_csv("data/producers.csv")
    m = dict(zip(prod["Node"], prod["MarketBus"]))
    rows = []
    for case, p in CASES.items():
        for scenario in ("reference", "sovereignty"):
            built = {}
            for y in config.YEARS:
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
    scenario_alluvial(case="carbon price $42/tCO2", fname="Y3_scenario_alluvial_carbon42.png")
    scenario_grid()


if __name__ == "__main__":
    main()
