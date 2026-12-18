"""Discrete diameter and life-cycle cost comparison (real, constant currency)."""
from dataclasses import dataclass, replace
from .models import finite
from .hydraulics import simulate, with_inlet_booster
from .analysis import without_pumps


@dataclass(frozen=True)
class DiameterOption:
    diameter: float
    pipe_cost_per_m: float
    installation_cost_per_m: float
    label: str=""
    def __post_init__(self):
        finite("diameter",self.diameter,positive=True)
        finite("pipe cost",self.pipe_cost_per_m,0)
        finite("installation cost",self.installation_cost_per_m,0)


@dataclass(frozen=True)
class EconomicInputs:
    electricity_per_kwh: float=.15
    operating_hours: float=8000
    years: int=20
    discount_rate: float=.08
    annual_maintenance_fraction: float=.02
    pump_fixed_cost: float=8000
    pump_cost_per_kw: float=800
    currency: str="USD (illustrative)"
    def __post_init__(self):
        finite("electricity price",self.electricity_per_kwh,0)
        finite("operating hours",self.operating_hours,0,8760)
        if not isinstance(self.years,int) or self.years<1 or self.years>100: raise ValueError("Years must be an integer from 1 to 100.")
        finite("real discount rate",self.discount_rate,0,1)
        finite("maintenance fraction",self.annual_maintenance_fraction,0,1)
        finite("pump fixed cost",self.pump_fixed_cost,0)
        finite("pump cost per kW",self.pump_cost_per_kw,0)


def annuity_factor(rate,years):
    return years if rate==0 else -__import__("math").expm1(-years*__import__("math").log1p(rate))/rate


def compare_diameters(case,options,economics):
    """Greenfield alternatives; fixed pumps removed, optional inlet duty added.

    Unit pipe costs are explicit assumptions, not market prices. This screening
    includes selected pressure/velocity limits, not pipe stress or pump selection.
    """
    base=without_pumps(case); rows=[]
    length=sum(s.length for s in base.segments)
    for opt in options:
        trial=replace(base,segments=tuple(replace(s,diameter=opt.diameter) for s in base.segments))
        bare=simulate(trial)
        boosted=simulate(with_inlet_booster(trial,bare.required_boost_pa))
        electrical=bare.required_electric_kw
        pipe=(opt.pipe_cost_per_m+opt.installation_cost_per_m)*length
        pump=(economics.pump_fixed_cost+economics.pump_cost_per_kw*bare.required_shaft_kw) if bare.required_boost_pa>0 else 0
        capex=pipe+pump
        energy_kwh=electrical*economics.operating_hours
        annual_energy=energy_kwh*economics.electricity_per_kwh
        maintenance=capex*economics.annual_maintenance_fraction
        discounted_opex=(annual_energy+maintenance)*annuity_factor(economics.discount_rate,economics.years)
        rows.append({"label":opt.label or f"{opt.diameter*1000:.0f} mm ID","diameter":opt.diameter,
                     "unboosted_outlet_pa":bare.outlet_pa,"boost_pa":bare.required_boost_pa,
                     "boosted_min_pa":boosted.min_pa,"boosted_max_pa":boosted.max_pa,
                     "velocity_m_s":max(s.velocity_m_s for s in boosted.segments),"electric_kw":electrical,
                     "energy_kwh_year":energy_kwh,"capex":capex,"annual_energy":annual_energy,
                     "annual_maintenance":maintenance,"discounted_opex":discounted_opex,
                     "life_cycle_cost":capex+discounted_opex,"feasible":boosted.screening_pass,
                     "warnings":list(boosted.warnings)})
    eligible=[r for r in rows if r["feasible"]]
    return {"currency":economics.currency,"rows":rows,"best":min(eligible,key=lambda r:r["life_cycle_cost"]) if eligible else None}
