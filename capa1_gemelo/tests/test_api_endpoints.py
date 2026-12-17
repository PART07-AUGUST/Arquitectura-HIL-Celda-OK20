from fastapi.testclient import TestClient

from src.api.app import create_app
from src.domain.cell_parameters import CellParameters


def test_step_and_health_endpoints_match_specification() -> None:
    params = CellParameters(
        feed_noise_std_m3_h=0.0,
        air_noise_std_nm3_min=0.0,
        sensor_noise_std_mm=0.0,
    )
    app = create_app(parameters=params)
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        step = client.post("/step", json={"dt": 0.5, "mv_valvula": 60.0, "sp_aire": 6.5})
        assert step.status_code == 200
        body = step.json()
        assert body["t_sim"] == 0.5
        assert body["valvula_colas_pct"] == 60.0
        assert body["q_air"] == 6.5
        assert body["active_scenario"] == "normal"
        assert 0.0 <= body["h_espuma_mm"] <= 500.0


def test_scenario_disturbance_and_reset_endpoints() -> None:
    params = CellParameters(
        feed_noise_std_m3_h=0.0,
        air_noise_std_nm3_min=0.0,
        sensor_noise_std_mm=0.0,
    )
    app = create_app(parameters=params)
    with TestClient(app) as client:
        sc = client.post("/api/v1/scenario", json={"scenario": "carga_alta"})
        assert sc.status_code == 200
        assert sc.json()["q_in"] == 185.0
        assert sc.json()["active_scenario"] == "carga_alta"

        sc_down = client.post("/api/v1/scenario", json={"scenario": "descarga_baja"})
        assert sc_down.status_code == 200
        assert sc_down.json()["q_in"] == 110.0

        dist = client.post("/api/v1/disturbance", json={"q_in_m3_h": 168.0})
        assert dist.status_code == 200
        assert dist.json()["q_in"] == 168.0

        reset = client.post("/api/v1/reset")
        assert reset.status_code == 200
        assert reset.json()["t_sim"] == 0.0
        assert reset.json()["h_pulpa"] == 2.28
        assert reset.json()["h_espuma_mm"] == 250.0
        assert reset.json()["active_scenario"] == "normal"
