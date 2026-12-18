# Pipeline Pressure Drop Calculator

A Python tool that checks whether a crude oil pipeline needs a booster pump to deliver oil from a wellhead to a processing unit at the required pressure.

## Problem

Crude oil flows from a wellhead through a 15 km steel pipeline to a separator located 30 m higher. The separator needs at least 10 bar at its inlet. Is the wellhead pressure enough, or is a pump required?

| Parameter | Value |
|---|---|
| Flow rate, Q | 0.02 m³/s |
| Pipe inner diameter, D | 0.15 m |
| Pipe length, L | 15 km |
| Oil density, ρ | 850 kg/m³ |
| Oil viscosity, μ | 0.01 Pa·s |
| Pipe roughness, ε | 0.045 mm (commercial steel) |
| Elevation gain, Δz | 30 m |
| Minor loss coefficients, ΣK | 10 |
| Wellhead pressure | 25 bar |
| Required separator pressure | 10 bar |

## Method

1. Flow velocity from Q and pipe area
2. Reynolds number and flow regime (laminar, transitional, turbulent)
3. Darcy friction factor: 64/Re for laminar flow, Swamee-Jain equation for turbulent flow
4. Pressure losses:
   - Friction (Darcy-Weisbach): ΔP = f (L/D) ρV²/2
   - Fittings and valves: ΔP = ΣK ρV²/2
   - Elevation: ΔP = ρgΔz
5. Pressure at the separator and the pump pressure and hydraulic power needed
6. Sensitivity of separator pressure to flow rate (plot)

## Results

| Quantity | Value |
|---|---|
| Velocity | 1.132 m/s |
| Reynolds number | 14,430 (turbulent) |
| Friction factor | 0.0287 |
| Friction loss | 15.62 bar |
| Minor losses | 0.054 bar |
| Elevation loss | 2.50 bar |
| Total pressure drop | 18.18 bar |
| Pressure at separator | 6.82 bar |

**Conclusion:** the wellhead pressure is not enough. A booster pump must add about **3.18 bar**, a hydraulic power of about **6.4 kW** (before pump efficiency).

![Pressure at separator vs flow rate](pressure_vs_flow.png)

Without a pump, the line can deliver at most about **0.0177 m³/s** while keeping 10 bar at the separator. Friction dominates the losses, so pressure drops quickly as flow increases.

## How to run

```bash
pip install -r requirements.txt
python pipeline.py
```

## Possible extensions

- Include pump efficiency to get shaft power
- Compare different pipe diameters
- Temperature-dependent viscosity

## Author

Shayan Dehghani, B.Sc. Petroleum Engineering student, Payame Noor University