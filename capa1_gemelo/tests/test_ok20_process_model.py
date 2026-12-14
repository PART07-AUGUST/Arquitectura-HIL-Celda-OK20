import pytest

from src.domain.cell_parameters import CellParameters
from src.domain.ok20_process_model import Ok20ProcessModel


def test_steady_state_holds_froth_at_250mm() -> None:
    params = CellParameters(sensor_noise_std_mm=0.0)
    model = Ok20ProcessModel(parameters=params)

    for _ in range(200):
        state = model.step(0.05)

    assert state.pulp_height_m == pytest.approx(2.75, abs=1e-3)
    assert state.froth_height_mm == pytest.approx(250.0, abs=0.5)
    assert state.feed_flow_m3_s == pytest.approx(state.discharge_flow_m3_s, abs=1e-4)


def test_opening_dart_valve_lowers_pulp_and_increases_froth_depth() -> None:
    params = CellParameters(sensor_noise_std_mm=0.0)
    model = Ok20ProcessModel(parameters=params)

    model.set_actuators(dart_valve_pct=75.0)
    for _ in range(200):
        state = model.step(0.05)

    assert state.pulp_height_m < 2.75
    assert state.froth_height_mm > 250.0


def test_increasing_feed_flow_raises_pulp_and_reduces_froth_depth() -> None:
    params = CellParameters(sensor_noise_std_mm=0.0)
    model = Ok20ProcessModel(parameters=params)

    model.set_feed_flow(0.11)
    for _ in range(200):
        state = model.step(0.05)

    assert state.pulp_height_m > 2.75
    assert state.froth_height_mm < 250.0


def test_reset_restores_initial_operating_point() -> None:
    params = CellParameters(sensor_noise_std_mm=0.0)
    model = Ok20ProcessModel(parameters=params)

    model.set_actuators(dart_valve_pct=80.0, air_valve_pct=90.0)
    model.set_feed_flow(0.12)
    for _ in range(100):
        model.step(0.05)

    reset_state = model.reset()
    assert reset_state.simulation_time_s == 0.0
    assert reset_state.pulp_height_m == pytest.approx(2.75, abs=1e-4)
    assert reset_state.froth_height_mm == pytest.approx(250.0, abs=0.5)
    assert reset_state.dart_valve_position_pct == 50.0
    assert reset_state.air_valve_position_pct == 50.0
