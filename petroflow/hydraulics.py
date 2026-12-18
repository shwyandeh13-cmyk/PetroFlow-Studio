"""Steady incompressible hydraulic simulation and pressure profile."""
import math
from dataclasses import dataclass, asdict, replace
from .models import Case, ATM, BAR, finite, METHODS
from .fluid import temperature_at_distance, viscosity_at_temperature


def velocity(q, d):
    finite("flow", q, 0); finite("diameter", d, positive=True)
    return 4*q/(math.pi*d*d)


def reynolds(rho, v, d, mu):
    return rho*v*d/mu


def flow_regime(re):
    if re == 0: return "no flow"
    if re < 2300: return "laminar"
    if re < 4000: return "transitional"
    return "turbulent"


def friction_factor(re, roughness, diameter, method="swamee-jain"):
    """Darcy factor. Transitional blending is explicitly approximate."""
    finite("Re", re, 0); finite("roughness", roughness, 0); finite("diameter", diameter, positive=True)
    if roughness >= diameter or method not in METHODS:
        raise ValueError("Invalid roughness or friction method.")
    if re == 0: return None
    if re <= 2300: return 64/re
    rr=roughness/diameter
    if method=="swamee-jain":
        ft=.25/math.log10(rr/3.7+5.74/re**.9)**2
    elif method=="haaland":
        ft=(-1.8*math.log10((rr/3.7)**1.11+6.9/re))**-2
    else:
        # Solve in x=1/sqrt(f) by bisection. Residual strictly increasing.
        lo,hi=0.0,100.0
        for _ in range(70):
            x=(lo+hi)/2
            val=x+2*math.log10(rr/3.7+2.51*x/re)
            if val>0: hi=x
            else: lo=x
        ft=((hi+lo)/2)**-2
    if re >= 4000: return ft
    w=(re-2300)/1700
    return (1-w)*64/re+w*ft


@dataclass(frozen=True)
class Node:
    distance_m: float
    elevation_m: float
    pressure_pa: float
    temperature_c: float
    velocity_m_s: float
    reynolds: float
    friction_factor: float | None
    segment: str
    event: str


@dataclass(frozen=True)
class SegmentResult:
    name: str
    start_m: float
    end_m: float
    inlet_pa: float
    outlet_pa: float
    friction_pa: float
    minor_pa: float
    elevation_pa: float
    kinetic_pa: float
    pump_added_pa: float
    shaft_kw: float
    velocity_m_s: float
    outlet_temperature_c: float


@dataclass(frozen=True)
class Result:
    flow: float
    outlet_pa: float
    min_pa: float
    max_pa: float
    min_distance_m: float
    friction_pa: float
    minor_pa: float
    elevation_pa: float
    kinetic_pa: float
    installed_boost_pa: float
    installed_shaft_kw: float
    required_boost_pa: float
    minimum_inlet_pa: float
    required_head_m: float
    required_hydraulic_kw: float
    required_shaft_kw: float
    required_electric_kw: float
    meets_outlet: bool
    screening_pass: bool
    inlet_boost_feasible: bool
    warnings: tuple[str,...]
    profile: tuple[Node,...]
    segments: tuple[SegmentResult,...]

    def as_dict(self):
        return asdict(self)


def pressure_floor(case):
    return max(case.min_pressure_pa, case.fluid.phase_limit_abs_pa-ATM)


