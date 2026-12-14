from pydantic import BaseModel, Field


class StepCommand(BaseModel):
    """Input payload for POST /step matching the official OK-20 HIL specification."""

    dt: float = Field(
        default=0.5,
        gt=0.0,
        le=10.0,
        description="Paso de integracion de Euler en segundos (por defecto 0.5 s).",
    )
    mv_valvula: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Variable manipulada (MV) de la valvula dardo LCV-101 en %.",
    )
    sp_aire: float | None = Field(
        default=None,
        ge=0.0,
        le=20.0,
        description="Flujo de aire opcional en Nm3/min. Si es null usa perfil automatico.",
    )
