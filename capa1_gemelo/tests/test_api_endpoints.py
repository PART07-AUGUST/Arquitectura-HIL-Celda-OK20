from fastapi.testclient import TestClient

from src.api.app import create_app
from src.domain.cell_parameters import CellParameters


def test_health_and_state_endpoints() -> None:
    app = create_app(parameters=CellParameters(sensor_noise_std_mm=0.0))
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert health.json()["simulation_running"] is True

        state = client.get("/api/v1/state")
        assert state.status_code == 200
        payload = state.json()
        assert 240.0 <= payload["pv_altura_espuma_mm"] <= 260.0


def test_actuators_disturbance_and_reset_endpoints() -> None:
    app = create_app(parameters=CellParameters(sensor_noise_std_mm=0.0))
    with TestClient(app) as client:
        act = client.post(
            "/api/v1/actuators",
            json={"mv_valvula_dardo_pct": 65.0, "sp_flujo_aire_pct": 55.0},
        )
        assert act.status_code == 200
        assert act.json()["mv_valvula_dardo_cmd_pct"] == 65.0
        assert act.json()["sp_flujo_aire_cmd_pct"] == 55.0

        dist = client.post("/api/v1/disturbance", json={"q_in_m3_s": 0.095})
        assert dist.status_code == 200
        assert dist.json()["q_in_m3_s"] == 0.095

        reset = client.post("/api/v1/reset")
        assert reset.status_code == 200
        assert reset.json()["q_in_m3_s"] == 0.08
        assert reset.json()["mv_valvula_dardo_cmd_pct"] == 50.0
