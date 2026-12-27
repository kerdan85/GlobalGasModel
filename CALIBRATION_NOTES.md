# Calibration notes

Calibration sources and assumptions for the Energy Sovereignty Leakage (ESL)
global gas-trade model. The model is calibrated to **2025** observations; forward
trajectories (2030–2050) follow explicit outlook paths from that baseline; 2050
values continue the 2040–45 trend and are to be verified against published outlooks.
All quantities are in billion cubic metres per year (BCM yr⁻¹) unless noted.

## Baseline trade structure (calibration targets, 2025)

| Quantity | Target | Source |
|----------|--------|--------|
| US marketed gas production | ~1,100 BCM | EIA; Energy Institute Statistical Review |
| US LNG exports (existing capacity) | ~150 BCM | EIA |
| US → Mexico pipeline | ~66 BCM | EIA; Global Gas Report |
| Mexico total gas imports (2024) | ~68 BCM | EIA Mexico; Global Gas Report |
| Norwegian exports | ~110–125 BCM | Energy Institute Statistical Review |

The solved 2025 baseline gives US production 1,119 BCM, US LNG exports 150 BCM and
Mexican net imports 64 BCM. An out-of-sample back-cast against 2018/2021/2023
(`src/validation.py`, `data/validation_history.csv`) reproduces US production
within 1–11%, Norwegian supply within 4–14% and the US→Mexico pipeline within
10–37% (US LNG is capped at the observed level). Chinese imports are
under-predicted by 12–62% and are treated as approximate.

## Key economic parameters (`src/config.py`)

| Parameter | Value | Meaning |
|-----------|-------|---------|
| `US_GAS_COST` | 2.5 | Henry-Hub-class feed cost (model $/MMBtu-equivalent) |
| `COAL_PARITY` | 6.5 | Gas price at which gas displaces coal in Asia |
| `COAL_PARITY_SPREAD` | −2.0 … +2.0 (13 tranches) | Heterogeneous coal fleet around parity |
| US liquefaction tolling | ~2.0–5.0 | Rising-cost tranches (brownfield → expansion) |
| Trans-Pacific shipping | ~1.8 | Added to delivered US LNG into Asia |

Delivered US LNG into Asia ≈ feed (2.3) + liquefaction (~2.5) + shipping (~1.8)
≈ 6.6, in the middle of the coal-parity spread — which is why a modest share of
freed gas leaks at today's prices and the share grows as the margin widens.

## Revised calibration (`CALIBRATION = "revised"`, the paper's baseline)

- **Supply outlook** (`data/supply_outlook.csv`): explicit capacity paths for
  Qatar, other Gulf producers, North and Sub-Saharan Africa, Australia,
  Azerbaijan, Norway, other Europe, Latin America and Southeast Asia, replacing
  the generic growth factor; plus policy-determined route capacities (Russian
  pipeline and LNG to the EU, Iran, Turkmenistan–China). A 2027 anchor carries
  the Qatari capacity lost in the March 2026 Hormuz closure (IEA, Global Gas
  Security Review 2026). Force majeure on Qatari LNG was still in place at the
  end of 2026, so the 2027 value (136 BCM) may be optimistic.
- **Contract floors** (`data/contracts.csv`, `MARKET_MODE = "contracts"`):
  minimum flows on 35 established routes, rolling off as legacy contracts
  expire. `MARKET_MODE = "leastcost"` removes them (robustness benchmark).
- **Mexico**: reference-case pipeline not capacity-constrained (imports follow
  demand); Mexican shale all-in cost ≈ 4 (marginal) + 2 (capital) $/MMBtu.
- **Horizon**: snapshots 2025, 2030 … 2050; the leakage counterfactual is solved
  every second year and reported as the cumulative share (leaked ÷ displaced).
- All outlook, contract and 2050 values are approximations compiled from public
  statistics and announcements; verify before reuse.
- `CALIBRATION = "paper_v1"` restores the first-draft inputs.

## Emissions / life-cycle parameters

Lifecycle intensities are built on a licensed **ecoinvent 3.9.1** background in
Brightway with **IPCC 2021** GWP₁₀₀/GWP₂₀ characterisation, functional unit
1 MJ delivered. The gas intensity is split into a methane-independent part and a
per-percent upstream-methane term so it responds to the swept methane rate:

- Methane-independent intensity `a` ≈ 74.5 gCO₂e MJ⁻¹ (combustion ~56.1 +
  non-methane upstream/LNG-chain CO₂ ~18.4), the same at both horizons.
- Per-percent upstream-methane term `b` = 6.1 (GWP₁₀₀) / 16.8 (GWP₂₀).
- At the central `US_METHANE_RATE = 2.5%`: I_gas = 89.8 (GWP₁₀₀) / 116.5 (GWP₂₀).
- Displaced coal: I_coal = 108 (GWP₁₀₀) / 126 (GWP₂₀), incl. coal-mine methane.
- Shale-LNG and coal break even at ~5.5% methane (GWP₁₀₀) and ~3.1% (GWP₂₀).

US shale upstream methane leakage is swept over **1.5–3.7%** (central 2.5%),
spanning database averages through measurement/satellite-based estimates. It
sets the gas–coal ranking; the climate effect of leakage also depends on the
share of leaked gas that displaces coal (about 60% in the central case).

Unit conversion: 1 BCM ≈ 36 PJ, so 1 (gCO₂e MJ⁻¹ × BCM) = 0.036 Mt CO₂e.

## Data sources

- Energy Institute, *Statistical Review of World Energy* (2024).
- US Energy Information Administration (production, LNG exports, Mexico imports).
- International Energy Agency, incl. *Global Methane Tracker* and *WEO 2024*.
- EIA/ARI, *World Shale Gas and Shale Oil Resource Assessment*.
- ecoinvent 3.9.1 (licensed) for life-cycle backgrounds.

Historical emissions cross-checks use standardised inventories (CEDS/Hoesly
et al. 2018). Full input files are in `data/`.
