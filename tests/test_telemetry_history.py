"""
Tests for Historical Telemetry API Endpoint
GET /api/v1/telemetry/history
"""
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_telemetry_history_basic_retrieval():
    # Ingest a sample reading first to ensure data in buffer/db
    payload = {
        "farm_unit_id": 1,
        "species_id": "tilapia",
        "source_type": "simulation",
        "is_simulated": True,
        "parameter_id": "water_temperature",
        "numeric_value": 28.5,
        "unit": "°C",
    }
    client.post("/api/v1/telemetry", json=payload)

    response = client.get("/api/v1/telemetry/history")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "readings" in data["data"]
    assert "total_count" in data["data"]
    assert data["data"]["total_count"] >= 1


def test_telemetry_history_species_filtering():
    response = client.get("/api/v1/telemetry/history?species_id=tilapia")
    assert response.status_code == 200
    data = response.json()["data"]
    for reading in data["readings"]:
        assert reading["species_id"] == "tilapia"


def test_telemetry_history_parameter_filtering():
    response = client.get("/api/v1/telemetry/history?parameter_id=water_temperature")
    assert response.status_code == 200
    data = response.json()["data"]
    for reading in data["readings"]:
        assert reading["parameter_id"] == "water_temperature"


def test_telemetry_history_pagination():
    response = client.get("/api/v1/telemetry/history?limit=2&offset=0")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["limit"] == 2
    assert len(data["readings"]) <= 2


def test_telemetry_history_invalid_date_range_rejected():
    # start_time later than end_time
    response = client.get(
        "/api/v1/telemetry/history?start_time=2026-12-31T23:59:59&end_time=2026-01-01T00:00:00"
    )
    assert response.status_code == 422
    assert "start_time cannot be greater than end_time" in response.text
