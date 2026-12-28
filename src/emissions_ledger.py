# ==========================================================
# emissions_ledger.py  (no model solve; reads existing outputs)
#
#   runfile("src/emissions_ledger.py", wdir=os.getcwd())
#
# Net emissions consequence of leakage on two bases:
#   fuel basis        (rho = 1.0): each unit of gas energy that switches
#                      replaces one unit of coal energy;
#   electricity basis (rho = eta_gas / eta_coal ~ 1.4): gas plants convert fuel
#                      to electricity more efficiently, so the gas that switches
#                      replaces rho units of coal energy.
#   dE = L * I_gas(r) - rho * C * I_coal
# with L the leaked gas and C the gas that displaces coal (both BCM, from the
# model), integrated over the horizon. Also reports the break-even displacement
# share I_gas / (rho * I_coal) and the Mexican substitution term.
#
# Inputs : outputs/carbon_sweep_years.csv, outputs/elasticity_sensitivity.csv
# Output : outputs/emissions_ledger.csv, outputs/emissions_ledger_elasticity.csv
# ==========================================================
import os
import pandas as pd
from src import config
from src.yeartab import integrate

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_OUT = os.path.join(_ROOT, "outputs")
MT = 0.036
RHOS = (1.0, 1.2, 1.4)            # 1.4 ~ 55% combined-cycle gas vs 39% coal plant
R_CH4 = config.US_METHANE_RATE


def i_gas(h, r=R_CH4):
    return config.GAS_NONMETHANE[h] + config.GAS_METHANE_PER_PCT[h] * r


def ledger():
    cs = pd.read_csv(os.path.join(_OUT, "carbon_sweep_years.csv"))
    rows = []
    for cp, d in cs.groupby("carbon_price_USD_tCO2"):
        d = d.sort_values("Year")
        D, L, C = (integrate(d["Year"], d[c]) for c in ("Displaced", "leak", "d_coal"))
        loss = integrate(d["Year"], d["MexDemandLoss"])
        for rho in RHOS:
            row = dict(carbon_price=cp, rho=rho, displaced_BCM=round(D), leak_BCM=round(L),
                       coal_displacing_gas_BCM=round(C), coal_share_pct=round(100 * C / L) if L > 1 else None,
                       mexican_shale_BCM=round(D - loss))
            for h in ("GWP100", "GWP20"):
                row[f"dE_{h}_Mt"] = round((L * i_gas(h) - rho * C * config.COAL_CO2[h]) * MT)
                row[f"breakeven_share_{h}"] = round(i_gas(h) / (rho * config.COAL_CO2[h]), 2)
                # each percentage point by which Mexican upstream methane exceeds the US rate
                row[f"mexico_per_pp_CH4_{h}_Mt"] = round((D - loss) * config.GAS_METHANE_PER_PCT[h] * MT)
            rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(_OUT, "emissions_ledger.csv"), index=False)
    pd.set_option("display.width", 250)
    print(out[out["carbon_price"].isin([out["carbon_price"].min(), out["carbon_price"].max()])].to_string(index=False))

    p = os.path.join(_OUT, "elasticity_sensitivity.csv")
    if os.path.exists(p):
        e = pd.read_csv(p)
        for rho in RHOS:
            for h in ("GWP100", "GWP20"):
                e[f"dE_{h}_rho{rho}"] = ((e["cum_leak_BCM"] * i_gas(h)
                                          - rho * e["coal_displaced_BCM"] * config.COAL_CO2[h]) * MT).round(0)
        e.to_csv(os.path.join(_OUT, "emissions_ledger_elasticity.csv"), index=False)
        print(e.drop(columns=["dE_GWP100_Mt", "dE_GWP20_Mt"]).to_string(index=False))
    return out


if __name__ == "__main__":
    ledger()
