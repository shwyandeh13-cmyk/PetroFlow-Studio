# PetroFlow Studio — Development changelog

Integrated v4.1 release, built from the original pipeline-pressure-drop project.

| Milestone | Implemented changes | Verification / caveat |
|---|---|---|
| v1.1 — Engineering foundation | Configurable validated inputs, zero-flow handling, friction transition approximation, booster head and efficiency, exact outlet-flow root. | Original regression retained. |
| v1.2 — Modular architecture | Immutable case, fluid, segment data models; calculation, fluid, pump, economics, IO and UI separation. | No computation on import; unit/HTTP tests. |
| v1.3 — Engineering methods | Swamee–Jain, Haaland, numerical Colebrook–White, minor loss, signed elevation and kinetic-energy correction, metric/field units, warnings. | Colebrook residual and laminar analytical benchmark. |
| v1.4 — Sensitivity | One-at-a-time sweeps (flow, diameter, viscosity, density, pressure, thermal properties), root solvers and report rows. | Default case boundary 63.27 m³/h. |
| v2.0 — Dashboard | Six responsive local browser tabs, editable route/pump/cost/phase tables, run state, JSON import/export, CSV and print/PDF workflow. Optional Streamlit UI. | HTTP/API and JS template checks pass. Browser graphical QA and Streamlit runtime not available in delivery environment. |
| v2.1 — Route | Multi-segment route, intermediate nodes, segment CSV, high/low pressure, fixed pumps and single booster-location candidate checks. | Energy balance, segmented equivalence, local high-point and pressure-ceiling tests. |
| v2.2 — Pumps | Tabulated head/efficiency/NPSHr, interpolated curve, system intersection, identical series/parallel, shaft/electrical power and NPSHa/margin. | Synthetic curve only. Vendor curves, viscosity correction, detailed NPSH and commissioning needed. |
| v2.3 — Diameter | Continuous isothermal outlet boundary; discrete internal-diameter options with rechecked pressure and velocity limits after booster. | Not pipe class / commercial catalog selection. |
| v3.0 — Economics | Explicit pipe/installation/pump CAPEX; annual energy, maintenance, discounted OPEX and life-cycle cost, lowest feasible candidate. | Sample USD values are hypothetical, not quotations. |
| v3.1 — Thermal and oil properties | Constant-U temperature integration, exponential viscosity sensitivity, API reference density and independent simple PVT sensitivity. | Analytic thermal and grid convergence checks. Not black-oil or flash modeling. |
| v4.0 — Multiphase | Three-phase homogeneous frozen-property no-slip screening, pure-phase limit and fraction checks. | No Beggs–Brill, slip, compressible gas, flow-regime map, wax, hydrate or transient modeling. |
| v4.1 — QA and release | 41 unit/API tests, six benchmark references, JS template smoke checks, CI workflow, documented external comparison, original-case and thermal-route output examples. | HYSYS/field/vendor validation remains external; GitHub not modified. |

## Baseline acceptance
- Unboosted outlet: **6.8235465 barg**
- Required boost: **3.1764535 bar**
- Equivalent head: **38.0938 m**
- Hydraulic / shaft / electrical power: **6.3529 / 8.4705 / 8.9164 kW**
- Outlet-only no-pump boundary: **0.0175752876 m³/s**
- Outlet-only uniform minimum ID: **0.1572918779 m**
- Illustrative discrete economic winner: **160 mm ID** for the bundled prices.
- Illustrative pump curve crossing: **73.83 m³/h at 46.57 m**; not actual equipment selection.

## Migration
Keep the original Git history. Use the root-level `pipeline.py` as the new
entry point; supporting calculations have moved to `petroflow/`. Do not upload
`__pycache__/` or virtual environments. Old files are preserved under `legacy/`.

Suggested Git release commit:
```
feat: release PetroFlow Studio v4.1 hydraulic design and optimization toolkit
```
