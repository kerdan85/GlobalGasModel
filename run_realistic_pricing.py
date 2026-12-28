# ==========================================================
# run_realistic_pricing.py
# Leakage under carbon prices as they actually exist.
#
#   runfile("run_realistic_pricing.py", wdir=os.getcwd())
#
# Each importing region carries its own carbon price (data/carbon_prices.csv),
# charged where the fuel is burned, on BOTH coal and gas -- as real emissions
# trading schemes do. Two carbon-accounting rules are compared:
#   combustion : the regular rule; only CO2 from burning the fuel is priced
#   lifecycle  : extraction is also counted (coal-mine methane; upstream
#                methane and the LNG chain of gas)
# Price levels:
#   no carbon price | today's regional prices (x1) | x2 | x3 |
#   every region at the European price
#
# Output: outputs/realistic_pricing.csv   (about 5 minutes with Gurobi)
# ==========================================================
import pandas as pd
from src.experiment_core import run_counterfactual, headline_esl
from src.yeartab import integrate

PRICES = pd.read_csv("data/carbon_prices.csv", comment="#").set_index("Region")["Price"].to_dict()
EU = float(PRICES["EUROPE"])
LEVELS = {
    "no carbon price":            {r: 0.0 for r in PRICES},
    "today's regional prices":    dict(PRICES),
    "regional prices x2":         {r: 2 * v for r, v in PRICES.items()},
    "regional prices x3":         {r: 3 * v for r, v in PRICES.items()},
    "all regions at EU price":    {r: EU for r in PRICES},
}
ACCOUNTING = {"combustion": "combustion only (regular)",
              "lifecycle": "including extraction (life cycle)"}


def main():
    rows = []
    for level, rc in LEVELS.items():
        for key, label in ACCOUNTING.items():
            if level == "no carbon price" and key == "lifecycle":
                continue
            df = run_counterfactual({"regional_carbon": rc, "carbon_accounting": key})
            L = integrate(df["Year"], df["leak"]); C = integrate(df["Year"], df["d_coal"])
            rows.append(dict(Level=level, Accounting=label,
                             cum_ESL=round(headline_esl(df), 1),
                             displaced_BCM=round(integrate(df["Year"], df["Displaced"])),
                             leak_BCM=round(L),
                             coal_share_pct=round(100 * C / L) if L > 1 else None))
            print(rows[-1])
    out = pd.DataFrame(rows)
    out.to_csv("outputs/realistic_pricing.csv", index=False)
    print()
    print(out.to_string(index=False))
    print("\nWritten to outputs/realistic_pricing.csv")
    return out


if __name__ == "__main__":
    main()
