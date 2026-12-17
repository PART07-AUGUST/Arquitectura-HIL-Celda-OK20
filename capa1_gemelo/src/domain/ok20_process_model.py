import math
import threading

from src.domain.cell_parameters import CellParameters
from src.domain.cell_state import CellState
from src.domain.disturbance_generator import DisturbanceGenerator
from src.domain.level_sensor import LevelSensor
from src.domain.scenario_type import ScenarioType


class Ok20ProcessModel:
    """Euler-integrated hydrodynamic digital twin of the Outokumpu OK-20 cell."""

    def __init__(
        self,
        parameters: CellParameters | None = None,
        rng_seed: int | None = None,
    ) -> None:
        self._params = parameters or CellParameters()
        self._disturbance = DisturbanceGenerator(parameters=self._params, rng_seed=rng_seed)
        self._sensor = LevelSensor(parameters=self._params, rng_seed=rng_seed)
        self._lock = threading.Lock()
        self._active_scenario: ScenarioType = ScenarioType.NORMAL
        self._state = self._build_initial_state()

    @property
    def parameters(self) -> CellParameters:
        return self._params

    def get_state(self) -> CellState:
        with self._lock:
            return self._state

    def set_manual_q_in(self, q_in_m3_h: float | None) -> CellState:
        with self._lock:
            self._disturbance.set_manual_q_in(q_in_m3_h)
            if q_in_m3_h is not None:
                clamped = self._disturbance.manual_q_in_m3_h
                self._state = CellState(
                    h_pulpa=self._state.h_pulpa,
                    h_espuma_mm=self._state.h_espuma_mm,
                    q_in=round(clamped if clamped is not None else self._state.q_in, 2),
                    q_out=self._state.q_out,
                    q_concentrado=self._state.q_concentrado,
                    q_air=self._state.q_air,
                    valvula_colas_pct=self._state.valvula_colas_pct,
                    t_sim=self._state.t_sim,
                    active_scenario=self._active_scenario.value,
                )
            return self._state

    def set_scenario(self, scenario: ScenarioType) -> CellState:
        with self._lock:
            self._active_scenario = scenario
            self._disturbance.set_manual_q_in(None)
            self._disturbance.set_manual_q_air(None)
            self._sensor.reset_faults()

            if scenario == ScenarioType.CARGA_ALTA:
                self._disturbance.set_manual_q_in(185.0)
            elif scenario == ScenarioType.DESCARGA_BAJA:
                self._disturbance.set_manual_q_in(110.0)
            elif scenario == ScenarioType.SOBRECARGA_EXTREMA:
                self._disturbance.set_manual_q_in(205.0)
            elif scenario == ScenarioType.ANOMALIA_AIRE:
                self._disturbance.set_manual_q_air(9.8)
            elif scenario == ScenarioType.ANOMALIA_SENSOR_RUIDO:
                self._sensor.set_noise_override(25.0)
            elif scenario == ScenarioType.ANOMALIA_SENSOR_CONGELADO:
                self._sensor.set_frozen(self._state.h_espuma_mm)

            self._state = CellState(
                h_pulpa=self._state.h_pulpa,
                h_espuma_mm=self._state.h_espuma_mm,
                q_in=(
                    round(self._disturbance.manual_q_in_m3_h, 2)
                    if self._disturbance.manual_q_in_m3_h is not None
                    else self._state.q_in
                ),
                q_out=self._state.q_out,
                q_concentrado=self._state.q_concentrado,
                q_air=(
                    round(self._disturbance.manual_q_air_nm3_min, 2)
                    if self._disturbance.manual_q_air_nm3_min is not None
                    else self._state.q_air
                ),
                valvula_colas_pct=self._state.valvula_colas_pct,
                t_sim=self._state.t_sim,
                active_scenario=self._active_scenario.value,
            )
            return self._state

    def step(
        self,
        dt_seconds: float | None = None,
        mv_valvula_pct: float | None = None,
        sp_aire: float | None = None,
    ) -> CellState:
        dt_s = self._params.default_dt_s if dt_seconds is None else float(dt_seconds)
        if dt_s <= 0.0:
            raise ValueError("dt_seconds must be positive")

        with self._lock:
            dt_hours = dt_s / 3600.0
            next_t_sim = self._state.t_sim + dt_s

            q_in = self._disturbance.sample_feed_flow_m3_h(next_t_sim)
            q_air = self._disturbance.sample_air_flow_nm3_min(next_t_sim, sp_aire=sp_aire)

            valve_cmd = (
                self._state.valvula_colas_pct
                if mv_valvula_pct is None
                else float(mv_valvula_pct)
            )
            u_v = max(0.0, min(100.0, valve_cmd)) / 100.0

            h_current = self._state.h_pulpa
            q_out = (
                self._params.valve_kv_m3_h
                * u_v
                * math.sqrt(max(0.1, h_current / self._params.reference_pulp_height_m))
            )
            q_concentrado = self._params.nominal_concentrate_flow_m3_h * (
                q_air / self._params.nominal_air_flow_nm3_min
            )
            dh_dt = (q_in - q_out - q_concentrado) / self._params.cross_section_area_m2
            h_next = max(
                self._params.min_pulp_height_m,
                min(self._params.max_pulp_height_m, h_current + dh_dt * dt_hours),
            )
            h_espuma_mm = self._sensor.measure_froth_height_mm(h_next, q_air)

            self._state = CellState(
                h_pulpa=round(h_next, 4),
                h_espuma_mm=round(h_espuma_mm, 2),
                q_in=round(q_in, 2),
                q_out=round(q_out, 2),
                q_concentrado=round(q_concentrado, 2),
                q_air=round(q_air, 2),
                valvula_colas_pct=round(u_v * 100.0, 2),
                t_sim=round(next_t_sim, 3),
                active_scenario=self._active_scenario.value,
            )
            return self._state

    def reset(self) -> CellState:
        with self._lock:
            self._active_scenario = ScenarioType.NORMAL
            self._disturbance.set_manual_q_in(None)
            self._disturbance.set_manual_q_air(None)
            self._sensor.reset_faults()
            self._state = self._build_initial_state()
            return self._state

    def _build_initial_state(self) -> CellState:
        initial_u_v = self._params.initial_dart_valve_pct / 100.0
        initial_q_out = self._params.valve_kv_m3_h * initial_u_v
        return CellState(
            h_pulpa=self._params.initial_pulp_height_m,
            h_espuma_mm=self._params.initial_froth_height_mm,
            q_in=self._params.nominal_feed_flow_m3_h,
            q_out=round(initial_q_out, 2),
            q_concentrado=self._params.nominal_concentrate_flow_m3_h,
            q_air=self._params.nominal_air_flow_nm3_min,
            valvula_colas_pct=self._params.initial_dart_valve_pct,
            t_sim=0.0,
            active_scenario=self._active_scenario.value,
        )
