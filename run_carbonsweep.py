# ==========================================================
# run_carbonsweep.py
# Energy Sovereignty Leakage as a function of a CARBON PRICE on coal.
#
#   runfile("run_carbonsweep.py", wdir=os.getcwd())
#
# A carbon price raises the cost of coal, lifting the gas-vs-coal parity price
# (coal carbon intensity ~0.095 tCO2/MMBtu, so $X/tCO2 lifts parity by ~0.095*X).
# Reliability premium is held at its central value.
#
# Outputs: outputs/carbon_sweep.csv        one row per carbon price (cumulative
#                                           leakage share + spread across years)
#          outputs/carbon_sweep_years.csv  per-year ledger for every carbon price
# ==========================================================
import pandas as pd
from src.experiment_core import run_counterfactual, esl_summary

CO2_PER_MMBTU = 0.095     # tCO2 per MMBtu of coal (approx)
BASE_PARITY = 6.5         # gas-coal parity at zero carbon price
PARITIES = [6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5]


def main():
    rows, long = [], []
    for cp in PARITIES:
        carbon = round((cp - BASE_PARITY) / CO2_PER_MMBTU)
        print(f"--- coal parity {cp}  (~${carbon}/tCO2) ---")
        df = run_counterfactual({"coal_parity": cp})
        rows.append(dict(coal_parity=cp, carbon_price_USD_tCO2=carbon, **esl_summary(df)))
        d = df.copy(); d.insert(0, "carbon_price_USD_tCO2", carbon); d.insert(0, "coal_parity", cp)
        long.append(d)
    out = pd.DataFrame(rows)
    out.to_csv("outputs/carbon_sweep.csv", index=False)
    pd.concat(long, ignore_index=True).to_csv("outputs/carbon_sweep_years.csv", index=False)
    print()
    print(out.to_string(index=False))
    print("\nWritten to outputs/carbon_sweep.csv and outputs/carbon_sweep_years.csv")
    return out


if __name__ == "__main__":
    main()
