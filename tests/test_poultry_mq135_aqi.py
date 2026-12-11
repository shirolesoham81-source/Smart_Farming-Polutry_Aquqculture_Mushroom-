"""
Automated Tests: Poultry MQ-135 Air Quality Index (Prototype) Integration
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming

Validates:
1. Transparent MQ-135 derived index formula (`compute_mq135_aqi_metrics`):
   - Retains original raw ADC reading (`raw_adc`).
   - Uses configurable baseline and thresholds from `settings`.
   - Monotonically non-decreasing: higher raw ADC never looks healthier.
   - Maps to Good / Moderate / Poor / Unavailable without claiming CPCB AQI or ppm.
2. Backend ingestion validation (`TelemetryService.process_telemetry_payload`):
   - Rejects out-of-range raw ADC (< 0 or > 4095) for hardware MQ-135 readings.
   - Rejects claiming ppm units for uncalibrated hardware MQ-135 readings.
   - Stores raw ADC under `air_quality_index` cleanly separate from `ammonia_ppm`.
3. Serial bridge routing (`scripts/esp32_serial_bridge.build_telemetry_payloads`):
   - Routes MQ-135 raw ADC to both Poultry Unit #2 (`broiler_chicken`) and Mushroom Unit #3
     as `source_type="hardware"`, `is_simulated=False`, `unit="index"`.
   - Keeps DHT11 and Soil ADC routing intact.
4. Poultry API (`GET /api/v1/telemetry/latest?farm_unit_id=2&species_id=...`) across all 4 Poultry species:
   - Fresh hardware MQ-135 reading takes strict priority over Prototype simulation (`is_simulated=False`).
   - Stale hardware reading marks `is_stale=True`.
   - Missing hardware with Prototype Mode OFF returns `Unavailable` (`numeric_value=None`, `is_unavailable=True`).
"""

from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from backend.main import app
from backend.app.core.config import settings
from backend.app.schemas.telemetry import (
    LatestTelemetryItem,
    SingleParameterReading,
    TelemetryIngestPayload,
)
from backend.app.services.telemetry_service import TelemetryService, compute_mq135_aqi_metrics
from backend.app.services.simulation_service import prototype_simulation_service
from scripts.esp32_serial_bridge import build_telemetry_payloads

client = TestClient(app)


def test_mq135_aqi_formula_monotonic_and_honest_labels():
    """Verify MQ-135 derived index scales monotonically with raw ADC and avoids CPCB/ppm claims."""
    clean = compute_mq135_aqi_metrics(settings.MQ135_ADC_BASELINE_CLEAN)
    nominal = compute_mq135_aqi_metrics(175.0)
    moderate = compute_mq135_aqi_metrics(400.0)
    poor = compute_mq135_aqi_metrics(700.0)

    assert clean["derived_index"] == 0.0
    assert clean["aqi_category"] == "Good"
    assert clean["derived_index"] < nominal["derived_index"] < moderate["derived_index"] < poor["derived_index"]

    assert nominal["aqi_category"] == "Good"
    assert moderate["aqi_category"] == "Moderate"
    assert poor["aqi_category"] == "Poor"
    assert poor["raw_adc"] == 700.0

    assert "Prototype" in clean["aqi_label"]
    assert "CPCB" in clean["calibration_note"]
    assert "ppm" in clean["calibration_note"].lower()


