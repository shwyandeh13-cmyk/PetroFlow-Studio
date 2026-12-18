# PetroFlow Studio · v4.1

**Petroleum Pipeline Hydraulic Simulation, Design & Optimization**

PetroFlow Studio develops the original wellhead-to-separator pressure-drop
calculator into a modular educational engineering toolkit. It runs locally on
Python 3.10+ and does not send engineering inputs to an external service.

![Four model-generated study charts](outputs/study-overview.png)

> **Engineering scope:** Screening and education only. This is not a certified
> pipeline design tool. Pressure limits, fluid inputs, pump curves and costs
> must be reviewed against genuine project data. No vendor, HYSYS or field
> validation data are claimed.

## Quick start (recommended)

After extracting the ZIP, open a terminal in the folder containing `app.py`.

```bash
python --version
python app.py
```

Open **http://127.0.0.1:8501** in your browser. The recommended dashboard uses
Python's standard library and local HTML/CSS/JavaScript; no Streamlit, NumPy or
other package is required for it. Stop with Ctrl+C.

Change flow, pressures, fluid, pipe profile, heat loss, friction correlation, pump
curve, candidate internal diameters, prices and phase fractions. Press **Run
study** after changes. Results always represent the last successfully solved
case. The UI offers metric and oilfield units; JSON and CSV are SI. Use
**Validation & export** for study JSON, profile CSV, economics CSV, sensitivity
CSV, benchmark CSV and the browser Print / PDF dialog.

For a three-segment example, open Route & thermal and choose Load 3-segment route.
Or import `data/thermal_route_study.json`. To return to the original case,
import `data/base_study.json`.

### Command-line workflow

```bash
python pipeline.py --no-plot
python pipeline.py --flow 0.02 --diameter 0.160 --efficiency 0.80 --no-plot
python pipeline.py --method colebrook --no-plot
python pipeline.py --study data/thermal_route_study.json --no-plot --export results
python pipeline.py --validate
python -m unittest discover -s tests -v
```

The original filename and scalar flags are retained as a convenient entry point.
The original single-file implementation and README are archived under `legacy/`.

To generate a PNG sensitivity chart in the CLI, install the optional plotting
dependency:

```bash
python -m pip install -r requirements.txt
python pipeline.py --no-show --output pressure_vs_flow.png
```

### Optional Streamlit front end

```bash
python -m pip install -r requirements-streamlit.txt
python -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8502
```

This optional alternative exposes the same calculation service through a full
scenario JSON editor and tabbed reports. Its syntax has been checked; its
runtime was not exercised in the delivery environment because Streamlit was
not installed. The dependency-free dashboard is the recommended interface.

## Original case: reproduced results

| Quantity | Value |
|---|---:|
| Flow | 72.00 m³/h |
| Internal diameter | 150 mm |
| Length | 15 km |
| Density | 850 kg/m³ |
| Dynamic viscosity | 10 cP |
| Inlet | 25 barg |
| Outlet target | 10 barg |
| Velocity | 1.132 m/s |
| Reynolds number | 14,430 |
| Darcy factor (Swamee–Jain) | 0.02869 |
| Friction | 15.620 bar |
| Fittings | 0.054 bar |
| Elevation | 2.502 bar |
| Unboosted outlet | 6.824 barg |
| Minimum inlet pressure for modeled pressure targets | 28.176 barg |
| Additional inlet boost | 3.176 bar |
| Required equivalent head | 38.09 m |
| Hydraulic power | 6.353 kW |
| Shaft power (75% efficiency assumed) | 8.471 kW |
| Electrical input (95% motor efficiency assumed) | 8.916 kW |
| Outlet-only unboosted flow limit | 63.27 m³/h |
| Outlet-only continuous minimum internal diameter | 157.29 mm |

The pressure limit and continuous diameter are **model boundaries**, not safe
throughput ratings or commercial pipe recommendations. The default phase
pressure floor, maximum pressure and velocity thresholds are illustrative.

