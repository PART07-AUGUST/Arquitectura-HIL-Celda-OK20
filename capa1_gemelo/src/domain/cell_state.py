from dataclasses import dataclass


@dataclass(frozen=True)
class CellState:
    """Immutable snapshot of the OK-20 flotation cell state."""

    simulation_time_s: float
    pulp_height_m: float
    froth_height_mm: float
    feed_flow_m3_s: float
    discharge_flow_m3_s: float
    air_flow_m3_min: float
    dart_valve_command_pct: float
    dart_valve_position_pct: float
    air_valve_command_pct: float
    air_valve_position_pct: float
