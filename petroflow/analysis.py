"""Sensitivity, bracketed design calculations, and booster location screening."""
from dataclasses import replace
from .models import BAR, finite
from .hydraulics import simulate, pressure_floor


def bisection(function, lo, hi, tol=1e-10):
    a,b=function(lo),function(hi)
    if a==0: return lo
    if b==0: return hi
    if a*b>0: raise ValueError("Root is not bracketed.")
    for _ in range(160):
        mid=(lo+hi)/2
        y=function(mid)
        if abs(hi-lo)<=tol or y==0: return mid
        if a*y>0: lo,a=mid,y
        else: hi,b=mid,y
    raise RuntimeError("Root solver failed to converge.")


def without_pumps(case):
    return replace(case,segments=tuple(replace(s,pump_head_m=0.) for s in case.segments))


def max_unboosted_flow(case):
    """Outlet-target boundary for isothermal, equal-diameter route only.

    Returns None if static head is inadequate. Local pressure, phase and velocity
    constraints are separate. Thermal and changing-diameter cases should use
    bounded sensitivity or constrained search, not assume a monotone curve.
    """
    base=without_pumps(case)
    if base.thermal or len({s.diameter for s in base.segments})>1:
        return None
    def margin(q):
        return simulate(replace(base,flow=q)).outlet_pa-base.required_pa
    static=margin(0)
    if static < -1e-6: return None
    if abs(static)<=1e-6: return 0.
    high=max(.001,base.flow)
    for _ in range(50):
        if margin(high)<=0: return bisection(margin,0.,high)
        high*=2
    raise ValueError("Cannot bracket unboosted outlet flow.")


def sensitivity(case, parameter, values):
    """One-at-a-time sensitivity, all outputs retain the same SI schema."""
    rows=[]
    for val in values:
        finite(parameter,val)
        if parameter in ("flow","inlet_pa","required_pa","inlet_temperature_c","pump_efficiency"):
            changed=replace(case,**{parameter:val})
        elif parameter in ("diameter","roughness","heat_transfer_u","ambient_c"):
            changed=replace(case,segments=tuple(replace(s,**{parameter:val}) for s in case.segments))
        elif parameter in ("density","viscosity","viscosity_beta"):
            changed=replace(case,fluid=replace(case.fluid,**{parameter:val}))
        else: raise ValueError("Unsupported sensitivity parameter.")
        result=simulate(changed)
        rows.append({"value":val,"outlet_pa":result.outlet_pa,"minimum_pa":result.min_pa,
                     "boost_pa":result.required_boost_pa,"electric_kw":result.required_electric_kw,
                     "screening_pass":result.screening_pass,
                     "velocity_max":max(s.velocity_m_s for s in result.segments)})
    return rows


def minimum_uniform_diameter(case, lower=.05, upper=.5):
    """Isothermal outlet-only no-pump boundary, not a commercial pipe selection."""
    if case.thermal: raise ValueError("Use a discrete sweep for thermal cases.")
    finite("lower diameter",lower,positive=True); finite("upper diameter",upper,positive=True)
    if upper<=lower: raise ValueError("Upper diameter must exceed lower diameter.")
    base=without_pumps(case)
    def margin(d):
        return simulate(replace(base,segments=tuple(replace(s,diameter=d) for s in base.segments))).outlet_pa-base.required_pa
    if margin(lower)>=0: return lower
    if margin(upper)<0: return None
    return bisection(margin,lower,upper)


def booster_locations(case):
    """Enumerate one additional fixed-head pump at segment entrances.

    Candidate duty meets the local and outlet pressure minimum downstream;
    simulate every candidate again, preserving pre-pump suction conditions.
    Existing pumps are not relocated. No claim of global station optimization.
    """
    original=simulate(case); floor=pressure_floor(case)
    candidates=[]; starts=[0.]
    for s in case.segments[:-1]: starts.append(starts[-1]+s.length)
    for ix,s in enumerate(case.segments):
        if s.pump_head_m: continue
        x=starts[ix]
        post=[n for n in original.profile if n.distance_m>x+1e-7]
        if not post: continue
        # The suction at this location cannot be raised by the candidate.
        pre=[n for n in original.profile if n.distance_m<=x+1e-7]
        required=max(0.,case.required_pa-original.outlet_pa,
                     floor-min(n.pressure_pa for n in post))
        # Diameter change occurs before the pump at the segment entrance.
        parts=list(case.segments)
        parts[ix]=replace(s,pump_head_m=required/(case.fluid.density*case.gravity),
                          pump_efficiency=case.pump_efficiency)
        result=simulate(replace(case,segments=tuple(parts)))
        feasible=result.screening_pass
        candidates.append({"segment":s.name,"distance_m":x,"boost_pa":required,
                           "head_m":required/(case.fluid.density*case.gravity),
                           "electric_kw":required*case.flow/1000/case.pump_efficiency/case.motor_efficiency,
                           "suction_pa":pre[-1].pressure_pa,"outlet_pa":result.outlet_pa,
                           "min_pa":result.min_pa,"max_pa":result.max_pa,"feasible":feasible,
                           "warnings":list(result.warnings)})
    return candidates
