import pytest

from src.domain.air_valve_actuator import AirValveActuator
from src.domain.dart_valve_actuator import DartValveActuator
from src.domain.level_sensor import LevelSensor


def test_dart_valve_clamps_commands_to_valid_range() -> None:
    valve = DartValveActuator(initial_position_pct=50.0, time_constant_s=0.0)

    valve.set_command(150.0)
    assert valve.step(0.1) == 100.0

    valve.set_command(-25.0)
    assert valve.step(0.1) == 0.0


def test_air_valve_converts_opening_to_air_flow() -> None:
    valve = AirValveActuator(
        initial_position_pct=50.0,
        time_constant_s=0.0,
        nominal_air_flow_m3_min=12.0,
    )
    assert valve.air_flow_m3_min == pytest.approx(6.0, abs=1e-4)

    valve.set_command(100.0)
    valve.step(0.1)
    assert valve.air_flow_m3_min == pytest.approx(12.0, abs=1e-4)


def test_level_sensor_reflects_gas_holdup_offset() -> None:
    sensor = LevelSensor(
        overflow_lip_height_m=3.0,
        air_level_gain_m=0.10,
        nominal_air_fraction=0.50,
        noise_std_mm=0.0,
    )
    nominal_froth = sensor.measure_froth_height_mm(pulp_height_m=2.75, air_opening_fraction=0.50)
    higher_air_froth = sensor.measure_froth_height_mm(pulp_height_m=2.75, air_opening_fraction=1.0)

    assert nominal_froth == pytest.approx(250.0, abs=1e-3)
    assert higher_air_froth == pytest.approx(200.0, abs=1e-3)
