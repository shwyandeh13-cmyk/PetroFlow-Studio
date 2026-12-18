"""Immutable SI-domain models. Pressure is gauge Pa unless named absolute."""
from dataclasses import dataclass, field
import math

BAR = 100_000.0
ATM = 101_325.0
G = 9.81
METHODS = ("swamee-jain", "haaland", "colebrook")


def finite(name, value, low=None, high=None, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")
    if low is not None and value < low:
        raise ValueError(f"{name} must be at least {low}.")
    if high is not None and value > high:
        raise ValueError(f"{name} must be at most {high}.")
    if positive and value <= 0:
        raise ValueError(f"{name} must be positive.")


@dataclass(frozen=True)
class Fluid:
    density: float = 850.0
    viscosity: float = 0.01  # Pa s, at reference_temperature_c
    reference_temperature_c: float = 40.0
    viscosity_beta: float = 0.035  # 1/K; illustrative, calibrate to measurements
    heat_capacity: float = 2000.0  # J/(kg K)
    phase_limit_abs_pa: float = 101_325.0  # illustrative screening threshold; actual oil bubble point needed
    name: str = "Crude oil"

    def __post_init__(self):
        for key in ("density", "viscosity", "heat_capacity"):
            finite(key, getattr(self, key), positive=True)
        for key in ("viscosity_beta", "phase_limit_abs_pa"):
            finite(key, getattr(self, key), 0)
        finite("reference_temperature_c", self.reference_temperature_c, -273.14)


@dataclass(frozen=True)
class Segment:
    length: float = 15_000.0
    diameter: float = 0.15  # internal diameter, m
    roughness: float = 45e-6
    elevation_change: float = 30.0
    minor_k: float = 10.0  # lumped at segment exit, based on segment velocity
    ambient_c: float = 20.0
    heat_transfer_u: float = 0.0  # W/(m² K), referenced to inner perimeter
    pump_head_m: float = 0.0  # fixed imposed ideal head at segment inlet
    pump_efficiency: float = 0.75
    name: str = "Main line"

    def __post_init__(self):
        for key in ("length", "diameter", "pump_efficiency"):
            finite(key, getattr(self, key), positive=True)
        finite("pump_efficiency", self.pump_efficiency, high=1)
        for key in ("roughness", "minor_k", "heat_transfer_u", "pump_head_m"):
            finite(key, getattr(self, key), 0)
        if self.roughness >= self.diameter:
            raise ValueError("Roughness must be less than the internal diameter.")
        finite("elevation_change", self.elevation_change)
        finite("ambient_c", self.ambient_c, -273.14)
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Segment name must not be empty.")


@dataclass(frozen=True)
class Case:
    flow: float = 0.02
    inlet_pa: float = 25 * BAR
    required_pa: float = 10 * BAR
    fluid: Fluid = field(default_factory=Fluid)
    segments: tuple[Segment, ...] = field(default_factory=lambda: (Segment(),))
    inlet_temperature_c: float = 40.0
    friction_method: str = "swamee-jain"
    thermal: bool = False
    pump_efficiency: float = 0.75  # additional inlet booster duty
    motor_efficiency: float = 0.95
    min_pressure_pa: float = 0.0  # gauge criterion in addition to phase limit
    max_pressure_pa: float | None = 60 * BAR  # screening ceiling, NOT a material rating
    max_velocity: float = 3.0
    gravity: float = G
    steps_per_segment: int = 20

    def __post_init__(self):
        finite("flow", self.flow, 0)
        for key in ("inlet_pa", "required_pa", "min_pressure_pa"):
            finite(key, getattr(self, key))
            if getattr(self, key) <= -ATM:
                raise ValueError(f"{key} must imply positive absolute pressure.")
        if self.max_pressure_pa is not None:
            finite("max_pressure_pa", self.max_pressure_pa, self.min_pressure_pa)
        for key in ("pump_efficiency", "motor_efficiency"):
            finite(key, getattr(self, key), high=1, positive=True)
        finite("max_velocity", self.max_velocity, positive=True)
        finite("gravity", self.gravity, positive=True)
        finite("inlet_temperature_c", self.inlet_temperature_c, -273.14)
        if self.friction_method not in METHODS:
            raise ValueError(f"Unknown friction method; choose {METHODS}.")
        if not isinstance(self.steps_per_segment, int) or not 1 <= self.steps_per_segment <= 2000:
            raise ValueError("steps_per_segment must be an integer from 1 to 2000.")
        if not 1 <= len(self.segments) <= 100:
            raise ValueError("Provide 1 to 100 ordered segments.")
        if not isinstance(self.thermal, bool):
            raise ValueError("thermal must be boolean.")
        if not isinstance(self.fluid, Fluid) or not all(isinstance(s, Segment) for s in self.segments):
            raise ValueError("Invalid fluid or segment data.")
