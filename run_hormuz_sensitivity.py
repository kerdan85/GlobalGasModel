# ==========================================================
# run_hormuz_sensitivity.py
# Sensitivity: a prolonged Strait of Hormuz closure.
#
#   runfile("run_hormuz_sensitivity.py", wdir=os.getcwd())
#
# The baseline assumes Qatari supply is largely restored by 2027 (136 BCM).
# This variant keeps the strait largely closed through 2027 and delays the
# Qatari recovery/expansion (data/supply_outlook_hormuz.csv,
# data/contracts_hormuz.csv). It re-runs the central case and three carbon
# prices for both input sets and compares cumulative leakage.
#
# Output: outputs/hormuz_sensitivity.csv   (a few minutes)
# ==========================================================
import pandas as pd
import src.apply_scenario as scen
from src.experiment_core import run_counterfactual, esl_summary

CO2_PER_MMBTU, BASE_PARITY = 0.095, 6.5
PARITIES = [6.5, 7.5, 8.5, 10.5]
CASES = {
    "baseline":          ("data/supply_outlook.csv", "data/contracts.csv"),
    "prolonged closure": ("data/supply_outlook_hormuz.csv", "data/contracts_hormuz.csv"),
}


def main():
    keep = (scen._OUTLOOK_CSV, scen._CONTRACTS_CSV)
    rows = []
    try:
        for case, (outlook, contracts) in CASES.items():
            scen._OUTLOOK_CSV, scen._CONTRACTS_CSV = outlook, contracts
            for cp in PARITIES:
                df = run_counterfactual({"coal_parity": cp})
                s = esl_summary(df)
                rows.append(dict(Case=case, carbon_price=round((cp - BASE_PARITY) / CO2_PER_MMBTU),
                                 cum_ESL=s["cum_ESL"], cum_displaced_BCM=s["cum_displaced_BCM"],
                                 cum_leak_BCM=s["cum_leak_BCM"]))
    finally:
        scen._OUTLOOK_CSV, scen._CONTRACTS_CSV = keep
    out = pd.DataFrame(rows)
    out.to_csv("outputs/hormuz_sensitivity.csv", index=False)
    print()
    print(out.to_string(index=False))
    print("\nWritten to outputs/hormuz_sensitivity.csv")
    return out


if __name__ == "__main__":
    main()
