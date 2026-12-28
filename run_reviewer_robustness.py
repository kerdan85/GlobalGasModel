# ==========================================================
# run_reviewer_robustness.py
# Three robustness checks on the headline results.
#
#   runfile("run_reviewer_robustness.py", wdir=os.getcwd())
#
# A. Carbon-pricing designs (outputs/pricing_designs.csv)
#      coal-only         price on coal COMBUSTION only (0.095 tCO2/MMBtu)
#      coal + gas LC     coal combustion price + life-cycle charge on gas
#                        (the "complete" case of policy_counterfactual.py)
#      both life-cycle   life-cycle price on BOTH fuels: coal at its life-cycle
#                        intensity (combustion + coal-mine methane,
#                        config.COAL_CO2) and gas at its life-cycle intensity
# B. Convexity (outputs/convexity_sensitivity.csv)
#      QUADRATIC_SLOPE swept from 0 (pure linear programme) to twice central
# C. China (outputs/china_sensitivity.csv)
#      China is under-predicted as an importer in the back-cast and is the main
#      destination of leaked gas under coal-only pricing. Its base demand,
#      domestic production and switchable coal fleet are varied.
#
# B and C are run with no carbon price and with a $42/tCO2 coal-only price.
# About 20-30 minutes in total with Gurobi.
# ==========================================================
import sys
import pandas as pd
import src.experiment_core as ec
from src import config
from src.experiment_core import run_counterfactual, headline_esl, gas_lca
from src.yeartab import integrate

MJ_PER_MMBTU = 1055.0
COAL_COMB = 0.095                                    # tCO2/MMBtu, combustion
CASES = {"no carbon price": {}, "coal-only carbon price $42/tCO2": {"coal_parity": 10.5}}


def _row(df, **k):
    L = integrate(df["Year"], df["leak"]); C = integrate(df["Year"], df["d_coal"])
    return dict(k, cum_ESL=round(headline_esl(df), 1),
                displaced_BCM=round(integrate(df["Year"], df["Displaced"])),
                leak_BCM=round(L), coal_share_pct=round(100 * C / L) if L > 1 else None)


# ---------------------------------------------------------- A
def pricing_designs(taus=(0, 10, 20, 30, 40, 50, 60), gwp="GWP100"):
    gas_lc = gas_lca(gwp, config.US_METHANE_RATE) * MJ_PER_MMBTU / 1e6     # tCO2e/MMBtu
    coal_lc = config.COAL_CO2[gwp] * MJ_PER_MMBTU / 1e6
    rows = []
    for tau in taus:
        designs = {
            "coal-only":       dict(coal_parity=config.COAL_PARITY + COAL_COMB * tau),
            "coal + gas LC":   dict(coal_parity=config.COAL_PARITY + COAL_COMB * tau,
                                    gas_carbon_charge=gas_lc * tau),
            "both life-cycle": dict(coal_parity=config.COAL_PARITY + coal_lc * tau,
                                    gas_carbon_charge=gas_lc * tau),
        }
        for name, p in designs.items():
            rows.append(_row(run_counterfactual(p), carbon_price=tau, Design=name,
                             coal_charge=round(p["coal_parity"] - config.COAL_PARITY, 2),
                             gas_charge=round(p.get("gas_carbon_charge", 0.0), 2)))
            print(rows[-1])
    out = pd.DataFrame(rows)
    out.to_csv("outputs/pricing_designs.csv", index=False)
    return out


# ---------------------------------------------------------- B
def convexity(slopes=(0.0, 0.2, 0.4, 0.8, 1.2, 1.6)):
    old = config.QUADRATIC_SLOPE
    rows = []
    try:
        for s in slopes:
            config.QUADRATIC_SLOPE = s
            for case, p in CASES.items():
                rows.append(_row(run_counterfactual(p), quadratic_slope=s, Case=case))
                print(rows[-1])
    finally:
        config.QUADRATIC_SLOPE = old
    out = pd.DataFrame(rows)
    out.to_csv("outputs/convexity_sensitivity.csv", index=False)
    return out


# ---------------------------------------------------------- C
def _china_wrap(demand=1.0, supply=1.0, coal=1.0):
    orig = _ORIG

    def f(n, year, **k):
        n = orig(n, year, **k)
        if demand != 1.0:
            n.loads.loc["CHINA", "p_set"] *= demand
        if supply != 1.0:
            for g in n.generators.index:
                if n.generators.loc[g, "bus"].startswith("CHINA") and \
                        n.generators.loc[g].get("node_type") == "producer":
                    n.generators.loc[g, "p_nom"] *= supply
                    if "p_nom_max" in n.generators.columns:
                        n.generators.loc[g, "p_nom_max"] *= supply
        if coal != 1.0:
            for ld in n.loads.index:
                if ld.startswith("CHINA_coalswitch"):
                    n.loads.loc[ld, "p_set"] *= coal
            for g in n.generators.index:
                if n.generators.loc[g].get("node_type") == "coal_backstop" and \
                        n.generators.loc[g, "bus"].startswith("CHINA"):
                    n.generators.loc[g, "p_nom"] *= coal
        return n
    return f


CHINA = {
    "baseline":                          dict(),
    "China demand +20%":                 dict(demand=1.2),
    "China demand +40%":                 dict(demand=1.4),
    "China domestic production -20%":    dict(supply=0.8),
    "China switchable coal fleet x0.5":  dict(coal=0.5),
    "China switchable coal fleet x1.5":  dict(coal=1.5),
}
_ORIG = ec.apply_scenario


def china():
    rows = []
    try:
        for name, kw in CHINA.items():
            ec.apply_scenario = _china_wrap(**kw) if kw else _ORIG
            for case, p in CASES.items():
                rows.append(_row(run_counterfactual(p), Variant=name, Case=case))
                print(rows[-1])
    finally:
        ec.apply_scenario = _ORIG
    out = pd.DataFrame(rows)
    out.to_csv("outputs/china_sensitivity.csv", index=False)
    return out


def main(parts="ABC"):
    res = {}
    if "A" in parts:
        res["A"] = pricing_designs()
    if "B" in parts:
        res["B"] = convexity()
    if "C" in parts:
        res["C"] = china()
    for k, df in res.items():
        print(f"\n=== {k} ===")
        print(df.to_string(index=False))
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 and set(sys.argv[1]) <= set("ABC") else "ABC")
