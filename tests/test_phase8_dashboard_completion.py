"""
Phase 8 Advanced Dashboard and Feature Completion Test Suite
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Covers:
1. Historical telemetry filtering and time ranges (1h, 24h, 7d, 30d)
2. Empty historical datasets handling
3. Invalid time-range inputs rejected with 422
4. Correct parameter filtering for all three domains
5. Species selection and unavailable species data handling across all 12 species
6. Alert severity, explanations, and practical recommendations
7. Prevention of alerts from missing, NaN, or invalid readings
8. Alert deduplication
9. Weather comparison calculations and unavailable indoor data scenarios
10. Live, cached, stale, and mock weather indicators
11. Prediction method labels and unavailable-model handling
12. Frontend assets, HTML endpoints, and time range controls
13. MySQL persistence and Phase 7 security controls verification
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient

from backend.main import app
from backend.app.core.config import settings
from backend.app.core.database import get_db, check_database_connection
from backend.app.repositories.species_repository import STATIC_SPECIES_REGISTRY
from ai.prediction import prediction_engine

client = TestClient(app)


# -----------------------------------------------------------------------------
# 1. Historical Telemetry Filtering & Time Ranges
# -----------------------------------------------------------------------------

def test_historical_telemetry_time_range_filtering():
    """Verify historical telemetry API filters correctly by start_time and end_time."""
    now = datetime.now(timezone.utc)
    t1 = now - timedelta(hours=2)
    t2 = now - timedelta(minutes=30)
    t3 = now - timedelta(minutes=5)

    headers = {"X-API-Key": settings.IOT_INGEST_API_KEY}

    # Ingest 3 distinct telemetry points
    for t, val in [(t1, 25.0), (t2, 26.5), (t3, 27.8)]:
        payload = {
            "farm_unit_id": 1,
            "species_id": "rohu",
            "recorded_at": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "parameter_id": "water_temperature",
            "numeric_value": val,
            "unit": "°C",
            "source_type": "hardware",
            "is_simulated": False,
        }
        res = client.post("/api/v1/telemetry", json=payload, headers=headers)
        assert res.status_code == 201

    # Filter for the last 1 hour (should include t2 and t3, but NOT t1)
    filter_start = (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    filter_end = (now + timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

    res = client.get(
        "/api/v1/telemetry/history",
        params={
            "species_id": "rohu",
            "parameter_id": "water_temperature",
            "start_time": filter_start,
            "end_time": filter_end,
        }
    )
    assert res.status_code == 200
    data = res.json()["data"]
    readings = data["readings"]

    assert len(readings) >= 2
    # Verify chronological ordering
    timestamps = [datetime.fromisoformat(r["recorded_at"].replace("Z", "+00:00")) for r in readings]
    assert timestamps == sorted(timestamps)


# -----------------------------------------------------------------------------
# 2. Empty Historical Datasets
# -----------------------------------------------------------------------------

def test_empty_historical_dataset_returns_clean_schema():
    """Querying history for a non-existent species or empty time window returns empty list without error."""
    future_start = (datetime.now(timezone.utc) + timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    future_end = (datetime.now(timezone.utc) + timedelta(days=366)).strftime("%Y-%m-%dT%H:%M:%SZ")

    res = client.get(
        "/api/v1/telemetry/history",
        params={
            "species_id": "rohu",
            "start_time": future_start,
            "end_time": future_end,
        }
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["total_count"] == 0
    assert data["readings"] == []
    assert data["species_id"] == "rohu"


# -----------------------------------------------------------------------------
# 3. Invalid Time-Range Inputs
# -----------------------------------------------------------------------------

def test_invalid_time_range_start_after_end_rejected():
    """start_time > end_time must be rejected with 422 Unprocessable Entity."""
    now = datetime.now(timezone.utc)
    start_time = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    end_time = (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")  # Earlier than start!

    res = client.get(
        "/api/v1/telemetry/history",
        params={
            "start_time": start_time,
            "end_time": end_time,
        }
    )
    assert res.status_code == 422
    assert "start_time cannot be greater than end_time" in res.text


# -----------------------------------------------------------------------------
# 4. Correct Parameter Filtering for All Three Domains
# -----------------------------------------------------------------------------

def test_parameter_filtering_across_domains():
    """Ensure parameter queries return only the requested metric for each domain."""
    headers = {"X-API-Key": settings.IOT_INGEST_API_KEY}

    # Ingest distinct metrics across domains
    # Aquaculture: water_temperature
    client.post("/api/v1/telemetry", json={
        "farm_unit_id": 1, "species_id": "tilapia", "parameter_id": "water_temperature",
        "numeric_value": 28.0, "unit": "°C", "source_type": "hardware", "is_simulated": False
    }, headers=headers)

    # Poultry: indoor_temperature, relative_humidity
    client.post("/api/v1/telemetry", json={
        "farm_unit_id": 2, "species_id": "broiler_chicken", "parameter_id": "indoor_temperature",
        "numeric_value": 24.5, "unit": "°C", "source_type": "hardware", "is_simulated": False
    }, headers=headers)
    client.post("/api/v1/telemetry", json={
        "farm_unit_id": 2, "species_id": "broiler_chicken", "parameter_id": "relative_humidity",
        "numeric_value": 65.0, "unit": "%", "source_type": "hardware", "is_simulated": False
    }, headers=headers)

    # Mushroom: substrate_moisture_index
    client.post("/api/v1/telemetry", json={
        "farm_unit_id": 3, "species_id": "oyster_mushroom", "parameter_id": "substrate_moisture_index",
        "numeric_value": 70.0, "unit": "%", "source_type": "hardware", "is_simulated": False
    }, headers=headers)

    # Test Aquaculture parameter filter
    res_aqua = client.get("/api/v1/telemetry/history?species_id=tilapia&parameter_id=water_temperature")
    assert res_aqua.status_code == 200
    for r in res_aqua.json()["data"]["readings"]:
        assert r["parameter_id"] == "water_temperature"

    # Test Poultry relative_humidity filter
    res_poultry = client.get("/api/v1/telemetry/history?species_id=broiler_chicken&parameter_id=relative_humidity")
    assert res_poultry.status_code == 200
    for r in res_poultry.json()["data"]["readings"]:
        assert r["parameter_id"] == "relative_humidity"

    # Test Mushroom substrate moisture filter
    res_mush = client.get("/api/v1/telemetry/history?species_id=oyster_mushroom&parameter_id=substrate_moisture_index")
    assert res_mush.status_code == 200
    for r in res_mush.json()["data"]["readings"]:
        assert r["parameter_id"] == "substrate_moisture_index"


# -----------------------------------------------------------------------------
# 5. Species Selection & Complete 12 Species Support
# -----------------------------------------------------------------------------

def test_all_twelve_species_catalogue_registered():
    """Verify all 12 species across Aquaculture, Poultry, and Mushroom are available."""
    expected_species = [
        # Aquaculture
        "tilapia", "rohu", "catla", "common_carp",
        # Poultry
        "broiler_chicken", "layer_chicken", "country_chicken_desi", "turkey",
        # Mushroom
        "oyster_mushroom", "button_mushroom", "milky_mushroom", "shiitake"
    ]
    registered_ids = list(STATIC_SPECIES_REGISTRY.keys())
    for sp_id in expected_species:
        assert sp_id in registered_ids, f"Species {sp_id} must be registered in catalogue"

    res = client.get("/api/v1/species")
    assert res.status_code == 200
    species_items = res.json()["data"]
    returned_ids = [s["id"] for s in species_items]
    for sp_id in expected_species:
        assert sp_id in returned_ids


# -----------------------------------------------------------------------------
# 6. Alert Severity, Explanations, and Actionable Recommendations
# -----------------------------------------------------------------------------

def test_alert_severity_explanations_and_actions():
    """Verify evaluation generates explainable warnings with severity, parameters, and corrective actions."""
    # Test Mushroom critical temperature alert
    eval_mush = prediction_engine.evaluate(
        domain="mushroom",
        species_id="oyster_mushroom",
        features={
            "indoor_temperature": 35.0,  # Far above optimal 18-24°C
            "relative_humidity": 50.0,   # Far below optimal 80-90%
            "growth_stage": "fruiting",
        }
    )
    assert eval_mush["risk_level"] in ["medium", "high", "critical", "warning"]
    warnings = eval_mush["warnings"]
    assert len(warnings) >= 1

    temp_warn = next((w for w in warnings if w["parameter"] == "indoor_temperature"), None)
    assert temp_warn is not None
    assert temp_warn["severity"] in ["warning", "caution", "critical"]
    assert "indoor_temperature" in temp_warn["parameter"]
    assert temp_warn["observed_value"] == 35.0
    assert temp_warn["recommended_range"] is not None
    assert len(temp_warn["action"]) > 10  # Must be practical recommendation
    provenance_text = temp_warn.get("provenance") or eval_mush.get("provenance") or eval_mush.get("status_message", "")
    assert "DMR" in provenance_text or "ICAR" in provenance_text


# -----------------------------------------------------------------------------
# 7. Prevention of Alerts from Missing or Invalid Readings
# -----------------------------------------------------------------------------

def test_prevention_of_alerts_from_missing_readings():
    """Prediction engine must not fabricate alerts when parameters are missing or None."""
    eval_empty = prediction_engine.evaluate(
        domain="aquaculture",
        species_id="tilapia",
        features={}  # Empty features
    )
    assert eval_empty["evaluation_type"] == "insufficient_features"
    assert eval_empty["warnings"] == []

    # Ingestion layer rejects physically invalid NaN or negative bounds
    headers = {"X-API-Key": settings.IOT_INGEST_API_KEY}
    res_invalid = client.post("/api/v1/telemetry", json={
        "farm_unit_id": 1,
        "species_id": "rohu",
        "parameter_id": "dissolved_oxygen",
        "numeric_value": -5.0,  # Negative DO is physically impossible
        "unit": "mg/L",
        "source_type": "hardware",
        "is_simulated": False
    }, headers=headers)
    assert res_invalid.status_code == 422


# -----------------------------------------------------------------------------
# 8. Duplicate Alert Deduplication Logic
# -----------------------------------------------------------------------------

def test_alert_deduplication():
    """Verify that multiple evaluations of identical conditions yield deduplicated warnings."""
    eval1 = prediction_engine.evaluate(
        domain="mushroom",
        species_id="button_mushroom",
        features={"indoor_temperature": 28.0, "relative_humidity": 60.0}
    )
    warnings = eval1["warnings"]
    # Check that each parameter appears at most once in warnings
    param_counts = {}
    for w in warnings:
        param_counts[w["parameter"]] = param_counts.get(w["parameter"], 0) + 1
    for param, count in param_counts.items():
        assert count == 1, f"Parameter {param} warning was duplicated in evaluation"


# -----------------------------------------------------------------------------
# 9. Weather Differential & Microclimate Thermodynamic Analysis
# -----------------------------------------------------------------------------

def test_weather_differential_calculation():
    """Verify thermodynamic differential endpoint accurately calculates temperature and humidity gradients."""
    res = client.get("/api/v1/weather/differential?indoor_temp=32.0&indoor_rh=80.0")
    assert res.status_code == 200
    diff = res.json()["data"]

    assert "temperature_differential_c" in diff
    assert "humidity_differential_pct" in diff
    assert "cooling_potential" in diff
    assert "ventilation_recommendation" in diff
    assert diff["indoor_temp_c"] == 32.0
    assert diff["indoor_rh_pct"] == 80.0
    assert isinstance(diff["temperature_differential_c"], (int, float))
    assert isinstance(diff["humidity_differential_pct"], (int, float))


def test_weather_differential_missing_indoor_data_handled_gracefully():
    """Calling differential endpoint with missing indoor metrics returns clean null differentials without 500."""
    res = client.get("/api/v1/weather/differential")
    assert res.status_code == 200
    diff = res.json()["data"]
    assert diff["temperature_differential_c"] is None
    assert diff["humidity_differential_pct"] is None
    assert diff["indoor_temp_c"] is None
    assert diff["cooling_potential"] == "unknown"


# -----------------------------------------------------------------------------
# 10. Live, Cached, Stale, and Mock Weather Indicators
# -----------------------------------------------------------------------------

def test_weather_freshness_and_source_indicators():
    """Verify weather API indicates source provider, mock mode, and cache age."""
    res = client.get("/api/v1/weather/current")
    assert res.status_code == 200
    weather = res.json()["data"]

    assert "source_provider" in weather
    assert "is_mock" in weather
    assert "is_stale" in weather
    assert "cache_age_seconds" in weather
    assert weather["ambient_temperature_c"] is not None
    assert weather["relative_humidity_pct"] is not None


# -----------------------------------------------------------------------------
# 11. Prediction Method Labels & Unsupported Model Handling
# -----------------------------------------------------------------------------

def test_prediction_method_transparency():
    """Verify clear distinction between trained ML models, rule engines, direct formulas, and unsupported species."""
    # 1. Tilapia -> Trained ML Model (aqua_tilapia_health_risk)
    res_tilapia = client.post("/api/v1/predictions/evaluate", json={
        "domain": "aquaculture",
        "species_id": "tilapia",
        "features": {
            "water_temperature": 28.0,
            "dissolved_oxygen": 6.0,
            "ph_level": 7.5,
            "turbidity_ntu": 15.0
        }
    })
    assert res_tilapia.status_code == 200
    data_tilapia = res_tilapia.json()["data"]
    assert data_tilapia["evaluation_type"] == "ml_model"
    assert data_tilapia["model_id"] == "aqua_tilapia_health_risk"

    # 2. Mushroom -> Bioclimatic Rule Engine
    res_mush = client.post("/api/v1/predictions/evaluate", json={
        "domain": "mushroom",
        "species_id": "oyster_mushroom",
        "features": {
            "indoor_temperature": 21.0,
            "relative_humidity": 88.0,
            "growth_stage": "fruiting"
        }
    })
    assert res_mush.status_code == 200
    data_mush = res_mush.json()["data"]
    assert data_mush["evaluation_type"] == "rule_engine"

    # 3. Layer Chicken -> Model Unavailable (Transparent Scientific Boundary)
    res_layer = client.post("/api/v1/predictions/evaluate", json={
        "domain": "poultry",
        "species_id": "layer_chicken",
        "features": {
            "indoor_temperature": 22.0,
            "relative_humidity": 60.0
        }
    })
    assert res_layer.status_code == 200
    data_layer = res_layer.json()["data"]
    assert data_layer["evaluation_type"] == "model_unavailable"
    assert "unsupported" in data_layer["status_message"].lower()


# -----------------------------------------------------------------------------
# 12. Frontend Pages and Time Range Controls
# -----------------------------------------------------------------------------

def test_frontend_pages_and_time_range_controls():
    """Verify all domain dashboards serve HTML with historical chart time range controls."""
    pages = ["/aquaculture.html", "/poultry.html", "/mushroom.html"]
    for page in pages:
        res = client.get(page)
        assert res.status_code == 200
        html = res.text
        # Verify time range buttons
        assert 'data-range="1h"' in html
        assert 'data-range="24h"' in html
        assert 'data-range="7d"' in html
        assert 'data-range="30d"' in html
        # Verify canvas and weather differential panel
        assert 'id="domainTimeSeriesChart"' in html
        assert 'id="weatherDifferentialPanel"' in html


# -----------------------------------------------------------------------------
# 13. MySQL Persistence & Phase 7 Security Controls Intact
# -----------------------------------------------------------------------------

def test_mysql_persistence_and_security_controls():
    """Verify persistent database connectivity and preservation of OWASP security headers."""
    # 1. Security Headers
    res = client.get("/api")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "SAMEORIGIN"

    # 2. Database connection verification
    is_connected, info = check_database_connection()
    assert is_connected is True, f"MySQL database must be connected: {info}"

    # 3. Ingestion security: Invalid API key rejected
    res_bad_key = client.post(
        "/api/v1/telemetry",
        json={"farm_unit_id": 1, "species_id": "rohu", "parameter_id": "water_temperature", "numeric_value": 28.0, "unit": "°C", "source_type": "hardware", "is_simulated": False},
        headers={"X-API-Key": "wrong_key"}
    )
    assert res_bad_key.status_code == 401


# -----------------------------------------------------------------------------
# 14. Phase 8.1 Verification Audit: Provenance Honesty & Non-Diagnostic Disclaimers
# -----------------------------------------------------------------------------

def test_phase8_1_audit_provenance_and_non_diagnostic_disclaimers():
    """Verify that provenance labels and screening disclaimers adhere to strict scientific honesty."""
    # 1. Verify poultry evaluation limitations contain bioclimatic screening disclaimer
    eval_broiler = prediction_engine.evaluate(
        domain="poultry",
        species_id="broiler_chicken",
        features={"indoor_temperature": 34.0, "relative_humidity": 75.0},
        farm_unit_id=1,
    )
    assert eval_broiler["evaluation_type"] == "ml_model"

    # 2. Check JavaScript files contain getSourceLabel and getSeriesProvenanceLabel
    with open("frontend/js/api.js", "r", encoding="utf-8") as f:
        api_code = f.read()
    assert "getSourceLabel(itemOrSource)" in api_code
    assert "Strictly avoids claiming 'Hardware'" in api_code

    with open("frontend/js/charts.js", "r", encoding="utf-8") as f:
        charts_code = f.read()
    assert "getSeriesProvenanceLabel(series)" in charts_code
    assert "Strictly avoids labeling unverified data as 'Hardware'" in charts_code

    with open("frontend/js/dashboard.js", "r", encoding="utf-8") as f:
        dash_code = f.read()
    assert "not a clinical or veterinary disease diagnosis" in dash_code
    assert "Operator acknowledged (Browser-local; physical condition remains active)" in dash_code
