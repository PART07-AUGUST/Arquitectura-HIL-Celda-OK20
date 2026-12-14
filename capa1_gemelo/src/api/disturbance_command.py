from pydantic import BaseModel, Field


class DisturbanceCommand(BaseModel):
    """Feed flow disturbance command (Q_in) for the Rougher cell."""

    q_in_m3_s: float = Field(
        ...,
        ge=0.0,
        le=0.30,
        description="Caudal de alimentacion Rougher Q_in en m3/s (nominal: 0.08).",
    )
