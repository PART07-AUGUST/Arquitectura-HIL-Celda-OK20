from enum import Enum


class ScenarioType(str, Enum):
    """Supported HIL test and anomaly scenarios for the OK-20 digital twin."""

    NORMAL = "normal"
    CARGA_ALTA = "carga_alta"
    DESCARGA_BAJA = "descarga_baja"
    SOBRECARGA_EXTREMA = "sobrecarga_extrema"
    ANOMALIA_AIRE = "anomalia_aire"
    ANOMALIA_SENSOR_RUIDO = "anomalia_sensor_ruido"
    ANOMALIA_SENSOR_CONGELADO = "anomalia_sensor_congelado"
