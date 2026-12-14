from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response for Render and Docker probes."""

    status: str
    simulation_running: bool
    simulation_time_s: float
