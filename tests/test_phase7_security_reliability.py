"""
Phase 7 Security, Reliability, and Deployment Readiness Regression Tests
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Covers:
- Security Response Headers (OWASP)
- Ingestion Authentication (X-API-Key validation and enforcement)
- Telemetry Physical Bounds Validation (pH, DO, RH, non-negativity, NaN/inf bounds)
- Telemetry Ingestion Idempotency (prevent duplicate rows on retry)
- Weather Cache Stale-Data and Age Indicators
- Global Unhandled Exception Sanitization (no traceback or credential leak)
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from unittest.mock import patch

from backend.main import app
from backend.app.core.config import settings
from backend.app.core.database import get_db

client = TestClient(app)


def test_security_response_headers():
    """Verify OWASP-recommended security headers are present on all HTTP responses."""
    response = client.get("/api")
    assert response.status_code == 200
    headers = response.headers
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert headers.get("X-XSS-Protection") == "1; mode=block"
    assert headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"


def test_ingestion_auth_valid_api_key():
    """Submitting telemetry with a valid X-API-Key succeeds."""
    payload = {
        "farm_unit_id": 1,
        "species_id": "rohu",
        "parameter_id": "water_temperature",
        "numeric_value": 28.5,
        "unit": "°C",
        "source_type": "hardware",
        "is_simulated": False,
        "device_uuid": "esp32-node-p7-test-01"
    }
    response = client.post(
        "/api/v1/telemetry",
        json=payload,
        headers={"X-API-Key": settings.IOT_INGEST_API_KEY}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) == 1


def test_ingestion_auth_invalid_api_key():
    """Submitting telemetry with an invalid X-API-Key must be rejected with 401 Unauthorized."""
    payload = {
        "farm_unit_id": 1,
        "species_id": "rohu",
        "parameter_id": "water_temperature",
        "numeric_value": 28.5,
        "unit": "°C",
        "source_type": "hardware",
        "is_simulated": False
    }
    response = client.post(
        "/api/v1/telemetry",
        json=payload,
        headers={"X-API-Key": "malicious_or_wrong_api_key_xyz"}
    )
    assert response.status_code == 401
    assert "Invalid IoT Ingestion API Key" in response.json()["detail"]


def test_ingestion_auth_enforcement_when_required():
    """When REQUIRE_INGEST_AUTH is enabled, missing X-API-Key must be rejected with 401."""
    with patch.object(settings, "REQUIRE_INGEST_AUTH", True):
        payload = {
            "farm_unit_id": 1,
            "species_id": "rohu",
            "parameter_id": "water_temperature",
            "numeric_value": 28.5,
            "unit": "°C",
            "source_type": "hardware",
            "is_simulated": False
        }
        # Missing header
        res_no_header = client.post("/api/v1/telemetry", json=payload)
        assert res_no_header.status_code == 401
        assert "Missing X-API-Key header" in res_no_header.json()["detail"]

        # Valid header passes
        res_valid = client.post(
            "/api/v1/telemetry",
            json=payload,
            headers={"X-API-Key": settings.IOT_INGEST_API_KEY}
        )
        try:
            assert res_valid.status_code == 201
        finally:
            saved_id = res_valid.json().get("data", [{}])[0].get("id")
            if saved_id:
                from backend.app.core.database import get_engine
                from sqlalchemy import text
                engine = get_engine()
                if engine is not None:
                    with engine.connect() as conn:
                        conn.execute(text("DELETE FROM telemetry_readings WHERE id = :id"), {"id": saved_id})
                        conn.commit()


def test_telemetry_physical_bounds_ph_level():
    """pH readings outside 0.0 - 14.0 must be rejected with 422 Unprocessable Content."""
    # Test pH > 14.0
    payload_high = {
        "farm_unit_id": 1,
        "species_id": "tilapia",
        "parameter_id": "ph_level",
        "numeric_value": 15.5,
        "unit": "pH",
        "source_type": "simulation",
        "is_simulated": True
    }
    res_high = client.post("/api/v1/telemetry", json=payload_high)
    assert res_high.status_code == 422

    # Test pH < 0.0
    payload_low = {
        "farm_unit_id": 1,
        "species_id": "tilapia",
        "parameter_id": "ph_level",
        "numeric_value": -1.2,
        "unit": "pH",
        "source_type": "simulation",
        "is_simulated": True
    }
    res_low = client.post("/api/v1/telemetry", json=payload_low)
    assert res_low.status_code == 422


def test_telemetry_physical_bounds_dissolved_oxygen():
    """Dissolved oxygen cannot be negative."""
    payload = {
        "farm_unit_id": 1,
        "species_id": "tilapia",
        "parameter_id": "dissolved_oxygen",
        "numeric_value": -2.5,
        "unit": "mg/L",
        "source_type": "simulation",
        "is_simulated": True
    }
    res = client.post("/api/v1/telemetry", json=payload)
    assert res.status_code == 422


def test_telemetry_physical_bounds_humidity():
    """Relative humidity outside 0% - 100% must be rejected."""
    # Test RH > 100%
    payload_high = {
        "farm_unit_id": 2,
        "species_id": "broiler_chicken",
        "parameter_id": "relative_humidity",
        "numeric_value": 115.0,
        "unit": "%",
        "source_type": "simulation",
        "is_simulated": True
    }
    res_high = client.post("/api/v1/telemetry", json=payload_high)
    assert res_high.status_code == 422

    # Test RH < 0%
    payload_low = {
        "farm_unit_id": 2,
        "species_id": "broiler_chicken",
        "parameter_id": "relative_humidity",
        "numeric_value": -5.0,
        "unit": "%",
        "source_type": "simulation",
        "is_simulated": True
    }
    res_low = client.post("/api/v1/telemetry", json=payload_low)
    assert res_low.status_code == 422


def test_telemetry_batch_size_limit():
    """Submitting more than 200 readings in a single batch must be rejected with 422."""
    readings = [
        {"parameter_id": f"metric_{i}", "numeric_value": float(i), "unit": "units"}
        for i in range(205)
    ]
    payload = {
        "farm_unit_id": 1,
        "species_id": "rohu",
        "source_type": "simulation",
        "is_simulated": True,
        "readings": readings
    }
    res = client.post("/api/v1/telemetry", json=payload)
    assert res.status_code == 422


def test_telemetry_invalid_farm_unit_id():
    """farm_unit_id must be a positive integer (ge=1)."""
    payload = {
        "farm_unit_id": 0,
        "species_id": "rohu",
        "parameter_id": "water_temperature",
        "numeric_value": 26.0,
        "unit": "°C",
        "source_type": "simulation",
        "is_simulated": True
    }
    res = client.post("/api/v1/telemetry", json=payload)
    assert res.status_code == 422


def test_telemetry_ingestion_idempotency():
    """
    Submitting the exact same telemetry reading twice at the same timestamp
    must not create duplicate database rows. It should return the existing reading idempotently.
    """
    fixed_ts = "2026-10-14T08:30:00Z"
    payload = {
        "farm_unit_id": 1,
        "species_id": "rohu",
        "parameter_id": "water_temperature",
        "numeric_value": 27.8,
        "unit": "°C",
        "source_type": "simulation",
        "is_simulated": True,
        "recorded_at": fixed_ts
    }

    try:
        # First submission
        res1 = client.post("/api/v1/telemetry", json=payload)
        assert res1.status_code == 201
        rec1 = res1.json()["data"][0]

        # Second submission with identical (farm_unit_id, parameter_id, recorded_at)
        res2 = client.post("/api/v1/telemetry", json=payload)
        assert res2.status_code == 201
        rec2 = res2.json()["data"][0]

        # Verify identical record returned (idempotency)
        assert rec1["id"] == rec2["id"]
        assert rec1["parameter_id"] == rec2["parameter_id"]
        assert rec1["numeric_value"] == rec2["numeric_value"]
    finally:
        from backend.app.core.database import get_engine
        from sqlalchemy import text
        engine = get_engine()
        if engine is not None and "rec1" in locals() and "id" in rec1:
            try:
                with engine.connect() as conn:
                    conn.execute(text("DELETE FROM telemetry_readings WHERE id = :id"), {"id": rec1["id"]})
                    conn.commit()
            except Exception:
                pass


def test_weather_cache_age_and_stale_flag():
    """Weather responses must report cache_age_seconds and is_stale status."""
    res = client.get("/api/v1/weather/current?latitude=18.5204&longitude=73.8567")
    assert res.status_code == 200
    data = res.json()["data"]
    assert "is_stale" in data
    assert "cache_age_seconds" in data
    assert isinstance(data["is_stale"], bool)
    assert data["cache_age_seconds"] is not None
    assert data["cache_age_seconds"] >= 0


def test_unhandled_exception_sanitization():
    """
    Simulate an unexpected internal error to verify the global exception handler
    returns sanitized 500 JSON without exposing internal stack traces or database info.
    """
    with patch("backend.app.api.v1.endpoints.telemetry.TelemetryService.process_telemetry_payload", side_effect=RuntimeError("Secret internal database password failure")):
        payload = {
            "farm_unit_id": 1,
            "species_id": "rohu",
            "parameter_id": "water_temperature",
            "numeric_value": 26.5,
            "unit": "°C",
            "source_type": "simulation",
            "is_simulated": True
        }
        res = client.post("/api/v1/telemetry", json=payload)
        # In telemetry endpoint, generic exceptions return structured HTTP 500 with type name
        assert res.status_code == 500
        data = res.json()
        assert "Secret internal database password failure" not in str(data)
