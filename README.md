# Energy Sovereignty Leakage (ESL): a global gas-trade model

Code and data for the paper **"Carbon accounting determines whether energy sovereignty relocates or retires gas."**

This repository contains a 19-region, least-cost global gas-trade optimisation
(2025–2050; snapshots every five years, counterfactual solved every second year) built on [PyPSA](https://pypsa.org), coupled to a
process life-cycle assessment (ecoinvent 3.9.1 via Brightway). It quantifies
**Energy Sovereignty Leakage** — the fraction of a sovereignty-driven cut in gas
imports that reappears as gas consumption elsewhere — using Mexico's substitution
of US pipeline imports with domestic shale as the test case.

## What the model shows

- With no carbon price about **14%** of the US gas displaced by Mexican self-supply
  is re-exported (cumulative share, 2025–2050; median 19%, 90% interval 6–39%
  across parameter uncertainty). The rest stays unproduced.
- Under **today's regional carbon prices** (combustion of both coal and gas
  priced; `run_realistic_pricing.py`, `data/carbon_prices.csv`) leakage is about
  **20%**. With every importing region at the European price it is **36%** when
  only combustion is priced and **10%** when extraction (coal-mine methane,
  upstream methane, LNG chain) is priced too.
- As an upper bound, leakage rises with a stylised **coal-only carbon price**
  (about 40% at $21 and 59% at $42 per tCO₂). A life-cycle carbon price on both
  fuels (coal including mine methane) holds it at 13–30%. The amplification needs spare US export capacity and a
  switchable coal fleet abroad.
- The 14% is conditional on supply convexity (3% in a pure linear programme, 24%
  at twice the central slope); under the $42 coal-only price leakage is 44–70%
  across that range, and 52–64% across alternative Chinese inputs
  (`run_reviewer_robustness.py`).
- The share is the same for a partial or delayed phase-out and for an import cut
  met by lower Mexican gas demand instead of shale.
- Only about half of the leaked gas displaces coal. The net emissions effect is
  near zero at today's prices and an increase under coal-only pricing in the
  central case; it depends on plant efficiency, demand elasticity and methane.

## Requirements

Python 3.10+. Install dependencies with:

```bash
pip install -r requirements.txt
```

The optimisation uses the open **HiGHS** solver by default (no licence needed);
**Gurobi** is used automatically if licensed and installed. The life-cycle
intensities derived from the licensed **ecoinvent 3.9.1** database are cached in
`outputs/`, so the model and every figure reproduce without an ecoinvent licence.

## Reproducing the results

Run from the repository root (paths to `data/` and `outputs/` are relative):

```bash
python run_model.py          # base calibration + trade-flow maps
python run_esl.py            # sovereignty counterfactual -> esl_results.csv
python run_carbonsweep.py    # carbon-price axis -> carbon_sweep.csv
python run_experiments.py    # validation, scenarios, uncertainty, sensitivity, policy
python run_market_modes.py   # contract floors vs pure least-cost
python run_hormuz_sensitivity.py  # prolonged Hormuz closure variant (optional)
python run_elasticity_sensitivity.py  # demand elasticity vs emissions sign (optional)
python run_scenario_flows.py      # reference vs sovereignty flows (main Fig. 2)
python run_policy_variants.py     # partial / delayed / demand-led pathways, LNG and coal conditions
python src/emissions_ledger.py    # fuel- vs electricity-basis emissions ledger (no solve)
```

Then regenerate the remaining figures:

```bash
python src/lca_link.py              # per-region lifecycle emissions
python src/plot_region_panels.py    # regional balance + emissions panels
python src/plot_thresholds.py       # leakage-response figure
python src/plot_extra_analyses.py   # complete-pricing figure, cumulative ledger
python src/plot_us_lng_destinations.py
python src/plot_reserves_map.py     # Fig. 1 (needs geopandas)
python src/plot_north_america.py    # Fig. 3 (needs geopandas + cartopy)
```

> **Spyder users:** set the working directory to the repository root first, then
> run with `runfile("run_model.py", wdir=os.getcwd())`. Do **not** use the green
> Run button — it sets its own working directory and breaks the relative
> `data/` and `outputs/` paths.

## Layout

| Path | Contents |
|------|----------|
| `run_*.py` | Top-level drivers (base run, ESL, carbon sweep, experiments). |
| `src/` | Model build (`build_network`, `apply_scenario`), solve core (`experiment_core`, `solve`), LCA coupling (`lca_brightway`, `lca_link`), sensitivity/uncertainty, and all plotting. |
| `data/` | Calibration inputs (nodes, links, producers, demand, reserves, coal-switching, technology/methane rates, scenarios, validation history). |
| `outputs/` | Solved results (`esl_results.csv`, `carbon_sweep.csv`, …) and figures. |
| `CALIBRATION_NOTES.md` | Calibration sources and assumptions. |

## Data sources

Energy Institute *Statistical Review of World Energy*; US EIA; IEA (incl. Global
Methane Tracker); EIA/ARI world shale assessment. Life-cycle backgrounds from
ecoinvent 3.9.1 with IPCC 2021 GWP₁₀₀/GWP₂₀ characterisation. See
`CALIBRATION_NOTES.md`.

## Citation

If you use this code or data, please cite the paper (citation to be added on
acceptance) and this repository.

## License

Released under the MIT License (see `LICENSE`).
