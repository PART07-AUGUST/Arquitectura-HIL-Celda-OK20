import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.disturbance_command import DisturbanceCommand
from src.api.health_response import HealthResponse
from src.api.scenario_command import ScenarioCommand
from src.api.step_command import StepCommand
from src.api.step_response import StepResponse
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

    app = FastAPI(
        title="Capa 1 — Gemelo Digital Celda Outokumpu OK-20",
        description="Planta virtual hidrodinamica HIL para celda de flotacion Rougher OK-20.",
        version="2.1.0",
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
        state = model.get_state()
        return HealthResponse(status="ok", t_sim=state.t_sim)

    @app.post("/step", response_model=StepResponse, tags=["Process"])
    async def advance_step(command: StepCommand | None = None) -> StepResponse:
        resolved = command or StepCommand()
        state = model.step(
            dt_seconds=resolved.dt,
            mv_valvula_pct=resolved.mv_valvula,
            sp_aire=resolved.sp_aire,
        )
        return StepResponse.from_state(state)

    @app.get("/api/v1/state", response_model=StepResponse, tags=["Process"])
    async def get_state() -> StepResponse:
        return StepResponse.from_state(model.get_state())

    @app.post("/api/v1/disturbance", response_model=StepResponse, tags=["Process"])
    async def update_disturbance(command: DisturbanceCommand) -> StepResponse:
        state = model.set_manual_q_in(q_in_m3_h=command.q_in_m3_h)
        return StepResponse.from_state(state)

    @app.post("/api/v1/scenario", response_model=StepResponse, tags=["Scenarios"])
    async def activate_scenario(command: ScenarioCommand) -> StepResponse:
        state = model.set_scenario(command.scenario)
        return StepResponse.from_state(state)

    @app.post("/api/v1/reset", response_model=StepResponse, tags=["Process"])
    async def reset_simulation() -> StepResponse:
        return StepResponse.from_state(model.reset())

    return app


app = create_app()
