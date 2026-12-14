from typing import Any

import httpx

from src.bridge_config import BridgeConfig


class RenderSyncClient:
    """HTTPS client that synchronizes PLC values with Node-RED on Render."""

    def __init__(self, config: BridgeConfig) -> None:
        self._config = config
        self._http = httpx.AsyncClient(timeout=config.http_timeout_seconds)

    async def close(self) -> None:
        await self._http.aclose()

    async def sync_step(self, mv_valvula_pct: float) -> dict[str, Any]:
        payload = {
            "dt": self._config.cycle_seconds,
            "mv_valvula": mv_valvula_pct,
            "plc_endpoint": self._config.plc_opcua_endpoint,
        }
        response = await self._http.post(self._config.nodered_sync_url, json=payload)
        response.raise_for_status()
        return dict(response.json())
