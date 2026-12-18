"""Independent analytic checks and optional external comparison (no HYSYS data)."""
import math
from dataclasses import replace
from .models import Case,Segment,Fluid,BAR
from .hydraulics import simulate,friction_factor
from .fluid import temperature_at_distance
from .analysis import max_unboosted_flow


def benchmarks():
    base=Case()
    r=simulate(base)
    lam=replace(base,flow=.0005,segments=(replace(base.segments[0],minor_k=0,elevation_change=0),))
    measured=simulate(lam).friction_pa
    s=lam.segments[0]
    poiseuille=128*lam.fluid.viscosity*s.length*lam.flow/(math.pi*s.diameter**4)
    f=friction_factor(14430.048173665176,.000045,.15,"colebrook")
    residual=1/math.sqrt(f)+2*math.log10(.000045/(3.7*.15)+2.51/(14430.048173665176*math.sqrt(f)))
    balance=base.inlet_pa+r.installed_boost_pa-r.friction_pa-r.minor_pa-r.elevation_pa-r.kinetic_pa-r.outlet_pa
    thermal=replace(base,thermal=True,segments=(replace(base.segments[0],heat_transfer_u=4),))
    temp=simulate(thermal).profile[-1].temperature_c
    expected_temp=20+(40-20)*math.exp(-4*math.pi*.15*15000/(850*.02*2000))
    def row(name,calc,ref,tol,unit):
        return {"check":name,"computed":calc,"reference":ref,"absolute_tolerance":tol,"unit":unit,"pass":abs(calc-ref)<=tol}
    return [row("Original v1.0 outlet regression (independent recorded value)",r.outlet_pa/BAR,6.823546501597,1e-8,"bar"),
            row("Laminar Hagen–Poiseuille analytic pressure loss",measured,poiseuille,1e-6,"Pa"),
            row("Colebrook equation residual",residual,0.,1e-10,"dimensionless"),
            row("Mechanical pressure balance closure",balance,0.,1e-6,"Pa"),
            row("Closed-form heat-loss solution",temp,expected_temp,1e-9,"°C"),
            row("Original unboosted outlet target root",max_unboosted_flow(base),.0175752875964,1e-9,"m³/s")]


def compare_external(case, reference_outlet_bar):
    """Compare user-supplied HYSYS/lab result only; source is not inferred."""
    from .models import finite
    finite("external outlet pressure (barg)",reference_outlet_bar)
    current=simulate(case).outlet_pa/BAR
    return {"model_outlet_barg":current,"external_outlet_barg":reference_outlet_bar,
            "absolute_error_bar":abs(current-reference_outlet_bar),
            "relative_error_percent":None if reference_outlet_bar==0 else abs(current-reference_outlet_bar)/abs(reference_outlet_bar)*100}
