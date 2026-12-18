"""Shared application service used by CLI and both dashboards."""
from dataclasses import asdict,replace
from .models import Case
from .hydraulics import simulate
from .analysis import max_unboosted_flow,sensitivity,minimum_uniform_diameter,booster_locations
from .pump import PumpCurve,PumpPoint,operating_points
from .economics import DiameterOption,EconomicInputs,compare_diameters
from .multiphase import Phase,homogeneous_screen
from .fluid import density_from_api,oil_pvt_estimate
from .io import case_from_dict


def default_study():
    return {"case":asdict(Case()),
            "pump":{"name":"Illustrative centrifugal curve (not vendor data)","series":1,"parallel":1,
                    "vapor_abs_pa":101325.,"npsh_margin_m":1.0,
                    "points":[{"flow":q,"head":h,"efficiency":e,"npshr":n} for q,h,e,n in [
                        (.004,68,.44,2.0),(.010,64,.62,2.2),(.015,57,.74,2.6),
                        (.020,48,.79,3.2),(.025,34,.74,4.0),(.030,17,.58,5.5)]]},
            "economics":asdict(EconomicInputs()),
            "diameters":[asdict(DiameterOption(d,c,34,label)) for d,c,label in [
                (.100,28,"100 mm ID"),(.125,35,"125 mm ID"),(.150,43,"150 mm ID"),
                (.160,48,"160 mm ID"),(.175,54,"175 mm ID"),(.200,66,"200 mm ID"),(.250,94,"250 mm ID")]],
            "phases":[asdict(Phase(.75,850,.01,"oil")),asdict(Phase(.15,1000,.001,"water")),
                      asdict(Phase(.10,15,.000015,"gas"))],
            "pvt":{"api":35.,"pressure_abs_pa":2.6e6,"ref_pressure_abs_pa":101325.,
                   "compressibility_pa_inv":8e-10,"temperature_c":40.,"reference_c":15.56,"expansion_k_inv":.0007},
            "sensitivity":{"parameter":"flow","min":0.0,"max":.04,"samples":41}}


def run_study(config):
    case=case_from_dict(config["case"])
    result=simulate(case)
    sens=config.get("sensitivity",default_study()["sensitivity"])
    n=sens["samples"]
    if not isinstance(n,int) or not 2<=n<=200: raise ValueError("Sensitivity needs 2–200 samples.")
    lo,hi=sens["min"],sens["max"]
    if hi<=lo: raise ValueError("Sensitivity maximum must exceed minimum.")
    rows=sensitivity(case,sens["parameter"],[lo+(hi-lo)*i/(n-1) for i in range(n)])
    flow_limit=max_unboosted_flow(case)
    uniform_d=None
    if not case.thermal:
        uniform_d=minimum_uniform_diameter(case,max(.05,2*max(s.roughness for s in case.segments)),max(.5,2*max(s.diameter for s in case.segments)))
    pump_config=config.get("pump",default_study()["pump"])
    if len(pump_config["points"])>100: raise ValueError("At most 100 pump curve points.")
    curve=PumpCurve(tuple(PumpPoint(**p) for p in pump_config["points"]),pump_config["name"])
    try:
        pump=operating_points(case,curve,pump_config["series"],pump_config["parallel"],
                              pump_config["vapor_abs_pa"],pump_config["npsh_margin_m"])
    except ValueError as exc:
        # Fixed pump at the first inlet is incompatible with the alternative
        # vendor-curve scenario. Allow all other sections to remain usable.
        if case.segments[0].pump_head_m:
            pump={"points":[],"curves":[],"note":str(exc)}
        else: raise
    options=config.get("diameters",default_study()["diameters"])
    if not 1<=len(options)<=50: raise ValueError("Provide 1 to 50 diameter alternatives.")
    economic=compare_diameters(case,[DiameterOption(**opt) for opt in options],
                               EconomicInputs(**config.get("economics",{})))
    phases=[Phase(**p) for p in config.get("phases",default_study()["phases"])]
    if not 1<=len(phases)<=10: raise ValueError("Provide 1 to 10 phase entries.")
    multi=homogeneous_screen(case,phases)
    multi["profile"]=[asdict(n) for n in multi["profile"]]
    pvt=dict(config.get("pvt",default_study()["pvt"]))
    api=pvt.pop("api")
    reference_density=density_from_api(api)
    estimate=oil_pvt_estimate(reference_density,**pvt)
    return {"case":asdict(case),"hydraulics":result.as_dict(),"sensitivity":rows,"sensitivity_parameter":sens["parameter"],
            "unboosted_outlet_flow_limit":flow_limit,"unboosted_uniform_diameter_limit":uniform_d,
            "boosters":booster_locations(case),"pump":pump,"economics":economic,"multiphase":multi,
            "pvt":{"api":api,"reference_density":reference_density,"estimated_density":estimate}}