def simulate(case: Case) -> Result:
    """March along ordered segments. Elevation is linear within each segment.

    Diameter changes conserve total mechanical head, with extra local K supplied
    by the user. Each segment's K is lumped at its outlet. Fixed pumps add head
    at segment inlets; no pump curve is assumed in this calculation.
    """
    rho=case.fluid.density; q=case.flow; g=case.gravity
    p=case.inlet_pa; z=x=0.; temp=case.inlet_temperature_c
    previous_v=velocity(q,case.segments[0].diameter)
    nodes=[]; summaries=[]; notes=set()
    total_major=total_minor=total_elev=total_kinetic=total_pump=total_shaft=0.
    if case.thermal and q==0:
        notes.add("Zero flow: steady advective thermal model is disabled; temperature retained.")
    def add(segment,event,v,re,f):
        nodes.append(Node(x,z,p,temp,v,re,f,segment,event))
    for ix,s in enumerate(case.segments):
        start=x; pre=p; v=velocity(q,s.diameter)
        mu=case.fluid.viscosity
        if case.thermal and q>0:
            mu=viscosity_at_temperature(mu,case.fluid.viscosity_beta,temp,case.fluid.reference_temperature_c)
        re=reynolds(rho,v,s.diameter,mu)
        f=friction_factor(re,s.roughness,s.diameter,case.friction_method)
        if ix==0: add(s.name,"inlet",v,re,f)
        kinetic=rho*(v*v-previous_v*previous_v)/2
        if ix>0 and kinetic:
            p-=kinetic
            add(s.name,"diameter change",v,re,f)
        boost=rho*g*s.pump_head_m
        if boost:
            p+=boost
            add(s.name,"pump discharge",v,re,f)
        shaft=boost*q/1000/s.pump_efficiency
        major=0.; chunk=s.length/case.steps_per_segment
        dz=s.elevation_change/case.steps_per_segment
        for step in range(case.steps_per_segment):
            if case.thermal and q>0:
                t_mid=temperature_at_distance(temp,s.ambient_c,s.heat_transfer_u,s.diameter,rho*q,case.fluid.heat_capacity,chunk/2)
                mu=viscosity_at_temperature(case.fluid.viscosity,case.fluid.viscosity_beta,t_mid,case.fluid.reference_temperature_c)
                next_t=temperature_at_distance(temp,s.ambient_c,s.heat_transfer_u,s.diameter,rho*q,case.fluid.heat_capacity,chunk)
                re=reynolds(rho,v,s.diameter,mu)
                f=friction_factor(re,s.roughness,s.diameter,case.friction_method)
                temp=next_t
            if 2300<=re<4000: notes.add("Transitional flow: interpolated friction factor; uncertain regime.")
            if case.friction_method=="swamee-jain" and re>=4000 and not (5000<=re<=1e8 and 1e-6<=s.roughness/s.diameter<=.01):
                notes.add("Swamee–Jain used outside its commonly documented correlation range.")
            if case.friction_method=="haaland" and re>=4000 and re>1e8:
                notes.add("Haaland Reynolds number exceeds common correlation range.")
            dp=0. if f is None else f*chunk/s.diameter*rho*v*v/2
            major+=dp; p-=dp+rho*g*dz
            x=start+(step+1)*chunk; z+=dz
            add(s.name,"pipe",v,re,f)
        minor=s.minor_k*rho*v*v/2
        p-=minor
        if minor: add(s.name,"fittings / exit",v,re,f)
        elev=rho*g*s.elevation_change
        summaries.append(SegmentResult(s.name,start,x,pre,p,major,minor,elev,kinetic,boost,shaft,v,temp))
        total_major+=major; total_minor+=minor; total_elev+=elev
        total_kinetic+=kinetic; total_pump+=boost; total_shaft+=shaft
        previous_v=v
    lowest=min(nodes,key=lambda n:n.pressure_pa); high=max(n.pressure_pa for n in nodes)
    floor=pressure_floor(case)
    # A new inlet pump shifts the discharge and all downstream states; the
    # actual inlet/suction remains unchanged.
    downstream=nodes[1:] if len(nodes)>1 else nodes
    downstream_low=min(n.pressure_pa for n in downstream)
    downstream_high=max([case.inlet_pa]+[n.pressure_pa for n in downstream])
    boost=max(0.,case.required_pa-p,floor-downstream_low)
    high_with_boost=downstream_high+boost
    # Include the new pump discharge before the first segment (and existing pump).
    inlet_ok=case.inlet_pa>=floor-1e-6
    velocity_ok=all(s.velocity_m_s<=case.max_velocity+1e-12 for s in summaries)
    max_ok=case.max_pressure_pa is None or high<=case.max_pressure_pa+1e-6
    upper_boost_ok=case.max_pressure_pa is None or high_with_boost<=case.max_pressure_pa+1e-6
    feasibility=inlet_ok and velocity_ok and upper_boost_ok
    if lowest.pressure_pa+ATM<=0: notes.add("Nonpositive absolute pressure: theoretical extrapolation only.")
    if lowest.pressure_pa<floor-1e-6: notes.add("Local minimum pressure / assumed phase-limit criterion violated.")
    if not max_ok: notes.add("Maximum pressure screening ceiling exceeded.")
    if not velocity_ok: notes.add("At least one segment exceeds the chosen velocity screening limit.")
    if p<case.required_pa-1e-6: notes.add("Separator outlet target not met.")
    if not feasibility: notes.add("An added inlet booster alone does not satisfy all modeled screening constraints.")
    if q==0: notes.add("Static condition: pump power and actual pump operation cannot be inferred.")
    minimum_inlet=case.inlet_pa+max(case.required_pa-p,floor-lowest.pressure_pa)
    hydraulic=boost*q/1000
    shaft=hydraulic/case.pump_efficiency
    meets=p>=case.required_pa-1e-6
    return Result(q,p,lowest.pressure_pa,high,lowest.distance_m,total_major,total_minor,total_elev,total_kinetic,
                  total_pump,total_shaft,boost,minimum_inlet,boost/(rho*g),hydraulic,shaft,shaft/case.motor_efficiency,
                  meets,meets and lowest.pressure_pa>=floor-1e-6 and max_ok and velocity_ok,
                  feasibility,tuple(sorted(notes)),tuple(nodes),tuple(summaries))


def with_inlet_booster(case, pressure_pa):
    """Add calculated inlet head to first segment without altering suction pressure."""
    finite("boost",pressure_pa,0)
    first=case.segments[0]
    # Only for a standalone added duty; combine head if a fixed pump already exists,
    # but retain original efficiency for its separate duty accounting.
    if first.pump_head_m and pressure_pa:
        raise ValueError("Remove existing first-segment pump before adding a new inlet booster.")
    modified=replace(first,pump_head_m=first.pump_head_m+pressure_pa/(case.fluid.density*case.gravity),
                     pump_efficiency=case.pump_efficiency if pressure_pa else first.pump_efficiency)
    return replace(case,segments=(modified,)+case.segments[1:])
