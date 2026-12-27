# ==========================================================
# run_phase_diagram.py
# 2-D policy phase diagram: Energy Sovereignty Leakage over the joint
# (carbon price, reliability premium) plane. Same solve path as
# run_carbonsweep.py / run_esl.py (experiment_core.run_counterfactual),
# just swept on both axes at once.
#
#   runfile("run_phase_diagram.py", wdir=os.getcwd())
#
# 6 premiums x 9 parities = 54 counterfactuals x 11 years (roughly 20-40 min).
# Outputs: outputs/phase_diagram.csv, outputs/figures/X3_phase_diagram.png
# ==========================================================
import pandas as pd
from src.experiment_core import run_counterfactual, esl_summary
from src.plot_phase_diagram import plot_phase_diagram

CO2_PER_MMBTU = 0.095
BASE_PARITY = 6.5
PREMIUMS = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
PARITIES = [6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5]


def main():
    rows = []
    for prem in PREMIUMS:
        for cp in PARITIES:
            carbon = round((cp - BASE_PARITY) / CO2_PER_MMBTU)
            df = run_counterfactual({"reliability_premium": prem, "coal_parity": cp})
            s = esl_summary(df)
            rows.append(dict(reliability_premium=prem, coal_parity=cp, carbon_price=carbon,
                             ESL=s["cum_ESL"], ESL_p25=s["ESL_p25"], ESL_p75=s["ESL_p75"],
                             mean_leak_BCM=s["mean_leak_BCM"]))
            print(f"premium {prem:.1f}  carbon ${carbon:>2}/t  ->  ESL {rows[-1]['ESL']:.1f}%")
            pd.DataFrame(rows).to_csv("outputs/phase_diagram.csv", index=False)
    print("\nWritten to outputs/phase_diagram.csv")
    plot_phase_diagram()


if __name__ == "__main__":
    main()