def test_mq135_ingestion_validation_guards_adc_range_and_units(monkeypatch):
    """Hardware air_quality_index must reject out-of-range ADC and calibrated ppm unit claims."""
    svc = TelemetryService(db=None)

    bad_high = TelemetryIngestPayload(
        farm_unit_id=2,
        species_id="broiler_chicken",
        source_type="hardware",
        is_simulated=False,
        device_uuid="esp32-node-poultry-01",
        readings=[SingleParameterReading(parameter_id="air_quality_index", numeric_value=5000.0, unit="index")],
    )
    try:
        svc.process_telemetry_payload(bad_high)
        assert False, "Expected ValueError for raw ADC > 4095"
    except ValueError as exc:
        assert "4095" in str(exc)

    bad_low = TelemetryIngestPayload(
        farm_unit_id=2,
        species_id="broiler_chicken",
        source_type="hardware",
        is_simulated=False,
        device_uuid="esp32-node-poultry-01",
        readings=[SingleParameterReading(parameter_id="air_quality_index", numeric_value=-12.0, unit="index")],
    )
    try:
        svc.process_telemetry_payload(bad_low)
        assert False, "Expected ValueError for negative raw ADC"
    except ValueError as exc:
        assert "4095" in str(exc)

    bad_unit = TelemetryIngestPayload(
        farm_unit_id=2,
        species_id="broiler_chicken",
        source_type="hardware",
        is_simulated=False,
        device_uuid="esp32-node-poultry-01",
        readings=[SingleParameterReading(parameter_id="air_quality_index", numeric_value=180.0, unit="ppm")],
    )
    try:
        svc.process_telemetry_payload(bad_unit)
        assert False, "Expected ValueError when hardware MQ-135 reports unit='ppm'"
    except ValueError as exc:
        assert "ppm" in str(exc).lower()

    captured = []
    monkeypatch.setattr(svc.telemetry_repo, "save_readings", lambda recs: captured.extend(recs) or [])

    valid_batch = TelemetryIngestPayload(
        farm_unit_id=2,
        species_id="broiler_chicken",
        source_type="hardware",
        is_simulated=False,
        device_uuid="esp32-node-poultry-01",
        readings=[SingleParameterReading(parameter_id="air_quality_index", numeric_value=164.0, unit="index")],
    )
    _, warnings = svc.process_telemetry_payload(valid_batch)
    assert len(captured) == 1
    assert captured[0]["parameter_id"] == "air_quality_index"
    assert captured[0]["numeric_value"] == 164.0
    assert captured[0]["unit"] == "index"
    assert warnings == []


def test_serial_bridge_routes_mq135_to_poultry_and_mushroom():
    """ESP32 serial bridge must route MQ-135 GPIO 35 ADC to Poultry Unit #2 and Mushroom Unit #3."""
    parsed = {
        "temperature": 26.4,
        "humidity": 63.0,
        "soil_raw": 2150,
        "mq135_raw": 168,
        "ds18b20_detected": False,
    }
    payloads = build_telemetry_payloads(parsed)
    by_unit = {p["farm_unit_id"]: p for p in payloads}

    # Poultry Unit #2 receives DHT11 temp/RH + MQ-135 GPIO 35 raw ADC (no soil moisture)
    assert 2 in by_unit
    poultry_payload = by_unit[2]
    assert poultry_payload["species_id"] == "broiler_chicken"
    assert poultry_payload["source_type"] == "hardware"
    assert poultry_payload["is_simulated"] is False
    poultry_map = {r["parameter_id"]: r for r in poultry_payload["readings"]}
    assert poultry_map["indoor_temperature"]["numeric_value"] == 26.4
    assert poultry_map["relative_humidity"]["numeric_value"] == 63.0
    assert poultry_map["air_quality_index"]["numeric_value"] == 168.0
    assert poultry_map["air_quality_index"]["unit"] == "index"
    assert "substrate_moisture_index" not in poultry_map

    # Mushroom Unit #3 retains DHT11 + Soil ADC + MQ-135 intact
    assert 3 in by_unit
    mushroom_map = {r["parameter_id"]: r for r in by_unit[3]["readings"]}
    assert mushroom_map["indoor_temperature"]["numeric_value"] == 26.4
    assert mushroom_map["relative_humidity"]["numeric_value"] == 63.0
    assert mushroom_map["substrate_moisture_index"]["numeric_value"] == 2150.0
    assert mushroom_map["air_quality_index"]["numeric_value"] == 168.0


