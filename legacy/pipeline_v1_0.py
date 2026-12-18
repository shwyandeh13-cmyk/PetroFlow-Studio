import math

# Data from the wellhead-to-processing-unit scenario
Q = 0.02  # flow rate, m^3/s
D = 0.15  # inner diameter, m
rho = 850  # oil density, kg/m^3
mu = 0.01  # viscosity, Pa.s
eps = 0.045e-3  # pipe roughness (commercial steel), m
L = 15_000  # pipe length, m
dz = 30  # elevation gain (processing unit above wellhead), m
K_total = 10  # sum of minor loss coefficients (valves, elbows)
P_in = 25e5  # wellhead pressure, Pa (25 bar)
P_req = 10e5  # required pressure at separator inlet, Pa (10 bar)
g = 9.81  # gravity, m/s^2


def velocity(Q, D):
    A = math.pi * D**2 / 4  # cross-section area of the pipe, m^2
    return Q / A


def reynolds(rho, V, D, mu):
    return rho * V * D / mu


def flow_regime(Re):
    if Re < 2300:
        return "laminar"
    elif Re < 4000:
        return "transitional"
    return "turbulent"


def friction_factor(Re, eps, D):
    """Darcy friction factor: 64/Re if laminar, Swamee-Jain if turbulent."""
    if Re < 2300:
        return 64 / Re
    return 0.25 / (math.log10(eps / (3.7 * D) + 5.74 / Re**0.9)) ** 2


def major_loss(f, L, D, rho, V):
    """Darcy-Weisbach friction pressure drop, Pa."""
    return f * (L / D) * rho * V**2 / 2


def minor_loss(K_total, rho, V):
    """Pressure drop from fittings and valves, Pa."""
    return K_total * rho * V**2 / 2


def elevation_loss(rho, g, dz):
    """Pressure needed to lift the oil dz meters, Pa."""
    return rho * g * dz


V = velocity(Q, D)
Re = reynolds(rho, V, D, mu)
f = friction_factor(Re, eps, D)

dP_major = major_loss(f, L, D, rho, V)
dP_minor = minor_loss(K_total, rho, V)
dP_elev = elevation_loss(rho, g, dz)
dP_total = dP_major + dP_minor + dP_elev
P_out = P_in - dP_total

print(f"V  = {V:.3f} m/s")
print(f"Re = {Re:,.0f}")
print("Flow is:", flow_regime(Re))
print(f"eps/D = {eps / D:.5f}")
print(f"f  = {f:.4f}")

print("\n--- Pressure losses ---")
print(f"Friction (major): {dP_major / 1e5:.2f} bar")
print(f"Fittings (minor): {dP_minor / 1e5:.3f} bar")
print(f"Elevation:        {dP_elev / 1e5:.2f} bar")
print(f"Total:            {dP_total / 1e5:.2f} bar")
print(f"Pressure at separator: {P_out / 1e5:.2f} bar (need {P_req / 1e5:.0f} bar)")

if P_out >= P_req:
    print("Result: wellhead pressure is enough, no pump needed.")
else:
    dP_pump = P_req - P_out
    power_kW = dP_pump * Q / 1000  # hydraulic power
    print(f"Result: pump needed, adding {dP_pump / 1e5:.2f} bar")
    print(f"Hydraulic pump power: {power_kW:.1f} kW")
# --- Step 4: how pressure at the separator changes with flow rate ---
import matplotlib.pyplot as plt

flows = [i / 1000 for i in range(5, 41)]  # 0.005 to 0.040 m^3/s
pressures = []
for q in flows:
    v = velocity(q, D)
    re = reynolds(rho, v, D, mu)
    ff = friction_factor(re, eps, D)
    dp = (
        major_loss(ff, L, D, rho, v)
        + minor_loss(K_total, rho, v)
        + elevation_loss(rho, g, dz)
    )
    pressures.append((P_in - dp) / 1e5)

plt.plot(flows, pressures, label="Pressure at separator")
plt.axhline(P_req / 1e5, color="red", linestyle="--", label="Required (10 bar)")
plt.axvline(Q, color="gray", linestyle=":", label="Design flow")
plt.xlabel("Flow rate Q (m³/s)")
plt.ylabel("Pressure at separator (bar)")
plt.title("Wellhead to separator: is a pump needed?")
plt.legend()
plt.grid(True)
plt.savefig("pressure_vs_flow.png", dpi=150)
plt.show()
