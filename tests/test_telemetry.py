import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_ingest_single_parameter_telemetry():
    payload = {
        "farm_unit_id": 1,
        "species_id": "rohu",
        "recorded_at": "2026-10-13T12:00:00Z",
        "parameter_id": "dissolved_oxygen",
        "numeric_value": 6.45,
        "unit": "mg/L",
        "source_type": "simulation",
        "is_simulated": True,
        "data_quality": "good",
    }
    response = client.post("/api/v1/telemetry", json=payload)
    assert response.status_code == 201
    res = response.json()
    assert res["success"] is True
    assert len(res["data"]) == 1
    record = res["data"][0]
    assert record["parameter_id"] == "dissolved_oxygen"
    assert record["numeric_value"] == 6.45
    assert record["unit"] == "mg/L"
    assert record["is_simulated"] is True


def test_ingest_batch_telemetry():
    payload = {
        "device_uuid": "esp32-node-aqua-01",
        "farm_unit_id": 1,
        "species_id": "rohu",
        "recorded_at": "2026-10-13T12:05:00Z",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {"parameter_id": "water_temperature", "numeric_value": 28.1, "unit": "°C"},
            {"parameter_id": "ph_level", "numeric_value": 7.6, "unit": "pH"},
        ],
    }
    response = client.post("/api/v1/telemetry", json=payload)
    assert response.status_code == 201
    res = response.json()
    assert len(res["data"]) == 2
    param_ids = [r["parameter_id"] for r in res["data"]]
    assert "water_temperature" in param_ids
    assert "ph_level" in param_ids


def test_reject_uncalibrated_mq135_as_ppm():
    payload = {
        "farm_unit_id": 2,
        "species_id": "broiler_chicken",
        "parameter_id": "mq135_sensor",
        "numeric_value": 340.0,
        "unit": "ppm",  # INVALID: MQ-135 raw cannot be submitted as ppm without calibration
        "source_type": "hardware",
        "is_simulated": False,
    }
    response = client.post("/api/v1/telemetry", json=payload)
    assert response.status_code == 422
    err = response.json()
    assert "mq-135" in str(err).lower() or "validation error" in str(err).lower()


def test_reject_empty_payload():
    response = client.post("/api/v1/telemetry", json={})
    assert response.status_code == 422


from datetime import datetime, timezone


def test_get_latest_telemetry():
    # Insert a known value with current timestamp so it is guaranteed to be newest
    now_ts = datetime.now(timezone.utc).isoformat()
    ingest_payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "recorded_at": now_ts,
        "parameter_id": "substrate_temperature",
        "numeric_value": 21.4,
        "unit": "°C",
        "source_type": "simulation",
        "is_simulated": True,
    }
    client.post("/api/v1/telemetry", json=ingest_payload)

    # Query latest
    response = client.get("/api/v1/telemetry/latest?farm_unit_id=3&species_id=oyster_mushroom")
    assert response.status_code == 200
    res = response.json()
    assert res["success"] is True
    readings = res["data"]["readings"]
    assert len(readings) > 0
    param_ids = [r["parameter_id"] for r in readings]
    assert "substrate_temperature" in param_ids
