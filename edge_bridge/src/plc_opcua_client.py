from asyncua import Client, ua

from src.bridge_config import BridgeConfig


class PlcOpcUaClient:
    """OPC UA client for reading MV and writing PV, Q_in, Q_air on Siemens S7-1200."""

    def __init__(self, config: BridgeConfig) -> None:
        self._config = config
        self._client: Client | None = None

    async def connect(self) -> None:
        self._client = Client(url=self._config.plc_opcua_endpoint)
        await self._client.connect()

    async def disconnect(self) -> None:
        if self._client is not None:
            try:
                await self._client.disconnect()
            finally:
                self._client = None

    async def read_mv_valvula(self) -> float:
        if self._client is None:
            raise RuntimeError("OPC UA client is not connected")
        node = self._client.get_node(self._config.node_id_mv)
        value = await node.read_value()
        return float(value)

    async def write_process_variables(
        self,
        pv_altura_espuma_mm: float,
        perturbacion_qin_m3_h: float,
        flujo_aire_qair_nm3_min: float,
    ) -> None:
        if self._client is None:
            raise RuntimeError("OPC UA client is not connected")

        pv_node = self._client.get_node(self._config.node_id_pv)
        qin_node = self._client.get_node(self._config.node_id_qin)
        qair_node = self._client.get_node(self._config.node_id_qair)

        await pv_node.write_attribute(
            ua.AttributeIds.Value,
            ua.DataValue(ua.Variant(float(pv_altura_espuma_mm), ua.VariantType.Float)),
        )
        await qin_node.write_attribute(
            ua.AttributeIds.Value,
            ua.DataValue(ua.Variant(float(perturbacion_qin_m3_h), ua.VariantType.Float)),
        )
        await qair_node.write_attribute(
            ua.AttributeIds.Value,
            ua.DataValue(ua.Variant(float(flujo_aire_qair_nm3_min), ua.VariantType.Float)),
        )
