import pytest

from src.domain.cell_parameters import CellParameters
from src.domain.ok20_process_model import Ok20ProcessModel
from src.domain.scenario_type import ScenarioType


def _deterministic_params() -> CellParameters:
    return CellParameters(
        feed_wave_amplitude_m3_h=0.0,
        feed_noise_std_m3_h=0.0,
        air_wave_amplitude_nm3_min=0.0,
        air_noise_std_nm3_min=0.0,
        sensor_noise_std_mm=0.0,
    )


def test_initial_conditions_match_official_table() -> None:
    model = Ok20ProcessModel(parameters=_deterministic_params())
    state = model.get_state()

    assert state.h_pulpa == 2.28
    assert state.h_espuma_mm == 250.0
    assert state.q_in == 150.0
    assert state.q_air == 6.5
    assert state.valvula_colas_pct == 52.0
    assert state.t_sim == 0.0
    assert state.active_scenario == "normal"


def test_opening_dart_valve_lowers_pulp_and_raises_froth_height() -> None:
    model = Ok20ProcessModel(parameters=_deterministic_params())
    initial = model.step(dt_seconds=0.5, mv_valvula_pct=52.0, sp_aire=6.5)

    for _ in range(40):
        after_open = model.step(dt_seconds=0.5, mv_valvula_pct=85.0, sp_aire=6.5)

    assert after_open.h_pulpa < initial.h_pulpa
    assert after_open.h_espuma_mm > initial.h_espuma_mm


def test_increasing_feed_flow_reduces_froth_depth() -> None:
    model = Ok20ProcessModel(parameters=_deterministic_params())
    model.set_manual_q_in(168.0)

    baseline = model.step(dt_seconds=0.5, mv_valvula_pct=52.0, sp_aire=6.5)
    for _ in range(40):
        later = model.step(dt_seconds=0.5, mv_valvula_pct=52.0, sp_aire=6.5)

    assert later.h_pulpa > baseline.h_pulpa
    assert later.h_espuma_mm < baseline.h_espuma_mm


def test_increasing_air_flow_reduces_froth_via_gas_holdup() -> None:
    model = Ok20ProcessModel(parameters=_deterministic_params())
    low_air = model.step(dt_seconds=0.5, mv_valvula_pct=65.81, sp_aire=4.5)
    model.reset()
    high_air = model.step(dt_seconds=0.5, mv_valvula_pct=65.81, sp_aire=8.5)

    assert high_air.h_espuma_mm < low_air.h_espuma_mm
    assert high_air.q_concentrado > low_air.q_concentrado


def test_pulp_height_is_clamped_to_official_limits() -> None:
    model = Ok20ProcessModel(parameters=_deterministic_params())
    model.set_manual_q_in(210.0)
    for _ in range(600):
        high = model.step(dt_seconds=1.0, mv_valvula_pct=0.0, sp_aire=6.5)
    assert high.h_pulpa == pytest.approx(2.68, abs=1e-4)

    model.set_manual_q_in(90.0)
    for _ in range(600):
        low = model.step(dt_seconds=1.0, mv_valvula_pct=100.0, sp_aire=6.5)
    assert low.h_pulpa == pytest.approx(1.50, abs=1e-4)


def test_load_unload_air_and_frozen_sensor_scenarios() -> None:
    model = Ok20ProcessModel(parameters=_deterministic_params(), rng_seed=42)

    carga = model.set_scenario(ScenarioType.CARGA_ALTA)
    assert carga.q_in == 185.0
    assert carga.active_scenario == "carga_alta"

    descarga = model.set_scenario(ScenarioType.DESCARGA_BAJA)
    assert descarga.q_in == 110.0

    sobrecarga = model.set_scenario(ScenarioType.SOBRECARGA_EXTREMA)
    assert sobrecarga.q_in == 205.0

    aire = model.set_scenario(ScenarioType.ANOMALIA_AIRE)
    assert aire.q_air == 9.8

    model.set_scenario(ScenarioType.ANOMALIA_SENSOR_CONGELADO)
    frozen_first = model.step(dt_seconds=0.5, mv_valvula_pct=90.0)
    frozen_second = model.step(dt_seconds=0.5, mv_valvula_pct=90.0)
    assert frozen_first.h_espuma_mm == frozen_second.h_espuma_mm

    restored = model.set_scenario(ScenarioType.NORMAL)
    assert restored.active_scenario == "normal"
