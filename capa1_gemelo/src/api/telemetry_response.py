from pydantic import BaseModel

from src.domain.cell_state import CellState


class TelemetryResponse(BaseModel):
    """JSON telemetry payload returned by Capa 1 to Node-RED and SCADA."""

    simulation_time_s: float
    pv_altura_espuma_mm: float
    h_pulpa_m: float
    q_in_m3_s: float
    q_out_m3_s: float
    q_air_m3_min: float
    mv_valvula_dardo_cmd_pct: float
    lcv_101_posicion_pct: float
    sp_flujo_aire_cmd_pct: float
    fcv_102_posicion_pct: float

    @classmethod
    def from_state(cls, state: CellState) -> "TelemetryResponse":
        return cls(
            simulation_time_s=state.simulation_time_s,
            pv_altura_espuma_mm=state.froth_height_mm,
            h_pulpa_m=state.pulp_height_m,
            q_in_m3_s=state.feed_flow_m3_s,
            q_out_m3_s=state.discharge_flow_m3_s,
            q_air_m3_min=state.air_flow_m3_min,
            mv_valvula_dardo_cmd_pct=state.dart_valve_command_pct,
            lcv_101_posicion_pct=state.dart_valve_position_pct,
            sp_flujo_aire_cmd_pct=state.air_valve_command_pct,
            fcv_102_posicion_pct=state.air_valve_position_pct,
        )
