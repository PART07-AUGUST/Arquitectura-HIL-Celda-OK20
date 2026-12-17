from pydantic import BaseModel, Field

from src.domain.scenario_type import ScenarioType


class ScenarioCommand(BaseModel):
    """Command to activate one of the 7 HIL test or anomaly scenarios."""

    scenario: ScenarioType = Field(
        ...,
        description="Escenario HIL a activar (normal, carga_alta, descarga_baja, sobrecarga_extrema, anomalia_aire, anomalia_sensor_ruido, anomalia_sensor_congelado).",
    )
