# Verification and external validation protocol

## Completed verification
The automated tests use known numerical references, analytic equations, limit
cases, conservation/closure, and HTTP API calls. Run:

```bash
python -m unittest discover -s tests -v
python pipeline.py --validate
python pipeline.py --no-plot --export outputs
node tests/ui_smoke.js
```

The delivery environment completed 41 Python tests and all six benchmarks; the
Node test generated all six UI view templates with actual study results and
exercised the CSV parser/serializer. Chromium's executable was unavailable, so
a real browser/pixel test could not be completed. Optional Streamlit was not
installed. Verify both interfaces on your computer as appropriate.

## Aspen HYSYS / field-data validation (not yet performed)
This is a protocol, not a recorded HYSYS simulation.

1. In a separate licensed process simulator, construct the original
   single-phase case using the same actual fluid description. If the simulator
   cannot directly use constant density/viscosity, document its property model
   and compare actual values at operating pressure and temperature.
2. Use 15,000 m, 0.150 m internal diameter, roughness 45 µm, 30 m net elevation,
   volumetric flow 0.020 m³/s at the specified liquid conditions, inlet 25 barg
   (26.01325 bara with the nominal conversion), and target 10 barg.
3. Represent fittings using a consistent equivalent loss convention with a
   total K of 10 based on pipe velocity; avoid double counting.
4. Set heat transfer off for the baseline, ensure single liquid phase and
   match friction method if available. A different correlation/property
   package can create legitimate difference.
5. Extract predicted separator pressure, friction loss, local pressures,
   properties and pump duty from genuine simulation output. Record version,
   property package, exact pressure basis, conditions, units and source file.
6. Enter the actual reference outlet gauge pressure in the dashboard's
   Validation & export tab (or call `compare_external(case, reference_barg)`).
   It displays absolute and relative discrepancy; percent is undefined for
   zero reference. Match pressure datum before calculating differences.
7. Repeat for laminar, turbulent, alternative diameters, variable elevations,
   thermal data and pump curve cases. For multiphase, compare the simple
   homogeneous estimate only as a screening baseline; expect potentially
   significant differences from compressible slip models.
8. Set case-specific acceptance tolerances before comparison and investigate
   discrepancies. Do not infer industrial fitness from numerical regression.

## Reference data status
No HYSYS run, vendor curve, field test or commercial cost quote is provided.
`data/external_validation_template.csv` is intentionally blank in the external
reference columns. Replace demonstration phase, cost and curve inputs with
verified project data. Any safety or operating decision requires qualified
engineering review and applicable codes/rating checks.
