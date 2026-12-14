from pydantic import BaseModel, Field


class DisturbanceCommand(BaseModel):
    """Manual override for feed flow Q_in (m3/h). Pass null to resume automatic profile."""

    q_in_m3_h: float | None = Field(
        default=None,
        ge=90.0,
        le=210.0,
        description="Caudal de alimentacion Rougher Q_in en m3/h (rango 90-210; null = automatico).",
    )
