import asyncio
import contextlib
import threading

from src.domain.cell_state import CellState
from src.domain.ok20_process_model import Ok20ProcessModel


class SimulationEngine:
    """Runs the OK-20 digital twin continuously in real time with thread-safe access."""

    def __init__(self, model: Ok20ProcessModel) -> None:
        self._model = model
        self._lock = threading.Lock()
        self._task: asyncio.Task[None] | None = None
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        self._running = False
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    def get_state(self) -> CellState:
        with self._lock:
            return self._model.get_state()

    def apply_actuators(
        self,
        dart_valve_pct: float | None = None,
        air_valve_pct: float | None = None,
    ) -> CellState:
        with self._lock:
            self._model.set_actuators(
                dart_valve_pct=dart_valve_pct,
                air_valve_pct=air_valve_pct,
            )
            return self._model.get_state()

    def apply_disturbance(self, feed_flow_m3_s: float) -> CellState:
        with self._lock:
            self._model.set_feed_flow(feed_flow_m3_s)
            return self._model.get_state()

    def reset(self) -> CellState:
        with self._lock:
            return self._model.reset()

    async def _run_loop(self) -> None:
        dt_s = self._model.parameters.simulation_step_s
        while self._running:
            with self._lock:
                self._model.step(dt_s)
            await asyncio.sleep(dt_s)
