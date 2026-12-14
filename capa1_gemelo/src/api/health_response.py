from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response for Render and Docker probes."""

    status: str
    t_sim: float
