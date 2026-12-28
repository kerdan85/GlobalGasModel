# ==========================================================
# run_elasticity_sensitivity.py
# Does the EMISSIONS result depend on the demand-elasticity assumption?
#
#   runfile("run_elasticity_sensitivity.py", wdir=os.getcwd())
#
# Leaked gas either displaces coal or serves gas demand that would otherwise
# have been priced out. The split comes from the price-elastic demand
# representation, so the price elasticity of gas demand is scaled here
# (x0 = inelastic, x0.5, x1 = baseline, x1.5), with no carbon price and with a
# $42/tCO2 carbon price on coal. Reports cumulative leakage, the share of the
# leak that displaces coal, and the net emissions change.
#
# Output: outputs/elasticity_sensitivity.csv   (a few minutes)
# ==========================================================
import pandas as pd
import src.elastic_demand as ed
from src.experiment_core import run_counterfactual, headline_esl
from src.yeartab import integrate

FACTORS = [0.0, 0.5, 1.0, 1.5]
CASES = {"no carbon price": {}, "carbon price $42/tCO2": {"coal_parity": 10.5}}
_MT = 0.036          # (gCO2e/MJ x BCM) -> Mt CO2e


def main():
    orig = ed._params
    rows = []
    try:
        for f in FACTORS:
            def scaled(region, table, _f=f):
                e, p0, fmax = orig(region, table)
                return e * _f, p0, fmax
            ed._params = scaled
            for case, p in CASES.items():
                df = run_counterfactual(p)
                leak = integrate(df["Year"], df["leak"])
                coal = integrate(df["Year"], df["d_coal"])
                rows.append(dict(elasticity_scale=f, Case=case,
                                 cum_ESL=round(headline_esl(df), 1),
                                 cum_leak_BCM=round(leak, 0),
                                 coal_displaced_BCM=round(coal, 0),
                                 coal_share_pct=round(100 * coal / leak, 0) if leak > 1 else float("nan"),
                                 dE_GWP100_Mt=round(integrate(df["Year"], df["dE_GWP100"]) * _MT, 0),
                                 dE_GWP20_Mt=round(integrate(df["Year"], df["dE_GWP20"]) * _MT, 0)))
    finally:
        ed._params = orig
    out = pd.DataFrame(rows)
    out.to_csv("outputs/elasticity_sensitivity.csv", index=False)
    print()
    print(out.to_string(index=False))
    print("\nWritten to outputs/elasticity_sensitivity.csv")
    return out


if __name__ == "__main__":
    main()
