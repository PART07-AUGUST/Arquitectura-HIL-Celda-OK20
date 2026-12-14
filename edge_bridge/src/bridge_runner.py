import asyncio
import logging

from src.bridge_config import BridgeConfig
from src.plc_opcua_client import PlcOpcUaClient
from src.render_sync_client import RenderSyncClient

logger = logging.getLogger(__name__)


class BridgeRunner:
    """Runs the 0.5 s HIL loop between the physical S7-1200 PLC and Render Node-RED."""

    def __init__(self, config: BridgeConfig) -> None:
        self._config = config
        self._plc = PlcOpcUaClient(config)
        self._render = RenderSyncClient(config)

    async def run_forever(self) -> None:
        logger.info("Iniciando Edge Bridge HIL OK-20")
        logger.info("PLC OPC UA : %s", self._config.plc_opcua_endpoint)
        logger.info("Render Sync: %s", self._config.nodered_sync_url)

        try:
            while True:
                try:
                    await self._plc.connect()
                    logger.info("Conectado al PLC S7-1200 por OPC UA.")
                    await self._run_connected_loop()
                except Exception as exc:
                    logger.warning("Enlace interrumpido (%s). Reintentando en 2 s...", exc)
                    await self._plc.disconnect()
                    await asyncio.sleep(2.0)
        finally:
            await self._plc.disconnect()
            await self._render.close()

    async def _run_connected_loop(self) -> None:
        while True:
            mv_valvula = await self._plc.read_mv_valvula()
            twin_data = await self._render.sync_step(mv_valvula_pct=mv_valvula)

            pv_mm = float(twin_data["h_espuma_mm"])
            q_in = float(twin_data["q_in"])
            q_air = float(twin_data["q_air"])

            await self._plc.write_process_variables(
                pv_altura_espuma_mm=pv_mm,
                perturbacion_qin_m3_h=q_in,
                flujo_aire_qair_nm3_min=q_air,
            )
            logger.info(
                "HIL OK | MV=%.2f%% -> PV=%.2f mm | Q_in=%.1f m3/h | Q_air=%.2f Nm3/min",
                mv_valvula,
                pv_mm,
                q_in,
                q_air,
            )
            await asyncio.sleep(self._config.cycle_seconds)
