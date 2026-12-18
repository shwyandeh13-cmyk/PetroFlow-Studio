"""Run a scenario, generate profile, and export a complete study."""
import argparse
from dataclasses import asdict,replace
import json
from pathlib import Path
from .models import Case,BAR
from .hydraulics import simulate
from .analysis import max_unboosted_flow
from .io import read_case,read_route_csv,write_json,write_csv
from .study import default_study,run_study
from .validation import benchmarks


def main(argv=None):
    parser=argparse.ArgumentParser(description="PetroFlow Studio 4.1 – educational pipeline simulation")
    parser.add_argument("--case",type=Path,help="SI case JSON")
    parser.add_argument("--study",type=Path,help="Complete study JSON; overrides --case and scalar settings")
    parser.add_argument("--route",type=Path,help="Override route from SI segment CSV")
    parser.add_argument("--method",choices=("swamee-jain","haaland","colebrook"))
    for flag in ("flow","diameter","density","viscosity","roughness","length","elevation","minor-k","efficiency","inlet-bar","required-bar"):
        parser.add_argument("--"+flag,type=float)
    parser.add_argument("--thermal",action="store_true")
    parser.add_argument("--no-show",action="store_true",help="Compatibility: no plot window")
    parser.add_argument("--no-plot",action="store_true",help="Skip optional PNG graph (matplotlib required otherwise)")
    parser.add_argument("--output",type=Path,default=Path("pressure_vs_flow.png"))
    parser.add_argument("--export",type=Path,help="Export study JSON and CSV results to folder")
    parser.add_argument("--validate",action="store_true",help="Run independent analytic benchmarks")
    parser.add_argument("--serve",action="store_true",help="Launch local web dashboard")
    args=parser.parse_args(argv)
    if args.serve:
        from .server import main as serve
        return serve([])
    if args.validate:
        rows=benchmarks()
        for row in rows: print(("PASS " if row["pass"] else "FAIL ")+row["check"]+f": {row['computed']:.9g} {row['unit']}")
        return 0 if all(row["pass"] for row in rows) else 1
    try:
        config=default_study()
        if args.study:
            config=json.loads(args.study.read_text(encoding="utf-8"))
        else:
            c=read_case(args.case) if args.case else Case()
            if args.route: c=replace(c,segments=read_route_csv(args.route))
            values={k:v for k,v in (("flow",args.flow),("friction_method",args.method),("pump_efficiency",args.efficiency)) if v is not None}
            if args.inlet_bar is not None: values["inlet_pa"]=args.inlet_bar*BAR
            if args.required_bar is not None: values["required_pa"]=args.required_bar*BAR
            if args.thermal: values["thermal"]=True
            fluid_values={k:v for k,v in (("density",args.density),("viscosity",args.viscosity)) if v is not None}
            segment_values={k:v for k,v in (("diameter",args.diameter),("roughness",args.roughness),("length",args.length),
                                            ("elevation_change",args.elevation),("minor_k",args.minor_k)) if v is not None}
            c=replace(c,fluid=replace(c.fluid,**fluid_values),segments=tuple(replace(s,**segment_values) for s in c.segments),**values)
            config["case"]=asdict(c)
            config["sensitivity"]["max"]=max(.04,c.flow*1.5)
        study=run_study(config)
        r=study["hydraulics"]
    except (ValueError,TypeError,KeyError,OSError) as exc: parser.error(str(exc))
    print("PETROFLOW STUDIO | v4.1 — educational screening")
    first=r["profile"][0]
    print(f"Flow rate: {r['flow']*3600:.3f} m³/h")
    print(f"Inlet velocity: {first['velocity_m_s']:.3f} m/s; Re = {first['reynolds']:,.0f}")
    print("Inlet Darcy factor:", "undefined (no flow)" if first["friction_factor"] is None else f"{first['friction_factor']:.6f}")
    print(f"Friction / fittings / signed elevation / kinetic: {r['friction_pa']/BAR:.3f} / {r['minor_pa']/BAR:.3f} / {r['elevation_pa']/BAR:.3f} / {r['kinetic_pa']/BAR:.3f} bar")
    print(f"Outlet pressure: {r['outlet_pa']/BAR:.3f} barg")
    print(f"Minimum inlet pressure for modeled pressure targets: {r['minimum_inlet_pa']/BAR:.3f} barg")
    print(f"Minimum along route: {r['min_pa']/BAR:.3f} barg")
    print(f"Additional inlet duty: {r['required_boost_pa']/BAR:.3f} bar | {r['required_head_m']:.2f} m")
    print(f"Hydraulic / shaft / electrical kW: {r['required_hydraulic_kw']:.3f} / {r['required_shaft_kw']:.3f} / {r['required_electric_kw']:.3f}")
    print("Outlet target:", "met" if r["meets_outlet"] else "not met")
    print("Screening:", "pass" if r["screening_pass"] else "review")
    if study["unboosted_outlet_flow_limit"] is not None:
        print(f"Unboosted outlet limit: {study['unboosted_outlet_flow_limit']:.8f} m³/s")
    for w in r["warnings"]: print("WARNING:",w)
    if args.export:
        out=args.export;out.mkdir(parents=True,exist_ok=True)
        write_json(out/"study.json",study)
        write_json(out/"scenario.json",config)
        write_csv(out/"profile.csv",r["profile"])
        write_csv(out/"diameter_options.csv",study["economics"]["rows"])
        write_csv(out/"sensitivity.csv",study["sensitivity"])
        write_csv(out/"validation.csv",benchmarks())
        print("Exported:",out)
    if not args.no_plot:
        try:
            from .plots import save_chart
            save_chart(study,args.output,show=not args.no_show)
        except ImportError:
            print("Plot skipped: install matplotlib or use the dependency-free web dashboard.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
