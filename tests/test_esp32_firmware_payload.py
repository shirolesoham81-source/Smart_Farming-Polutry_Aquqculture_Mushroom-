"""
Automated Integration & Contract Tests for ESP32 Firmware Telemetry Payloads
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Covers Phase 11A.3 requirements:
- Valid batch payloads (Mushroom Unit 3 and Poultry Unit 2)
- Single-parameter vs batch telemetry ingestion modes
- Missing optional readings (DHT11 temperature or humidity NaN failure modes)
- DS18B20 probe omission safety (never injects fake 0.0 °C values)
- Soil moisture uncalibrated relative index mapping compatibility
- MQ-135 gas sensor index vs uncalibrated ppm rejection
- Ingestion API-Key authentication (valid header, invalid header 401, missing header when required 401)
- Physical boundaries & invalid unit validation
- Database error & in-memory ring-buffer resilience (disconnected DB and operational exceptions)
"""
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from backend.main import app
from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.schemas.telemetry import TelemetryIngestPayload

client = TestClient(app)


# ==============================================================================
# 1. Valid Telemetry Batch Ingestion Tests
# ==============================================================================

def test_esp32_firmware_full_batch_payload():
    """Verify that a full batch telemetry payload matching the ESP32 firmware is accepted."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "device_uuid": "esp32-node-mushroom-01",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {
                "parameter_id": "indoor_temperature",
                "numeric_value": 23.40,
                "unit": "°C",
                "data_quality": "good",
            },
            {
                "parameter_id": "relative_humidity",
                "numeric_value": 87.20,
                "unit": "%",
                "data_quality": "good",
            },
            {
                "parameter_id": "substrate_moisture_index",
                "numeric_value": 68.50,
                "unit": "index",
                "data_quality": "good",
            },
            {
                "parameter_id": "air_quality_index",
                "numeric_value": 115.00,
                "unit": "index",
                "data_quality": "good",
            },
        ],
    }

    # Direct Pydantic validation
    validated = TelemetryIngestPayload.model_validate(payload)
    assert validated.farm_unit_id == 3
    assert validated.species_id == "oyster_mushroom"
    assert validated.source_type.value == "hardware"
    assert validated.is_simulated is False
    assert len(validated.readings) == 4

    # Post to live FastAPI endpoint
    response = client.post("/api/v1/telemetry", json=payload)
    assert response.status_code == 201
    res = response.json()
    assert res["success"] is True
    assert len(res["data"]) == 4

    param_ids = [r["parameter_id"] for r in res["data"]]
    assert "indoor_temperature" in param_ids
    assert "relative_humidity" in param_ids
    assert "substrate_moisture_index" in param_ids
    assert "air_quality_index" in param_ids


def test_esp32_firmware_poultry_shed_payload():
    """Verify ESP32 payload configured for Poultry Shed (Broiler Chicken, Unit 2)."""
    payload = {
        "farm_unit_id": 2,
        "species_id": "broiler_chicken",
        "device_uuid": "esp32-node-poultry-01",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {
                "parameter_id": "indoor_temperature",
                "numeric_value": 24.80,
                "unit": "°C",
                "data_quality": "good",
            },
            {
                "parameter_id": "relative_humidity",
                "numeric_value": 62.50,
                "unit": "%",
                "data_quality": "good",
            },
            {
                "parameter_id": "air_quality_index",
                "numeric_value": 142.00,
                "unit": "index",
                "data_quality": "good",
            },
        ],
    }

    response = client.post("/api/v1/telemetry", json=payload)
    assert response.status_code == 201
    res = response.json()
    assert res["success"] is True
    assert len(res["data"]) == 3


def test_esp32_firmware_single_parameter_mode():
    """Verify that submitting a single physical parameter without the batch array works."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "device_uuid": "esp32-node-mushroom-01",
        "source_type": "hardware",
        "is_simulated": False,
        "parameter_id": "indoor_temperature",
        "numeric_value": 22.8,
        "unit": "°C",
        "data_quality": "good",
    }
    response = client.post("/api/v1/telemetry", json=payload)
    assert response.status_code == 201
    res = response.json()
    assert res["success"] is True
    assert len(res["data"]) == 1
    assert res["data"][0]["parameter_id"] == "indoor_temperature"


