import math

from src.domain.air_valve_actuator import AirValveActuator
from src.domain.cell_parameters import CellParameters
from src.domain.cell_state import CellState
from src.domain.dart_valve_actuator import DartValveActuator
from src.domain.level_sensor import LevelSensor


class Ok20ProcessModel:
    """Hydrodynamic digital twin of an OK-20 Rougher flotation cell."""

    def __init__(
        self,
        parameters: CellParameters | None = None,
        rng_seed: int | None = None,
    ) -> None:
        self._params = parameters or CellParameters()
        self._dart_valve = DartValveActuator(
            initial_position_pct=self._params.initial_dart_valve_pct,
            time_constant_s=self._params.dart_valve_time_constant_s,
        )
        self._air_valve = AirValveActuator(
            initial_position_pct=self._params.initial_air_valve_pct,
            time_constant_s=self._params.air_valve_time_constant_s,
            nominal_air_flow_m3_min=self._params.nominal_air_flow_m3_min,
        )
        self._sensor = LevelSensor(
            overflow_lip_height_m=self._params.overflow_lip_height_m,
            air_level_gain_m=self._params.air_level_gain_m,
            nominal_air_fraction=self._params.initial_air_valve_pct / 100.0,
            noise_std_mm=self._params.sensor_noise_std_mm,
            rng_seed=rng_seed,
        )
        self._simulation_time_s: float = 0.0
        self._pulp_height_m: float = self._params.initial_pulp_height_m
        self._feed_flow_m3_s: float = self._params.nominal_feed_flow_m3_s
        self._last_froth_height_mm: float = self._sensor.measure_froth_height_mm(
            self._pulp_height_m,
            self._air_valve.opening_fraction,
        )

    @property
    def parameters(self) -> CellParameters:
        return self._params

    def set_actuators(
        self,
        dart_valve_pct: float | None = None,
        air_valve_pct: float | None = None,
    ) -> None:
        if dart_valve_pct is not None:
            self._dart_valve.set_command(dart_valve_pct)
        if air_valve_pct is not None:
            self._air_valve.set_command(air_valve_pct)

    def set_feed_flow(self, feed_flow_m3_s: float) -> None:
        if feed_flow_m3_s < 0.0:
            raise ValueError("feed_flow_m3_s must be non-negative")
        self._feed_flow_m3_s = float(feed_flow_m3_s)

    def step(self, dt_s: float) -> CellState:
        if dt_s <= 0.0:
            raise ValueError("dt_s must be positive")

        self._dart_valve.step(dt_s)
        self._air_valve.step(dt_s)
        self._pulp_height_m = self._integrate_rk4(self._pulp_height_m, dt_s)
        self._simulation_time_s += dt_s
        self._last_froth_height_mm = self._sensor.measure_froth_height_mm(
            self._pulp_height_m,
            self._air_valve.opening_fraction,
        )
        return self.get_state()

    def reset(self) -> CellState:
        self._simulation_time_s = 0.0
        self._pulp_height_m = self._params.initial_pulp_height_m
        self._feed_flow_m3_s = self._params.nominal_feed_flow_m3_s
        self._dart_valve.reset(self._params.initial_dart_valve_pct)
        self._air_valve.reset(self._params.initial_air_valve_pct)
        self._last_froth_height_mm = self._sensor.measure_froth_height_mm(
            self._pulp_height_m,
            self._air_valve.opening_fraction,
        )
        return self.get_state()

    def get_state(self) -> CellState:
        return CellState(
            simulation_time_s=round(self._simulation_time_s, 3),
            pulp_height_m=round(self._pulp_height_m, 4),
            froth_height_mm=round(self._last_froth_height_mm, 2),
            feed_flow_m3_s=round(self._feed_flow_m3_s, 5),
            discharge_flow_m3_s=round(self._compute_discharge_flow(self._pulp_height_m), 5),
            air_flow_m3_min=round(self._air_valve.air_flow_m3_min, 3),
            dart_valve_command_pct=round(self._dart_valve.command_pct, 2),
            dart_valve_position_pct=round(self._dart_valve.position_pct, 2),
            air_valve_command_pct=round(self._air_valve.command_pct, 2),
            air_valve_position_pct=round(self._air_valve.position_pct, 2),
        )

    def _compute_discharge_flow(self, pulp_height_m: float) -> float:
        safe_height = max(0.0, pulp_height_m)
        return (
            self._params.dart_valve_cv
            * self._dart_valve.opening_fraction
            * math.sqrt(safe_height)
        )

    def _dh_dt(self, pulp_height_m: float) -> float:
        q_out = self._compute_discharge_flow(pulp_height_m)
        return (self._feed_flow_m3_s - q_out) / self._params.cross_section_area_m2

    def _integrate_rk4(self, height_m: float, dt_s: float) -> float:
        k1 = self._dh_dt(height_m)
        k2 = self._dh_dt(height_m + 0.5 * dt_s * k1)
        k3 = self._dh_dt(height_m + 0.5 * dt_s * k2)
        k4 = self._dh_dt(height_m + dt_s * k3)
        next_height = height_m + (dt_s / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        return max(0.0, min(self._params.overflow_lip_height_m, next_height))
