import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_get_current_mock_weather():
    response = client.get("/api/v1/weather/current?latitude=16.7107&longitude=81.0952")
    assert response.status_code == 200
    res = response.json()
    assert res["success"] is True
    w = res["data"]
    assert w["source_provider"] == "mock_weather_service"
    assert w["is_mock"] is True
    assert -20.0 <= w["ambient_temperature_c"] <= 55.0
    assert 0.0 <= w["relative_humidity_pct"] <= 100.0
    assert w["precipitation_rate_mm_h"] >= 0.0
    assert "recorded_at" in w
    assert "weather_condition" in w
