"""Screening-level oil property and steady heat-transfer helpers."""
import math
from .models import finite


def specific_gravity_from_api(api):
    finite("API gravity", api, -131.499)
    return 141.5 / (api + 131.5)


def density_from_api(api, reference_water_density=999.016):
    """Approximate reference density at 60°F from API gravity, not live PVT."""
    finite("water density", reference_water_density, positive=True)
    return specific_gravity_from_api(api) * reference_water_density


def viscosity_at_temperature(mu_ref, beta, temperature_c, reference_c):
    """User-calibrated exponential approximation; not a universal oil correlation."""
    finite("reference viscosity", mu_ref, positive=True)
    finite("viscosity beta", beta, 0)
    finite("temperature", temperature_c, -273.14)
    finite("reference temperature", reference_c, -273.14)
    exponent = beta * (reference_c - temperature_c)
    if abs(exponent) > 100:
        raise ValueError("Temperature-viscosity relation outside numerical screening range.")
    return mu_ref * math.exp(exponent)


def oil_pvt_estimate(rho_ref, pressure_abs_pa, ref_pressure_abs_pa, compressibility_pa_inv,
                     temperature_c, reference_c, expansion_k_inv):
    """Simple constant-compressibility / thermal-expansion property estimate.

    Stand-alone sensitivity only; not a black-oil or flash model.
    """
    for lab, value in (("reference density", rho_ref), ("absolute pressure", pressure_abs_pa),
                       ("reference absolute pressure", ref_pressure_abs_pa)):
        finite(lab, value, positive=True)
    finite("compressibility", compressibility_pa_inv, 0)
    finite("thermal expansion", expansion_k_inv, 0)
    finite("temperature", temperature_c, -273.14)
    finite("reference temperature", reference_c, -273.14)
    exponent = compressibility_pa_inv * (pressure_abs_pa - ref_pressure_abs_pa) - expansion_k_inv * (temperature_c - reference_c)
    if abs(exponent) > 1:
        raise ValueError("Property estimate is outside the simple model's screening range.")
    return rho_ref * math.exp(exponent)


def temperature_at_distance(t_in, t_ambient, u, diameter, mass_flow, cp, length):
    """Plug-flow energy balance with constant U, ambient and cp; no friction heating."""
    for name,value in (("U",u),("length",length)):
        finite(name,value,0)
    for name,value in (("diameter",diameter),("mass flow",mass_flow),("cp",cp)):
        finite(name,value,positive=True)
    finite("inlet temperature",t_in,-273.14)
    finite("ambient temperature",t_ambient,-273.14)
    return t_ambient + (t_in - t_ambient) * math.exp(-u * math.pi * diameter * length / (mass_flow * cp))
