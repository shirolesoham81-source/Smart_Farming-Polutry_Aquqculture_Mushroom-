"""
Phase 5 — Software Completion and Database Stabilization Test Suite
Verifies:
1. Storage mode visibility in /health and /telemetry/history (persistent_mysql vs ephemeral_memory)
2. Open-Meteo live weather client, caching, graceful mock fallback, and microclimate differential
3. Multi-scenario telemetry simulation (normal, warning, critical) across all 12 species
4. Hardware vs non-hardware parameter transparency
5. Direct poultry THI evaluation without clinical claims
6. Alert detail integrity (reason, severity, action, parameter)
"""
import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
import json
from fastapi.testclient import TestClient

from backend.main import app
from backend.app.services.weather_service import WeatherService
from backend.app.schemas.weather import WeatherLogResponse
from backend.app.core.config import settings
from simulation.telemetry_generator import (
    TelemetrySimulator,
    SPECIES_SIMULATION_PROFILES,
    SCENARIO_ADJUSTMENTS,
)
from ai.prediction import PredictionEngine

client = TestClient(app)


# ==============================================================================
# 1. STORAGE MODE & REPOSITORY TRANSPARENCY TESTS
# ==============================================================================

def test_health_endpoint_reports_storage_mode():
    """Verify that /api/v1/health exposes explicit storage_mode and is_persistent."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "storage_mode" in data
    assert data["storage_mode"] in ["persistent_mysql", "ephemeral_memory"]
    assert "is_persistent" in data
    assert isinstance(data["is_persistent"], bool)
    assert "database" in data
    assert "status" in data["database"]
    assert "storage_mode" in data["database"]


def test_telemetry_history_reports_storage_mode():
    """Verify that /api/v1/telemetry/history reports current storage_mode."""
    response = client.get("/api/v1/telemetry/history?species_id=rohu&limit=5")
    assert response.status_code == 200
    res = response.json()
    assert res["success"] is True
    history_data = res["data"]
    assert "storage_mode" in history_data
    assert history_data["storage_mode"] in ["persistent_mysql", "ephemeral_memory"]
    assert "readings" in history_data
    assert "total_count" in history_data


# ==============================================================================
# 2. WEATHER SERVICE & OPEN-METEO RESILIENCE TESTS
# ==============================================================================

def test_mock_weather_generation_mode():
    """Verify deterministic mock weather generation when mock mode is enabled."""
    ws = WeatherService()
    weather = ws.get_current_weather(latitude=16.7107, longitude=81.0952, force_mock=True)
    assert weather.is_mock is True
    assert weather.source_provider == "mock_weather_service"
    assert -20.0 <= weather.ambient_temperature_c <= 55.0
    assert 0.0 <= weather.relative_humidity_pct <= 100.0
    assert weather.solar_radiation_w_m2 >= 0.0
    assert weather.wind_speed_m_s >= 0.0


def test_live_open_meteo_successful_fetch():
    """Verify live Open-Meteo response parsing and weather code mapping using mocked network stream."""
    ws = WeatherService()
    mock_payload = {
        "current": {
            "time": "2026-10-13T12:00",
            "temperature_2m": 31.4,
            "relative_humidity_2m": 68.0,
            "apparent_temperature": 35.2,
            "precipitation": 0.0,
            "weather_code": 1,
            "wind_speed_10m": 12.6,
            "surface_pressure": 1012.0,
            "shortwave_radiation": 480.0,
        }
    }
    mock_response_bytes = json.dumps(mock_payload).encode("utf-8")

    with patch("urllib.request.urlopen") as mock_urlopen:
        mock_cm = MagicMock()
        mock_cm.read.return_value = mock_response_bytes
        mock_cm.__enter__.return_value = mock_cm
        mock_cm.status = 200
        mock_urlopen.return_value = mock_cm

        data = ws._fetch_open_meteo(latitude=16.7107, longitude=81.0952)
        assert data is not None
        assert data.ambient_temperature_c == 31.4
        assert data.relative_humidity_pct == 68.0
        assert data.is_mock is False
        assert data.source_provider == "open-meteo"
        assert data.weather_condition == "Mainly Clear"
        assert data.wind_speed_m_s == 12.6


def test_live_open_meteo_fallback_on_network_failure():
    """Verify that network timeout or HTTP error falls back to mock weather gracefully."""
    ws = WeatherService(mock_mode=False)
    with patch("urllib.request.urlopen", side_effect=Exception("Connection timed out")):
        weather = ws.get_current_weather(latitude=16.7107, longitude=81.0952, force_mock=False)
        assert weather is not None
        assert weather.is_mock is True
        assert weather.source_provider == "mock_weather_service"


def test_microclimate_differential_calculation():
    """Verify thermodynamic microclimate differential calculation between indoor and outdoor."""
    ws = WeatherService()
    mock_weather = WeatherLogResponse(
        ambient_temperature_c=34.0,
        relative_humidity_pct=70.0,
        solar_radiation_w_m2=550.0,
        wind_speed_m_s=3.2,
        precipitation_rate_mm_h=0.0,
        weather_condition="Sunny",
        source_provider="test_provider",
        recorded_at=datetime.now(timezone.utc),
        is_mock=True,
    )

    # Indoor temperature = 28.0°C (6.0°C cooler than outdoor)
    diff = ws.compute_microclimate_differential(
        indoor_temp=28.0,
        indoor_rh=60.0,
        outdoor_weather=mock_weather,
    )
    assert diff["indoor_temp_c"] == 28.0
    assert diff["outdoor_temp_c"] == 34.0
    assert diff["temp_differential_c"] == -6.0
    assert diff["cooling_status"] == "Indoor is cooler than outdoor"
    assert diff["indoor_rh_pct"] == 60.0
    assert diff["outdoor_rh_pct"] == 70.0
    assert diff["rh_differential_pct"] == -10.0


def test_api_weather_differential_endpoint():
    """Verify GET /api/v1/weather/differential API endpoint."""
    response = client.get("/api/v1/weather/differential?indoor_temp=26.5&indoor_rh=65.0")
    assert response.status_code == 200
    res = response.json()
    assert res["success"] is True
    diff = res["data"]
    assert "temp_differential_c" in diff
    assert "rh_differential_pct" in diff
    assert "cooling_status" in diff


# ==============================================================================
# 3. TELEMETRY SIMULATOR MULTI-SCENARIO TESTS (ALL 12 SPECIES)
# ==============================================================================

@pytest.mark.parametrize("species_id", list(SPECIES_SIMULATION_PROFILES.keys()))
def test_simulation_scenarios_all_12_species(species_id):
    """
    Verify that all 12 species support 'normal', 'warning', and 'critical' scenarios,
    that readings carry explicit simulation flags, and that parameter availability is honest.
    """
    sim = TelemetrySimulator()

    for scenario in ["normal", "warning", "critical"]:
        payload = sim.generate_payload(species_id=species_id, scenario=scenario)

        assert payload["species_id"] == species_id
        assert payload["is_simulated"] is True
        assert payload["source_type"] == "simulation"
        assert payload["scenario"] == scenario
        assert "simulation_disclaimer" in payload
        assert len(payload["readings"]) > 0

        # Check each reading
        for r in payload["readings"]:
            assert "parameter_id" in r
            assert "numeric_value" in r
            assert "unit" in r
            assert "hardware_capable" in r
            assert isinstance(r["hardware_capable"], bool)
            assert isinstance(r["numeric_value"], (int, float))

            # Hardware capability verification
            # Base hardware sensors are DS18B20 (temperature) and DHT22 (temp + humidity)
            if r["parameter_id"] in ["water_temperature", "indoor_temperature", "relative_humidity"]:
                assert r["hardware_capable"] is True
            elif r["parameter_id"] in ["dissolved_oxygen", "ph_level", "turbidity_ntu", "turbidity_secchi", "ammonia_ppm", "co2_ppm"]:
                assert r["hardware_capable"] is False


def test_simulation_critical_scenario_shifts_readings():
    """Verify that 'critical' scenario shifts metrics into documented stress ranges."""
    sim = TelemetrySimulator(noise_scale=0.1)

    # Tilapia normal vs critical
    normal_payload = sim.generate_payload(species_id="tilapia", scenario="normal")
    critical_payload = sim.generate_payload(species_id="tilapia", scenario="critical")

    normal_temp = next(r["numeric_value"] for r in normal_payload["readings"] if r["parameter_id"] == "water_temperature")
    crit_temp = next(r["numeric_value"] for r in critical_payload["readings"] if r["parameter_id"] == "water_temperature")

    # Critical water temperature should be significantly higher (+6.0°C base shift)
    assert crit_temp > normal_temp + 4.0

    normal_do = next(r["numeric_value"] for r in normal_payload["readings"] if r["parameter_id"] == "dissolved_oxygen")
    crit_do = next(r["numeric_value"] for r in critical_payload["readings"] if r["parameter_id"] == "dissolved_oxygen")

    # Critical dissolved oxygen should be severely depleted (-3.5 mg/L base shift)
    assert crit_do < normal_do - 2.0


# ==============================================================================
# 4. PREDICTION & ALERT HONESTY TESTS
# ==============================================================================

def test_poultry_direct_thi_evaluation():
    """Verify that broiler evaluation computes direct mathematical THI without clinical disease claims."""
    engine = PredictionEngine()
    # 32°C, 80% RH at age 35 -> THI = 0.8*32 + 0.8*(32-14.4) + 46.4 = 25.6 + 14.08 + 46.4 = 86.08 -> Severe Stress
    result = engine.evaluate(
        domain="poultry",
        species_id="broiler_chicken",
        features={"indoor_temperature": 32.0, "relative_humidity": 80.0, "bird_age_days": 35.0},
    )

    assert result["evaluation_type"] == "ml_model"
    assert result["prediction_label"] == "Severe Stress"
    assert result["evaluation_score"] is not None
    # THI should be ~86.1
    assert 85.0 <= result["evaluation_score"] <= 87.5
    assert len(result["warnings"]) > 0

    alert = result["warnings"][0]
    assert alert["severity"] in ["high", "critical"]
    assert "stress" in alert["condition"].lower() or "thi" in alert["condition"].lower()
    assert alert["action"] is not None
    assert alert["parameter"] in ["indoor_temperature", "relative_humidity", "thi_index"]
    assert "clinical" not in alert["condition"].lower()


def test_tilapia_threshold_demonstration_honesty():
    """Verify that Tilapia temperature risk is labelled honestly as threshold-based demonstration."""
    engine = PredictionEngine()
    result = engine.evaluate(
        domain="aquaculture",
        species_id="tilapia",
        features={
            "water_temperature": 29.5,
            "dissolved_oxygen": 5.5,
            "ph_level": 7.4,
            "turbidity_ntu": 15.0,
        },
    )

    assert result["evaluation_type"] == "ml_model"
    assert result["prediction_label"] == "At Risk"
    assert "threshold" in result["limitations"].lower() or "thermal" in result["limitations"].lower()
    assert len(result["warnings"]) > 0
    assert result["warnings"][0]["parameter"] == "water_temperature"


def test_mushroom_rule_based_suitability_honesty():
    """Verify that mushroom suitability engine is explicitly labelled as rule engine."""
    engine = PredictionEngine()
    result = engine.evaluate(
        domain="mushroom",
        species_id="oyster_mushroom",
        features={
            "indoor_temperature": 20.0,
            "relative_humidity": 88.0,
            "substrate_moisture_index": 68.0,
            "air_quality_index": 165.0,
        },
    )

    assert result["evaluation_type"] == "rule_engine"
    assert result["prediction_label"].lower() == "optimal"
    assert "rule engine" in result["limitations"].lower() or "bioclimatic" in result["limitations"].lower()
    assert result["evaluation_score"] == 100.0
