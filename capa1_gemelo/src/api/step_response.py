from pydantic import BaseModel

from src.domain.cell_state import CellState


class StepResponse(BaseModel):
    """JSON state returned by POST /step and GET /api/v1/state."""

    h_pulpa: float
    h_espuma_mm: float
    q_in: float
    q_out: float
    q_concentrado: float
    q_air: float
    valvula_colas_pct: float
    t_sim: float
    active_scenario: str = "normal"

    @classmethod
    def from_state(cls, state: CellState) -> "StepResponse":
        return cls(
            h_pulpa=state.h_pulpa,
            h_espuma_mm=state.h_espuma_mm,
            q_in=state.q_in,
            q_out=state.q_out,
            q_concentrado=state.q_concentrado,
            q_air=state.q_air,
            valvula_colas_pct=state.valvula_colas_pct,
            t_sim=state.t_sim,
            active_scenario=state.active_scenario,
        )