def test_poultry_all_four_species_latest_telemetry_with_live_stale_and_unavailable(monkeypatch):
    """
    Verify Hardware Live, Stale, and Unavailable MQ-135 behavior on GET /api/v1/telemetry/latest
    for all 4 Poultry species in an isolated mocked repository setup.
    """
    now = datetime.now(timezone.utc)
    poultry_species = ["broiler_chicken", "layer_chicken", "country_chicken_desi", "turkey"]

    fresh_items = [
        LatestTelemetryItem(
            farm_unit_id=2,
            species_id="broiler_chicken",
            parameter_id="indoor_temperature",
            numeric_value=25.8,
            unit="°C",
            recorded_at=now - timedelta(seconds=10),
            source_type="hardware",
            is_simulated=False,
            data_quality="good",
            is_stale=False,
        ),
        LatestTelemetryItem(
            farm_unit_id=2,
            species_id="broiler_chicken",
            parameter_id="relative_humidity",
            numeric_value=64.0,
            unit="%",
            recorded_at=now - timedelta(seconds=10),
            source_type="hardware",
            is_simulated=False,
            data_quality="good",
            is_stale=False,
        ),
        LatestTelemetryItem(
            farm_unit_id=2,
            species_id="broiler_chicken",
            parameter_id="air_quality_index",
            numeric_value=172.0,
            unit="index",
            recorded_at=now - timedelta(seconds=10),
            source_type="hardware",
            is_simulated=False,
            data_quality="good",
            is_stale=False,
        ),
    ]

    monkeypatch.setattr(
        "backend.app.repositories.telemetry_repository.TelemetryRepository.get_latest",
        lambda self, farm_unit_id=None, species_id=None: list(fresh_items) if farm_unit_id == 2 else [],
    )
    monkeypatch.setattr(prototype_simulation_service, "is_demo_mode", lambda: True)

    for sp_id in poultry_species:
        res = client.get(f"/api/v1/telemetry/latest?farm_unit_id=2&species_id={sp_id}")
        assert res.status_code == 200
        by_param = {r["parameter_id"]: r for r in res.json()["data"]["readings"]}
        assert set(by_param.keys()) == {"indoor_temperature", "relative_humidity", "ammonia_ppm", "air_quality_index"}

        aqi = by_param["air_quality_index"]
        assert aqi["is_simulated"] is False
        assert aqi["source_type"] == "hardware"
        assert aqi["is_stale"] is False
        assert aqi["raw_adc"] == 172.0
        assert aqi["derived_index"] == compute_mq135_aqi_metrics(172.0)["derived_index"]
        assert aqi["aqi_category"] == "Good"

        # Ammonia stays Prototype Data when no calibrated physical NH3 sensor exists
        nh3 = by_param["ammonia_ppm"]
        assert nh3["is_simulated"] is True
        assert nh3["source_type"] == "simulation"

    # Disconnected / Missing hardware + Prototype Mode OFF -> Unavailable
    monkeypatch.setattr(
        "backend.app.repositories.telemetry_repository.TelemetryRepository.get_latest",
        lambda self, farm_unit_id=None, species_id=None: [],
    )
    res_off = client.get("/api/v1/telemetry/latest?farm_unit_id=2&species_id=broiler_chicken&demo_mode=false")
    assert res_off.status_code == 200
    by_param_off = {r["parameter_id"]: r for r in res_off.json()["data"]["readings"]}
    assert by_param_off["air_quality_index"]["is_unavailable"] is True
    assert by_param_off["air_quality_index"]["numeric_value"] is None
    assert by_param_off["air_quality_index"]["aqi_category"] == "Unavailable"

    # Stale hardware + Prototype Mode OFF -> is_stale=True preserved
    stale_items = [
        LatestTelemetryItem(**{**item.model_dump(), "recorded_at": now - timedelta(minutes=15), "is_stale": True})
        for item in fresh_items
    ]
    monkeypatch.setattr(
        "backend.app.repositories.telemetry_repository.TelemetryRepository.get_latest",
        lambda self, farm_unit_id=None, species_id=None: list(stale_items) if farm_unit_id == 2 else [],
    )
    res_stale = client.get("/api/v1/telemetry/latest?farm_unit_id=2&species_id=turkey&demo_mode=false")
    assert res_stale.status_code == 200
    by_param_stale = {r["parameter_id"]: r for r in res_stale.json()["data"]["readings"]}
    assert by_param_stale["air_quality_index"]["is_stale"] is True
    assert by_param_stale["air_quality_index"]["raw_adc"] == 172.0
