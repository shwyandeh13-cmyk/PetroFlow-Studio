# Modeling framework, equations and assumptions

## Units and boundary conditions
Core case and exports use SI: Q in m³/s, D/L/roughness/elevation in m, density in
kg/m³, viscosity in Pa·s, pressures in Pa gauge (unless explicitly absolute),
temperature in °C, head in m and power in kW. The displayed metric and US field
units are conversions. A nominal atmospheric pressure of 101,325 Pa is used
for gauge/absolute pressure checks; use verified local atmospheric and fluid
pressure data for real analysis.

For constant density and steady Newtonian liquid flow:
- V = 4Q/(πD²); Re = ρVD/μ.
- Darcy friction factor: 64/Re for laminar; three empirical/implicit turbulent
  methods below. For 2300 ≤ Re < 4000, the code blends laminar and turbulent
  estimates by Reynolds number, an approximation, not a physical correlation.
- Swamee–Jain: f = 0.25/[log10(ε/(3.7D) + 5.74/Re^0.9)]².
- Haaland: 1/√f = −1.8 log10[(ε/(3.7D))^1.11 + 6.9/Re].
- Colebrook–White: 1/√f = −2 log10[ε/(3.7D) + 2.51/(Re√f)],
  solved by bisection in x = 1/√f.
- Friction contribution: f(L/D)ρV²/2; fittings: KρV²/2; elevation: ρgΔz;
  kinetic correction at diameter changes: ρ(V₂²−V₁²)/2.
- P_out = P_in + Σ(ρgH_pump) − sum of friction, fittings, elevation and kinetic
  contributions. Segment elevation is linear; segment K is applied at its exit
  using its velocity. User-provided K must cover actual local losses; the
  kinetic term alone does not model contraction/expansion dissipation.
- For zero flow, friction factor is undefined; friction and fittings loss vanish.

Common Swamee–Jain range documentation is 5,000 ≤ Re ≤ 10⁸, relative roughness
between 10⁻⁶ and 10⁻². Outside this range use of the expression is flagged.
Pressure profile values are sampled at segment nodes/substeps and explicit
events. Unspecified local geometry, intermediate high points and pressure
surges are not checked.

## Pump / capacity / sizing
The minimum required additional inlet duty is the greatest of zero, outlet
target deficit, and modeled downstream local minimum pressure deficit. The
upstream suction pressure is unchanged; the pressure ceiling and velocity
criteria must still pass. Added head = ΔP/(ρg); hydraulic power = ΔP Q;
shaft power = hydraulic / pump efficiency; electrical power = shaft / motor
efficiency. Existing fixed-head station shaft power is reported separately.
A fixed-head ideal pump is a duty calculation, not actual equipment selection.

The signed system head is (required outlet pressure − unboosted predicted
outlet pressure) / (ρg), so it can be negative when natural pressure is enough.
Curve intersections use supplied piecewise-linear points. Identical pumps:
series adds head at the same per-pump flow; parallel divides total flow across
identical units and uses common head. No extrapolation beyond supplied data.
Only sign-change crossings are refined; nonmonotone cases may have missed
tangencies. Stability flag checks the local slope of pump-minus-system head.

At the assumed pump suction datum, NPSHa = (P_suction,gauge + P_atm − P_vapor,abs)/(ρg)
+ V_suction²/(2g). Compare to supplied NPSHr plus user-selected margin. Vapor
pressure is distinct from bubble-point / phase pressure used for the pipeline.
NPSHr, curve and margin defaults are **invented demonstration data**. This does
not consider manufacturer's viscosity correction, actual suction piping losses,
minimum flow, BEP allowable region, seal limits or detailed cavitation damage.
Verify curves, liquid conditions and margins with the appropriate manufacturer.

Flow root is available only in the isothermal equal-diameter case with no fixed
pumps. The continuous diameter root is uniform, isothermal and outlet-only;
local pressure and velocity remain separate. The discrete economic study is
greenfield (removes existing fixed pumps) and rechecks an inlet booster
alternative. Single candidate booster locations are enumerated at segment
entrances, not globally optimized multiple stations.

## Thermal model and PVT estimate
For a segment with constant ambient Tₐ, heat transfer coefficient U referenced
to internal perimeter πD, mass flow ṁ=ρQ and heat capacity cₚ:
T(x) = Tₐ + (T_in − Tₐ) exp[−UπDx/(ṁcₚ)].
Substeps use midpoint temperature for friction through the user-calibrated
μ(T) = μ_ref exp[β(T_ref − T)]. At zero flow this advective model is disabled.
Heat transfer coefficient and β are assumed, requiring calibration. No pump
heating, viscous dissipation, thermal transients, axial conduction or variable
density coupling.

API gravity is converted using SG₆₀ = 141.5/(API + 131.5), with approximate water
reference density 999.016 kg/m³. A separate constant-compressibility /
expansion estimate uses ρ = ρ_ref exp[c(P−P_ref)−α(T−T_ref)]. This is a local
property sensitivity, not black-oil correlations, solution GOR, flash
equilibrium or a compressible hydraulic calculation.

## Multiphase model
The educational homogeneous no-slip mixture assumes total in-situ flow and
constant specified volume fractions summing to one. ρ_mix=Σαᵢρᵢ and the chosen
simple arithmetic viscosity estimate μ_mix=Σαᵢμᵢ. The single-phase pressure
march is then applied to the pseudo-fluid. This is only preliminary sensitivity:
no regime classification, slip/holdup, compressible gas expansion, phase
equilibrium, acceleration from changing density, wax/hydrate/slugging or
multiphase pump performance. Do not select pumps using mixture results.

## Economics
All numerical cost data are illustrative currency units (default labels USD).
CAPEX is supplied pipe and installation costs per meter plus a simple pump
fixed and shaft-kW cost for positive booster duty. Annual energy = electrical
kW × operating hours × tariff. Annual maintenance = selected fraction ×
CAPEX. LCC = CAPEX + annual recurring costs × [1−(1+r)^−N]/r (N when r=0).
Rates and costs are real, constant; no taxes, inflation, salvage, replacements,
downtime, financing, wall-thickness selection or reliability risk. Feasible
means only chosen modeled pressure/velocity criteria, not certified design.

## Sources consulted
- COMSOL Pipe Flow Module User's Guide, friction factor equations and
  correlation applicability: https://doc.comsol.com/6.3/doc/com.comsol.help.pipe/PipeFlowModuleUsersGuide.pdf
- Hydraulic Institute, pump principles and NPSH definitions:
  https://datatool.pumps.org/pump-fundamentals/pump-principles.html
  and https://datatool.pumps.org/introduction-definitions-references/table-of-definitions
- RWTH Aachen, Graph Framework for Automated Urban Energy System Modeling,
  steady exponential temperature model:
  https://publications.rwth-aachen.de/record/726027/files/726027.pdf
- University of Oklahoma, Pipeline Engineering, steady heat-transfer balance:
  https://www.ou.edu/class/che-design/che5480-09/Pipeline%20Engineering.pdf
- Wiley, excerpt on homogeneous multiphase assumptions:
  https://catalogimages.wiley.com/images/db/pdf/9781118720257.excerpt.pdf

The sources establish mathematical and modeling background. They do not certify
this implementation or the example data.
