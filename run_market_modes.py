# ==========================================================
# run_market_modes.py
# Energy Sovereignty Leakage under the REVISED input calibration, for two
# market structures:
#   leastcost : pure least-cost benchmark (no contract floors)
#   contracts : minimum flows on established routes (data/contracts.csv)
#
#   runfile("run_market_modes.py", wdir=os.getcwd())
#
# The 'contracts' rows reproduce the paper's baseline (esl_results.csv,
# carbon_sweep.csv); the 'leastcost' rows are the frictionless benchmark.
# Writes:
#   outputs/market_modes_central.csv   per-year ESL ledger, both modes
#   outputs/market_modes_premium.csv   reliability-premium sweep, both modes
#   outputs/market_modes_carbon.csv    carbon-price sweep, both modes
#   outputs/market_modes_flows.csv     region-to-region flows (sovereignty case)
# ==========================================================
import pandas as pd
from src import config
from src.experiment_core import run_counterfactual, solve_case, headline_esl, esl_summary

MODES = ["leastcost", "contracts"]
PREMIUMS = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
PARITIES = [6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5]
CO2_PER_MMBTU, BASE_PARITY = 0.095, 6.5


def _p(mode, **kw):
    return dict(calibration="revised", market_mode=mode, **kw)


def _flows(mode):
    prod = pd.read_csv("data/producers.csv")
    m = dict(zip(prod["Node"], prod["MarketBus"]))
    rows, built = [], {}
    for y in config.YEARS:
        n, built = solve_case(y, "sovereignty", _p(mode), built)
        for l in n.links.index:
            fl = float(n.links_t.p0[l].sum())
            s = m.get(n.links.loc[l, "bus0"], n.links.loc[l, "bus0"])
            d = m.get(n.links.loc[l, "bus1"], n.links.loc[l, "bus1"])
            if s != d and d != "US_LNG" and fl > 0.5:
                rows.append(dict(Mode=mode, Year=y, From="USA" if s == "US_LNG" else s, To=d, Flow=fl))
    f = pd.DataFrame(rows)
    return f.groupby(["Mode", "Year", "From", "To"], as_index=False)["Flow"].sum()


def main():
    central, prem, carb, flows = [], [], [], []
    for mode in MODES:
        df = run_counterfactual(_p(mode)); df.insert(0, "Mode", mode); central.append(df)
        for pr in PREMIUMS:
            d = run_counterfactual(_p(mode, reliability_premium=pr))
            prem.append(dict(Mode=mode, reliability_premium=pr, **esl_summary(d)))
        for cp in PARITIES:
            d = run_counterfactual(_p(mode, coal_parity=cp))
            carb.append(dict(Mode=mode, coal_parity=cp, carbon_price=round((cp - BASE_PARITY) / CO2_PER_MMBTU),
                             **esl_summary(d)))
        flows.append(_flows(mode))
    pd.concat(central).to_csv("outputs/market_modes_central.csv", index=False)
    pd.DataFrame(prem).to_csv("outputs/market_modes_premium.csv", index=False)
    pd.DataFrame(carb).to_csv("outputs/market_modes_carbon.csv", index=False)
    pd.concat(flows).round(1).to_csv("outputs/market_modes_flows.csv", index=False)

    pd.set_option("display.width", 200)
    print("\n=== central case (reliability premium 1.0, no carbon price) ===")
    print(pd.concat(central)[["Mode", "Year", "Displaced", "ESL_pct", "leak", "MexDemandLoss",
                              "d_coal", "lng_ref", "lng_sov"]].to_string(index=False))
    for mode, d in zip(MODES, central):
        print(f"  cumulative leakage, {mode:>9}: {headline_esl(d):.1f}%")
    print("\n=== reliability-premium sweep ===")
    print(pd.DataFrame(prem).to_string(index=False))
    print("\n=== carbon-price sweep ===")
    print(pd.DataFrame(carb).to_string(index=False))
    print("\nWritten: outputs/market_modes_{central,premium,carbon,flows}.csv")


if __name__ == "__main__":
    main()
