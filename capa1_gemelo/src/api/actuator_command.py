from pydantic import BaseModel, Field


class ActuatorCommand(BaseModel):
    """Actuator commands sent from the PLC via Node-RED."""

    mv_valvula_dardo_pct: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Apertura comandada de la valvula dardo LCV-101 (%).",
    )
    sp_flujo_aire_pct: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Consigna de apertura de la valvula de aire FCV-102 (%).",
    )