## Features by module

- **Hydraulics** — validated immutable inputs; Darcy–Weisbach; laminar, approximate transitional and turbulent regimes; Swamee–Jain, Haaland and numerical Colebrook–White. Zero-flow and signed elevation handling.
- **Route** — ordered pipe segments with geometry, roughness, fittings, net elevations, fixed pump heads, intermediate pressures, kinetic head change and local constraint warnings. CSV import.
- **Sensitivity and sizing** — one-at-a-time parameter sweeps, bracketed flow/diameter boundaries for applicable isothermal scenarios and discrete uniform internal-diameter screening.
- **Pumps** — interpolated head, efficiency and NPSHr curves, no extrapolation; pump/system intersections; identical units in series and parallel; NPSHa and explicitly chosen margin; single additional booster-location candidates at segment entrances.
- **Economics** — pipe and installation cost, estimated pump purchase cost, electrical energy, maintenance, real discount rate and life-cycle present value; choose lowest-cost feasible option under the supplied screening limits.
- **Thermal and PVT** — constant-U plug-flow temperature model, temperature-dependent viscosity, stand-alone reference API gravity and simple pressure/temperature density sensitivity.
- **Multiphase** — preliminary homogeneous oil/water/gas calculation, fixed in-situ fractions and mixture arithmetic viscosity; no slip or gas expansion. This is not Beggs–Brill or an industrial multiphase solver.
- **Validation** — 41 standard-library unit and HTTP API integration tests; six analytical/regression benchmarks; external outlet-pressure comparison field and documented HYSYS workflow.

## Package layout

```
app.py                         # recommended local dashboard
pipeline.py                    # CLI / original filename retained
streamlit_app.py               # optional Streamlit UI
petroflow/
  models.py                    # scenario data and validation
  hydraulics.py                # Darcy pressure profile
  fluid.py                     # API, viscosity, thermal/PVT helpers
  analysis.py                  # sensitivity, sizing, booster locations
  pump.py                      # curve and NPSH calculations
  economics.py                 # discounted life-cycle comparisons
  multiphase.py                # homogeneous screening
  units.py                     # metric/field conversions
  io.py, study.py               # scenario and calculation service
  cli.py, server.py, plots.py    # applications and chart output
web/                           # responsive browser UI
data/                          # reproducible SI inputs, illustrative data
tests/                         # 41 tests and JS template smoke test
examples/                      # reproducibility scripts
outputs/                       # actual base and thermal-route result files
docs/                          # engineering notes & validation protocol
legacy/                        # original unmodified v1.0 materials
.github/workflows/tests.yml    # GitHub Actions on Python 3.10 and 3.12
```

## Validation and limitations

Run `python pipeline.py --validate` to reproduce original-case regression,
Hagen–Poiseuille laminar loss, Colebrook residual, energy-balance closure,
closed-form heat loss and the original flow-boundary checks. The more extensive
test suite additionally checks invalid entries, discontinuities, pressure
constraints, pump interpolation, economics, pure-phase limits and HTTP API.
See [validation protocol](docs/VALIDATION.md) for a genuine Aspen HYSYS or
field comparison. See [model equations and assumptions](docs/MODELS.md) for
limits, units and sources.

No external simulation software was available. The optional Streamlit runtime
and physical browser rendering could not be exercised in the delivery environment;
the local HTTP API, JavaScript syntax, all six generated view templates and CSV
helpers were tested. Those template tests do not replace browser interaction QA.
The CI workflow is supplied but has not been run on GitHub.

## Release status

See [CHANGELOG.md](CHANGELOG.md) for stages v1.1 through v4.1. This is an
integrated release of the original project, not twelve separate Git commits.
Choose the repository license explicitly before public redistribution; this
bundle does not assign a license on the owner's behalf.

## Author

Shayan Dehghani, B.Sc. Petroleum Engineering student, Payame Noor University
