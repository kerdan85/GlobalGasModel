# ==========================================================
# run_policy_variants.py
# Is the leakage result specific to a FULL phase-out of US gas by Mexican shale?
#
#   runfile("run_policy_variants.py", wdir=os.getcwd())
#
# The baseline sovereignty case is a bounding case. This re-runs the
# counterfactual, with no carbon price and with a $42/tCO2 coal-only carbon
# price, for alternative pathways:
#   baseline            full phase-out by 2045, replaced by domestic shale
#   half phase-out      the import cut is half as deep each year
#   delayed 5 years     the same pathway, five years later
#   demand-led          the same import cut, met by LOWER Mexican gas demand
#                       (renewables / electrification) instead of shale
#   US LNG capped       US liquefaction capacity held at 250 BCM/yr
#   half coal switching switchable coal fleet abroad halved
#
# Output: outputs/policy_variants.csv   (about 10-15 minutes)
# ==========================================================
import pandas as pd
import src.experiment_core as ec
import src.liquefaction_supply as liq
from src.experiment_core import run_counterfactual, headline_esl
from src.yeartab import integrate, table_row

CASES = {"no carbon price": {}, "coal-only carbon price $42/tCO2": {"coal_parity": 10.5}}
REF_2025_IMPORT = 66.0       # US->Mexico pipeline level from which the cut is measured
MEX_CONV = 40.0
_scen = pd.read_csv("data/scenarios.csv")
_dem = pd.read_csv("data/demand.csv").set_index("Node")


def _limit(year):
    return float(table_row(_scen, year)["USMexicoLimit"])


def _wrap(variant):
    """Return an apply_scenario wrapper implementing one Mexican pathway."""
    orig = _ORIG

    def f(n, year, **k):
        sov = k.get("scenario") == "sovereignty"
        n = orig(n, year, **k)
        if not sov:
            return n
        if variant == "half phase-out":
            lim = _limit(year)
            n.links.loc["US_GULF_MEXICO", "p_nom"] = lim + 0.5 * (REF_2025_IMPORT - lim)
        elif variant == "delayed 5 years":
            s = table_row(_scen, max(2025, year - 5))
            n.links.loc["US_GULF_MEXICO", "p_nom"] = float(s["USMexicoLimit"])
            n.generators.loc["MEX_SHALE", ["p_nom", "p_nom_max"]] = float(s["MexicoShaleCap"])
        elif variant == "demand-led":
            # no shale: the gas the pipeline no longer delivers is replaced by a
            # non-gas supply of the same service (renewables / electrification),
            # modelled as a zero-cost substitute at the Mexican node. Its name
            # starts with "MEXICO_dem" so the leakage accounting treats it as
            # Mexico's own response, not as leakage.
            n.generators.loc["MEX_SHALE", ["p_nom", "p_nom_max"]] = 3.0
            cap = float(n.links.loc["US_GULF_MEXICO", "p_nom"])
            base = float(n.loads.loc["MEXICO", "p_set"])
            need = max(0.0, base - (MEX_CONV + 3.0 + cap))
            if need > 0:
                n.add("Generator", "MEXICO_dem_nongas", bus="MEXICO", carrier="gas",
                      p_nom=need, marginal_cost=0.0)
                n.generators.loc["MEXICO_dem_nongas", "node_type"] = "demand_curve"
        return n
    return f


VARIANTS = {
    "baseline":            dict(),
    "half phase-out":      dict(wrap="half phase-out"),
    "delayed 5 years":     dict(wrap="delayed 5 years"),
    "demand-led":          dict(wrap="demand-led"),
    "US LNG capped":       dict(liq_cap=250.0),
    "half coal switching": dict(p={"coal_demand": 0.5}),
}
_ORIG = ec.apply_scenario
_LIQ = dict(liq.LIQ_TOTAL)


def main():
    rows = []
    try:
        for name, v in VARIANTS.items():
            ec.apply_scenario = _wrap(v["wrap"]) if "wrap" in v else _ORIG
            liq.LIQ_TOTAL.clear()
            liq.LIQ_TOTAL.update({y: min(c, v["liq_cap"]) if "liq_cap" in v else c
                                  for y, c in _LIQ.items()})
            for case, p in CASES.items():
                df = run_counterfactual(dict(p, **v.get("p", {})))
                L = integrate(df["Year"], df["leak"]); C = integrate(df["Year"], df["d_coal"])
                rows.append(dict(Variant=name, Case=case, cum_ESL=round(headline_esl(df), 1),
                                 displaced_BCM=round(integrate(df["Year"], df["Displaced"])),
                                 leak_BCM=round(L), coal_share_pct=round(100 * C / L) if L > 1 else None))
                print(rows[-1])
    finally:
        ec.apply_scenario = _ORIG
        liq.LIQ_TOTAL.clear(); liq.LIQ_TOTAL.update(_LIQ)
    out = pd.DataFrame(rows)
    out.to_csv("outputs/policy_variants.csv", index=False)
    print()
    print(out.to_string(index=False))
    print("\nWritten to outputs/policy_variants.csv")
    return out


if __name__ == "__main__":
    main()
