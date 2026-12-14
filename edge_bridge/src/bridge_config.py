from dataclasses import dataclass
import os


@dataclass(frozen=True)
class BridgeConfig:
    """Configuration for connecting the physical S7-1200 PLC to Node-RED on Render."""

    plc_opcua_endpoint: str
    nodered_sync_url: str
    node_id_mv: str
    node_id_pv: str
    node_id_qin: str
    node_id_qair: str
    cycle_seconds: float = 0.5
    http_timeout_seconds: float = 5.0

    @classmethod
    def from_env(cls) -> "BridgeConfig":
        return cls(
            plc_opcua_endpoint=os.getenv(
                "PLC_OPCUA_ENDPOINT",
                "opc.tcp://192.168.50.10:4840",
            ),
            nodered_sync_url=os.getenv(
                "NODERED_SYNC_URL",
                "https://capa2-nodered-ok20.onrender.com/api/plc/sync",
            ),
            node_id_mv=os.getenv(
                "NODE_ID_MV",
                'ns=3;s="DB_Flotacion_OK20"."MV_Valvula_Dardo"',
            ),
            node_id_pv=os.getenv(
                "NODE_ID_PV",
                'ns=3;s="DB_Flotacion_OK20"."PV_Altura_Espuma"',
            ),
            node_id_qin=os.getenv(
                "NODE_ID_QIN",
                'ns=3;s="DB_Flotacion_OK20"."Perturbacion_Qin"',
            ),
            node_id_qair=os.getenv(
                "NODE_ID_QAIR",
                'ns=3;s="DB_Flotacion_OK20"."Flujo_Aire_Qair"',
            ),
            cycle_seconds=float(os.getenv("CYCLE_SECONDS", "0.5")),
            http_timeout_seconds=float(os.getenv("HTTP_TIMEOUT_SECONDS", "5.0")),
        )
