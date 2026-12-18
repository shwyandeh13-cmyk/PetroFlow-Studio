"""Preliminary homogeneous, frozen-property no-slip oil/water/gas model."""
from dataclasses import dataclass, replace
from .models import Fluid, finite
from .hydraulics import simulate


@dataclass(frozen=True)
class Phase:
    fraction: float  # in-situ volumetric fraction at supplied conditions
    density: float
    viscosity: float
    name: str
    def __post_init__(self):
        finite("fraction",self.fraction,0,1)
        finite("phase density",self.density,positive=True)
        finite("phase viscosity",self.viscosity,positive=True)


def mixture_properties(phases):
    if not phases or abs(sum(p.fraction for p in phases)-1)>1e-8:
        raise ValueError("In-situ volumetric fractions must sum to 1.")
    rho=sum(p.fraction*p.density for p in phases)
    mu=sum(p.fraction*p.viscosity for p in phases)
    return rho,mu


def homogeneous_screen(case,phases):
    """Uses constant volume-weighted density and arithmetic mixture viscosity.

    No slip, holdup, gas expansion, phase change, acceleration due to expansion,
    regime map or Beggs–Brill. Result is sensitivity only; do not use for pump
    selection. Thermal mode disabled; input flow is total in-situ mixture flow.
    """
    density,viscosity=mixture_properties(phases)
    pseudo=replace(case.fluid,density=density,viscosity=viscosity,name="Homogeneous mixture")
    r=simulate(replace(case,fluid=pseudo,thermal=False))
    return {"density":density,"viscosity":viscosity,"outlet_pa":r.outlet_pa,
            "friction_pa":r.friction_pa,"elevation_pa":r.elevation_pa,
            "minor_pa":r.minor_pa,"min_pa":r.min_pa,
            "warnings":list(r.warnings)+["No-slip, frozen in-situ phase fractions and properties. Gas expansion/slip and real multiphase pump behavior are omitted. Not a design or capacity result."],
            "profile":r.profile}
