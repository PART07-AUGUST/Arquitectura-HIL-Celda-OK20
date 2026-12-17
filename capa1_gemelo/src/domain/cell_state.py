from dataclasses import dataclass


@dataclass(frozen=True)
class CellState:
    """Immutable snapshot of the OK-20 flotation cell state."""

    h_pulpa: float
    h_espuma_mm: float
    q_in: float
    q_out: float
    q_concentrado: float
    q_air: float
    valvula_colas_pct: float
    t_sim: float
    active_scenario: str = "normal"
