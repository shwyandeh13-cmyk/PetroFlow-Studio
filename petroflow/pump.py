"""Pump curve interpolation and operating-point screening."""
from dataclasses import dataclass, replace, asdict
from .models import finite, ATM
from .hydraulics import simulate, velocity, with_inlet_booster
from .analysis import bisection


@dataclass(frozen=True)
class PumpPoint:
    flow: float
    head: float
    efficiency: float
    npshr: float
    def __post_init__(self):
        finite("flow",self.flow,0); finite("head",self.head,0)
        finite("efficiency",self.efficiency,high=1,positive=True)
        finite("NPSHr",self.npshr,0)


@dataclass(frozen=True)
class PumpCurve:
    points: tuple[PumpPoint,...]
    name: str="Illustrative curve"
    def __post_init__(self):
        if len(self.points)<2: raise ValueError("At least two pump curve points are required.")
        if any(b.flow<=a.flow or b.head>a.head for a,b in zip(self.points,self.points[1:])):
            raise ValueError("Curve must have strictly increasing flow and nonincreasing head.")
    def at(self,q,series=1,parallel=1):
        for name,value in (("series",series),("parallel",parallel)):
            if not isinstance(value,int) or isinstance(value,bool) or not 1<=value<=20:
                raise ValueError(f"{name} must be an integer from 1 to 20.")
        finite("flow",q,0)
        per=q/parallel
        if per<self.points[0].flow-1e-12 or per>self.points[-1].flow+1e-12:
            raise ValueError("Flow outside supplied pump curve range; extrapolation disabled.")
        per=max(self.points[0].flow,min(self.points[-1].flow,per))
        for a,b in zip(self.points,self.points[1:]):
            if a.flow<=per<=b.flow:
                w=(per-a.flow)/(b.flow-a.flow)
                lerp=lambda x,y:x+(y-x)*w
                return PumpPoint(q,series*lerp(a.head,b.head),lerp(a.efficiency,b.efficiency),lerp(a.npshr,b.npshr))
        raise ValueError("Cannot interpolate curve.")


def npsha(suction_gauge_pa, vapor_abs_pa, rho, g, suction_velocity, atmosphere_pa=ATM):
    finite("vapor pressure",vapor_abs_pa,0)
    finite("suction gauge pressure",suction_gauge_pa)
    finite("atmospheric pressure",atmosphere_pa,positive=True)
    finite("density",rho,positive=True); finite("gravity",g,positive=True)
    finite("suction velocity",suction_velocity,0)
    if suction_gauge_pa+atmosphere_pa<=0:
        raise ValueError("Suction absolute pressure must be positive.")
    return (suction_gauge_pa+atmosphere_pa-vapor_abs_pa)/(rho*g)+suction_velocity**2/(2*g)


def system_head(case,q):
    # Signed head to match the outlet boundary (not the clipped booster duty).
    result=simulate(replace(case,flow=q))
    return (case.required_pa-result.outlet_pa)/(case.fluid.density*case.gravity)


def operating_points(case,curve,series=1,parallel=1,vapor_abs_pa=101325.,npsh_margin_m=1.):
    """Find crossings within measured/illustrative data range only.

    Sample the domain and refine sign changes; tangencies or unsampled roots
    may be missed for nonmonotone thermal systems. NPSH is assessed at inlet
    suction; first pump governs this simple series/parallel screening.
    """
    finite("NPSH margin",npsh_margin_m,0)
    if case.segments[0].pump_head_m:
        raise ValueError("Remove fixed first-segment pump before pump-curve duty calculation.")
    # Validate layout before range calculation.
    curve.at(curve.points[0].flow*parallel,series,parallel)
    low=curve.points[0].flow*parallel; high=curve.points[-1].flow*parallel
    def residual(q): return curve.at(q,series,parallel).head-system_head(case,q)
    flows=sorted(set([low+(high-low)*i/160 for i in range(161)]+[p.flow*parallel for p in curve.points]))
    roots=[]
    for a,b in zip(flows,flows[1:]):
        fa,fb=residual(a),residual(b)
        if abs(fa)<1e-8: roots.append(a)
        if fa*fb<0: roots.append(bisection(residual,a,b))
    if abs(residual(high))<1e-8: roots.append(high)
    unique=[]
    for q in sorted(roots):
        if not unique or q-unique[-1]>1e-8: unique.append(q)
    result=[]
    for q in unique:
        point=curve.at(q,series,parallel)
        available=npsha(case.inlet_pa,vapor_abs_pa,case.fluid.density,case.gravity,
                         velocity(q,case.segments[0].diameter))
        pressure=point.head*case.fluid.density*case.gravity
        shaft=pressure*q/1000/point.efficiency
        boosted=simulate(with_inlet_booster(replace(case,flow=q,pump_efficiency=point.efficiency),pressure))
        # Numerical crossing tolerance in Pa, separate from simulate's strict comparison.
        pressure_ok=(boosted.outlet_pa>=case.required_pa-.05 and
                     boosted.min_pa>=max(case.min_pressure_pa,case.fluid.phase_limit_abs_pa-ATM)-.05 and
                     (case.max_pressure_pa is None or boosted.max_pa<=case.max_pressure_pa+.05) and
                     all(s.velocity_m_s<=case.max_velocity for s in boosted.segments))
        result.append({"flow":q,"head_m":point.head,"efficiency":point.efficiency,
                       "npshr_m":point.npshr,"npsha_m":available,"npsh_margin_m":available-point.npshr,
                       "npsh_screen_pass":available>=point.npshr+npsh_margin_m,
                       "shaft_kw":shaft,"electric_kw":shaft/case.motor_efficiency,
                       "outlet_pa":boosted.outlet_pa,"pressure_screen_pass":pressure_ok,
                       "stable_intersection":residual(max(low,q-1e-6))>=residual(min(high,q+1e-6))})
    return {"name":curve.name,"series":series,"parallel":parallel,"points":result,
            "curves":[{"flow":q,"pump_head":curve.at(q,series,parallel).head,"system_head":system_head(case,q)}
                      for q in flows],
            "note":"Illustrative duty only unless actual vendor data, viscosity corrections and system NPSH margin are verified."}