# ==============================================================================
# 2. Missing Readings & Unavailable Sensor Omission Tests
# ==============================================================================

def test_esp32_firmware_partial_batch_on_dht11_failure():
    """Verify that when DHT11 read fails (NaN), the partial payload is accepted without crashing."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "device_uuid": "esp32-node-mushroom-01",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {
                "parameter_id": "substrate_moisture_index",
                "numeric_value": 64.20,
                "unit": "index",
                "data_quality": "good",
            },
            {
                "parameter_id": "air_quality_index",
                "numeric_value": 118.00,
                "unit": "index",
                "data_quality": "good",
            },
        ],
    }

    response = client.post("/api/v1/telemetry", json=payload)
    assert response.status_code == 201
    res = response.json()
    assert res["success"] is True
    assert len(res["data"]) == 2


def test_esp32_firmware_dht11_temp_only():
    """Verify that if DHT11 temperature succeeds but humidity fails, only temp is ingested."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {"parameter_id": "indoor_temperature", "numeric_value": 21.5, "unit": "°C"}
        ],
    }
    res = client.post("/api/v1/telemetry", json=payload)
    assert res.status_code == 201
    assert len(res.json()["data"]) == 1
    assert res.json()["data"][0]["parameter_id"] == "indoor_temperature"


def test_esp32_firmware_omits_ds18b20_without_error():
    """Verify that omitting DS18B20 from the readings array does not disrupt backend processing."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "device_uuid": "esp32-node-mushroom-01",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {
                "parameter_id": "indoor_temperature",
                "numeric_value": 22.1,
                "unit": "°C",
            }
        ],
    }
    res = client.post("/api/v1/telemetry", json=payload)
    assert res.status_code == 201
    param_ids = [r["parameter_id"] for r in res.json()["data"]]
    assert "water_temperature" not in param_ids
    assert "substrate_temperature" not in param_ids


# ==============================================================================
# 3. Parameter Mapping & Physical Unit Validation Tests
# ==============================================================================

def test_esp32_firmware_soil_moisture_unit_compatibility():
    """Verify that both unit='index' and unit='%' are accepted for substrate_moisture_index."""
    for unit_choice in ["index", "%"]:
        payload = {
            "farm_unit_id": 3,
            "species_id": "oyster_mushroom",
            "source_type": "hardware",
            "is_simulated": False,
            "readings": [
                {
                    "parameter_id": "substrate_moisture_index",
                    "numeric_value": 70.00,
                    "unit": unit_choice,
                    "data_quality": "good",
                }
            ],
        }
        res = client.post("/api/v1/telemetry", json=payload)
        assert res.status_code == 201, f"Failed for unit '{unit_choice}'"


def test_esp32_firmware_mq135_ppm_rejection():
    """Verify that attempting to report MQ-135 as ppm without calibration is rejected."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {
                "parameter_id": "mq135_air_quality",
                "numeric_value": 25.0,
                "unit": "ppm",  # Disallowed for MQ-135
                "data_quality": "good",
            }
        ],
    }
    res = client.post("/api/v1/telemetry", json=payload)
    assert res.status_code == 422


def test_esp32_firmware_relative_humidity_bounds():
    """Verify relative humidity is constrained between 0% and 100%."""
    # Test > 100%
    payload_high = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {"parameter_id": "relative_humidity", "numeric_value": 105.0, "unit": "%"}
        ],
    }
    res_high = client.post("/api/v1/telemetry", json=payload_high)
    assert res_high.status_code == 422

    # Test < 0%
    payload_low = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {"parameter_id": "relative_humidity", "numeric_value": -5.0, "unit": "%"}
        ],
    }
    res_low = client.post("/api/v1/telemetry", json=payload_low)
    assert res_low.status_code == 422


