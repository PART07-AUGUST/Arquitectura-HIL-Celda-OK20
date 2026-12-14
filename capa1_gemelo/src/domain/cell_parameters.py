from dataclasses import dataclass
import math


@dataclass(frozen=True)
class CellParameters:
    """Physical and operating parameters of an OK-20 Rougher flotation cell."""

    cross_section_area_m2: float = 6.67
    overflow_lip_height_m: float = 3.0
    nominal_feed_flow_m3_s: float = 0.08
    initial_pulp_height_m: float = 2.75
    initial_dart_valve_pct: float = 50.0
    initial_air_valve_pct: float = 50.0
    dart_valve_time_constant_s: float = 2.0
    air_valve_time_constant_s: float = 1.5
    air_level_gain_m: float = 0.10
    nominal_air_flow_m3_min: float = 12.0
    sensor_noise_std_mm: float = 0.5
    simulation_step_s: float = 0.05

    def __post_init__(self) -> None:
        if self.cross_section_area_m2 <= 0.0:
            raise ValueError("cross_section_area_m2 must be positive")
        if self.overflow_lip_height_m <= 0.0:
            raise ValueError("overflow_lip_height_m must be positive")
        if not (0.0 < self.initial_pulp_height_m <= self.overflow_lip_height_m):
            raise ValueError("initial_pulp_height_m must be within (0, overflow_lip_height_m]")
        if self.nominal_feed_flow_m3_s < 0.0:
            raise ValueError("nominal_feed_flow_m3_s must be non-negative")
        if self.simulation_step_s <= 0.0:
            raise ValueError("simulation_step_s must be positive")

    @property
    def dart_valve_cv(self) -> float:
        """Discharge coefficient calibrated for steady state at nominal operating point."""
        initial_opening = self.initial_dart_valve_pct / 100.0
        if initial_opening <= 0.0:
            return 0.1
        return self.nominal_feed_flow_m3_s / (
            initial_opening * math.sqrt(self.initial_pulp_height_m)
        )
