from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.actuator_command import ActuatorCommand
from src.api.disturbance_command import DisturbanceCommand
from src.api.health_response import HealthResponse
from src.api.telemetry_response import TelemetryResponse
from src.application.simulation_engine import SimulationEngine
from src.domain.cell_parameters import CellParameters
from src.domain.ok20_process_model import Ok20ProcessModel


def create_app(parameters: CellParameters | None = None) -> FastAPI:
    noise_std_env = os.getenv("SENSOR_NOISE_STD_MM")
    resolved_params = parameters
    if resolved_params is None:
        if noise_std_env is not None:
            resolved_params = CellParameters(sensor_noise_std_mm=float(noise_std_env))
        else:
            resolved_params = CellParameters()

    model = Ok20ProcessModel(parameters=resolved_params)
    engine = SimulationEngine(model=model)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        await engine.start()
        try:
            yield
        finally:
            await engine.stop()

    app = FastAPI(
        title="Capa 1 — Gemelo Digital Celda OK-20",
        description="Simulador hidrodinamico HIL para celda de flotacion Rougher OK-20.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def get_health() -> HealthResponse:
        state = engine.get_state()
        return HealthResponse(
            status="ok",
            simulation_running=engine.is_running,
            simulation_time_s=state.simulation_time_s,
        )

    @app.get("/api/v1/state", response_model=TelemetryResponse, tags=["Process"])
    async def get_state() -> TelemetryResponse:
        return TelemetryResponse.from_state(engine.get_state())

    @app.post("/api/v1/actuators", response_model=TelemetryResponse, tags=["Process"])
    async def update_actuators(command: ActuatorCommand) -> TelemetryResponse:
        state = engine.apply_actuators(
            dart_valve_pct=command.mv_valvula_dardo_pct,
            air_valve_pct=command.sp_flujo_aire_pct,
        )
        return TelemetryResponse.from_state(state)

    @app.post("/api/v1/disturbance", response_model=TelemetryResponse, tags=["Process"])
    async def update_disturbance(command: DisturbanceCommand) -> TelemetryResponse:
        state = engine.apply_disturbance(feed_flow_m3_s=command.q_in_m3_s)
        return TelemetryResponse.from_state(state)

    @app.post("/api/v1/reset", response_model=TelemetryResponse, tags=["Process"])
    async def reset_simulation() -> TelemetryResponse:
        return TelemetryResponse.from_state(engine.reset())

    return app


app = create_app()