def test_esp32_firmware_empty_unit_rejected():
    """Verify empty or blank unit string is rejected with HTTP 422."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {"parameter_id": "indoor_temperature", "numeric_value": 24.0, "unit": "   "}
        ],
    }
    res = client.post("/api/v1/telemetry", json=payload)
    assert res.status_code == 422


def test_esp32_firmware_empty_readings_batch_rejected():
    """Verify empty batch list is rejected with HTTP 422."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [],
    }
    res = client.post("/api/v1/telemetry", json=payload)
    assert res.status_code == 422


# ==============================================================================
# 4. Ingestion Authentication (X-API-Key) Integration Tests
# ==============================================================================

def test_esp32_firmware_api_key_valid_header():
    """Submitting telemetry with a matching X-API-Key header succeeds."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "device_uuid": "esp32-node-mushroom-01",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {"parameter_id": "indoor_temperature", "numeric_value": 23.0, "unit": "°C"}
        ],
    }
    res = client.post(
        "/api/v1/telemetry",
        json=payload,
        headers={"X-API-Key": settings.IOT_INGEST_API_KEY},
    )
    assert res.status_code == 201
    assert res.json()["success"] is True


def test_esp32_firmware_api_key_invalid_header_rejected():
    """Submitting telemetry with an invalid X-API-Key header returns HTTP 401 Unauthorized."""
    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {"parameter_id": "indoor_temperature", "numeric_value": 23.0, "unit": "°C"}
        ],
    }
    res = client.post(
        "/api/v1/telemetry",
        json=payload,
        headers={"X-API-Key": "incorrect-secret-key-12345"},
    )
    assert res.status_code == 401
    assert "Invalid IoT Ingestion API Key" in res.json()["detail"]


def test_esp32_firmware_api_key_required_mode_missing_header_rejected():
    """When REQUIRE_INGEST_AUTH=True, omitting X-API-Key must return HTTP 401."""
    with patch.object(settings, "REQUIRE_INGEST_AUTH", True):
        payload = {
            "farm_unit_id": 3,
            "species_id": "oyster_mushroom",
            "source_type": "hardware",
            "is_simulated": False,
            "readings": [
                {"parameter_id": "indoor_temperature", "numeric_value": 23.0, "unit": "°C"}
            ],
        }
        res = client.post("/api/v1/telemetry", json=payload)
        assert res.status_code == 401
        assert "Missing X-API-Key header" in res.json()["detail"]


# ==============================================================================
# 5. Database Resilience & Memory Fallback Tests
# ==============================================================================

def test_esp32_firmware_db_unavailable_memory_fallback():
    """When MySQL is disconnected (db is None), telemetry gracefully falls back to memory deque."""
    app.dependency_overrides[get_db] = lambda: None
    try:
        payload = {
            "farm_unit_id": 3,
            "species_id": "oyster_mushroom",
            "source_type": "hardware",
            "is_simulated": False,
            "readings": [
                {"parameter_id": "indoor_temperature", "numeric_value": 22.5, "unit": "°C"},
                {"parameter_id": "air_quality_index", "numeric_value": 110.0, "unit": "index"},
            ],
        }
        res = client.post("/api/v1/telemetry", json=payload)
        assert res.status_code == 201
        assert res.json()["success"] is True
        assert len(res.json()["data"]) == 2
    finally:
        app.dependency_overrides.clear()


def test_esp32_firmware_db_operational_error_graceful_recovery():
    """When a database operational error occurs during flush, repository rolls back and recovers."""
    mock_db = MagicMock()
    mock_db.flush.side_effect = Exception("OperationalError: Lost connection to MySQL server")

    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        payload = {
            "farm_unit_id": 3,
            "species_id": "oyster_mushroom",
            "source_type": "hardware",
            "is_simulated": False,
            "readings": [
                {"parameter_id": "substrate_moisture_index", "numeric_value": 65.0, "unit": "index"}
            ],
        }
        res = client.post("/api/v1/telemetry", json=payload)
        assert res.status_code == 201
        assert res.json()["success"] is True
        assert mock_db.rollback.called
    finally:
        app.dependency_overrides.clear()
