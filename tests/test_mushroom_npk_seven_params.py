"""
Automated Tests: Mushroom 7-Parameter Update (Remove CO2 & DS18B20, Add NPK)
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming

Validates:
1. All 4 Mushroom species expose the exact 7 parameters:
   - indoor_temperature (°C)
   - relative_humidity (%)
   - substrate_moisture_index (index)
   - air_quality_index (index - MQ-135 prototype indicator + raw ADC)
   - nitrogen_mg_kg (mg/kg)
   - phosphorus_mg_kg (mg/kg)
   - potassium_mg_kg (mg/kg)
2. CO2 (co2_ppm) and DS18B20 (substrate_temperature) are absent from Mushroom
   species responses, latest telemetry, simulation baselines, suitability evaluation, and alert generation.
3. DS18B20 (water_temperature) support for Aquaculture & ESP32 bridge remains completely intact.
4. NPK validation, serial bridge forwarding (only when present), Hardware Live priority,
   Prototype Mode ON simulation, and Prototype Mode OFF Unavailable behavior.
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
from backend.app.services.telemetry_service import TelemetryService
from backend.app.services.simulation_service import prototype_simulation_service
from backend.app.services.alert_service import AlertService
from scripts.esp32_serial_bridge import parse_esp32_output_line, build_telemetry_payloads

client = TestClient(app)

EXPECTED_MUSHROOM_PARAMS = {
    "indoor_temperature",
    "relative_humidity",
    "substrate_moisture_index",
    "air_quality_index",
    "nitrogen_mg_kg",
    "phosphorus_mg_kg",
    "potassium_mg_kg",
}


def test_mushroom_all_four_species_seven_params_no_co2_no_ds18b20():
    """All 4 Mushroom species must expose the exact 7 parameters with zero CO2/DS18B20 thresholds."""
    mushroom_species = ["oyster_mushroom", "button_mushroom", "milky_mushroom", "shiitake"]
    for sp_id in mushroom_species:
        res = client.get(f"/api/v1/species/{sp_id}")
        assert res.status_code == 200
        data = res.json()["data"]
        assert set(data["available_parameters"]) == EXPECTED_MUSHROOM_PARAMS
        thresh_ids = {t["parameter_id"] for t in data["thresholds"]}
        assert thresh_ids == EXPECTED_MUSHROOM_PARAMS
        assert "co2_ppm" not in thresh_ids
        assert "substrate_temperature" not in thresh_ids


def test_mushroom_npk_validation_bounds(monkeypatch):
    """Hardware N, P, K readings validate configurable probe range (0-1999 mg/kg) and store cleanly."""
    svc = TelemetryService(db=None)

    bad_npk = TelemetryIngestPayload(
        farm_unit_id=3,
        species_id="oyster_mushroom",
        source_type="hardware",
        is_simulated=False,
        device_uuid="esp32-node-mushroom-01",
        readings=[SingleParameterReading(parameter_id="nitrogen_mg_kg", numeric_value=3500.0, unit="mg/kg")],
    )
    try:
        svc.process_telemetry_payload(bad_npk)
        assert False, "Expected ValueError when hardware NPK exceeds configured probe range"
    except ValueError as exc:
        assert "mg/kg" in str(exc)

    captured = []
    monkeypatch.setattr(svc.telemetry_repo, "save_readings", lambda recs: captured.extend(recs) or [])

    valid_npk = TelemetryIngestPayload(
        farm_unit_id=3,
        species_id="oyster_mushroom",
        source_type="hardware",
        is_simulated=False,
        device_uuid="esp32-node-mushroom-01",
        readings=[
            SingleParameterReading(parameter_id="nitrogen_mg_kg", numeric_value=112.0, unit="mg/kg"),
            SingleParameterReading(parameter_id="phosphorus_mg_kg", numeric_value=56.0, unit="mg/kg"),
            SingleParameterReading(parameter_id="potassium_mg_kg", numeric_value=144.0, unit="mg/kg"),
        ],
    )
    _, warnings = svc.process_telemetry_payload(valid_npk)
    assert len(captured) == 3
    assert {c["parameter_id"] for c in captured} == {"nitrogen_mg_kg", "phosphorus_mg_kg", "potassium_mg_kg"}
    assert all(c["unit"] == "mg/kg" for c in captured)
    assert warnings == []


def test_serial_bridge_omits_npk_by_default_and_forwards_when_present():
    """Without NPK sensor output, bridge omits N/P/K; when provided, routes to Mushroom Unit #3."""
    base_lines = [
        "========== LIVE SENSOR DATA ==========",
        "[DHT11]",
        "Temperature: 24.50 C",
        "Humidity: 86.00 %",
        "[SOIL MOISTURE]",
        "Raw ADC: 210",
        "[MQ135]",
        "Raw ADC: 260",
        "[DS18B20]",
        "Status: NOT CONNECTED / UNAVAILABLE",
        "======================================",
    ]
    state = {}
    parsed = None
    for ln in base_lines:
        done, data = parse_esp32_output_line(ln, state)
        if done:
            parsed = data
    assert parsed is not None
    payloads = build_telemetry_payloads(parsed)
    mush_params = {r["parameter_id"] for r in payloads[0]["readings"]}
    assert mush_params == {"indoor_temperature", "relative_humidity", "substrate_moisture_index", "air_quality_index"}
    assert "nitrogen_mg_kg" not in mush_params

    # Future physical NPK lines + DS18B20 connected (verify both Mushroom NPK and Aquaculture DS18B20 work together)
    npk_lines = base_lines[:-3] + [
        "[NPK]",
        "Nitrogen (N): 118 mg/kg",
        "Phosphorus (P): 58 mg/kg",
        "Potassium (K): 142 mg/kg",
        "[DS18B20]",
        "Water Temperature: 27.10 C",
        "======================================",
    ]
    state2 = {}
    parsed2 = None
    for ln in npk_lines:
        done, data = parse_esp32_output_line(ln, state2)
        if done:
            parsed2 = data
    payloads2 = build_telemetry_payloads(parsed2)
    by_unit = {p["farm_unit_id"]: {r["parameter_id"]: r for r in p["readings"]} for p in payloads2}
    assert by_unit[3]["nitrogen_mg_kg"]["numeric_value"] == 118.0
    assert by_unit[3]["phosphorus_mg_kg"]["numeric_value"] == 58.0
    assert by_unit[3]["potassium_mg_kg"]["numeric_value"] == 142.0
    assert by_unit[1]["water_temperature"]["numeric_value"] == 27.1


def test_mushroom_latest_telemetry_seven_params_live_prototype_unavailable_and_strips_removed(monkeypatch):
    """Verify Mushroom latest API returns strictly 7 params, strips legacy CO2/substrate_temp, and handles NPK modes."""
    now = datetime.now(timezone.utc)
    # Include legacy historical CO2/substrate_temp rows plus live ESP32 DHT11/Soil/MQ135
    db_items = [
        LatestTelemetryItem(
            farm_unit_id=3, species_id="oyster_mushroom", parameter_id="indoor_temperature",
            numeric_value=24.2, unit="°C", recorded_at=now - timedelta(seconds=10),
            source_type="hardware", is_simulated=False, data_quality="good", is_stale=False,
        ),
        LatestTelemetryItem(
            farm_unit_id=3, species_id="oyster_mushroom", parameter_id="relative_humidity",
            numeric_value=86.5, unit="%", recorded_at=now - timedelta(seconds=10),
            source_type="hardware", is_simulated=False, data_quality="good", is_stale=False,
        ),
        LatestTelemetryItem(
            farm_unit_id=3, species_id="oyster_mushroom", parameter_id="substrate_moisture_index",
            numeric_value=195.0, unit="index", recorded_at=now - timedelta(seconds=10),
            source_type="hardware", is_simulated=False, data_quality="good", is_stale=False,
        ),
        LatestTelemetryItem(
            farm_unit_id=3, species_id="oyster_mushroom", parameter_id="air_quality_index",
            numeric_value=260.0, unit="index", recorded_at=now - timedelta(seconds=10),
            source_type="hardware", is_simulated=False, data_quality="good", is_stale=False,
        ),
        # Legacy DB entries that MUST NOT leak back into Mushroom response
        LatestTelemetryItem(
            farm_unit_id=3, species_id="oyster_mushroom", parameter_id="co2_ppm",
            numeric_value=810.0, unit="ppm", recorded_at=now - timedelta(minutes=30),
            source_type="simulation", is_simulated=True, data_quality="good", is_stale=False,
        ),
        LatestTelemetryItem(
            farm_unit_id=3, species_id="oyster_mushroom", parameter_id="substrate_temperature",
            numeric_value=21.4, unit="°C", recorded_at=now - timedelta(minutes=30),
            source_type="simulation", is_simulated=True, data_quality="good", is_stale=False,
        ),
    ]

    monkeypatch.setattr(
        "backend.app.repositories.telemetry_repository.TelemetryRepository.get_latest",
        lambda self, farm_unit_id=None, species_id=None: list(db_items) if farm_unit_id == 3 else [],
    )
    monkeypatch.setattr(prototype_simulation_service, "is_demo_mode", lambda: True)

    # 1. Prototype Mode ON -> N, P, K are prototype simulated (never hardware-live); MQ-135 shows raw_adc & derived_index
    for sp_id in ["oyster_mushroom", "button_mushroom", "milky_mushroom", "shiitake"]:
        res = client.get(f"/api/v1/telemetry/latest?farm_unit_id=3&species_id={sp_id}")
        assert res.status_code == 200
        by_param = {r["parameter_id"]: r for r in res.json()["data"]["readings"]}
        assert set(by_param.keys()) == EXPECTED_MUSHROOM_PARAMS
        assert by_param["air_quality_index"]["raw_adc"] == 260.0
        assert by_param["air_quality_index"]["derived_index"] is not None
        assert by_param["air_quality_index"]["is_simulated"] is False
        for npk_key in ("nitrogen_mg_kg", "phosphorus_mg_kg", "potassium_mg_kg"):
            assert by_param[npk_key]["is_simulated"] is True
            assert by_param[npk_key]["source_type"] == "simulation"
            assert by_param[npk_key]["unit"] == "mg/kg"

    # 2. Prototype Mode OFF -> Missing NPK displays cleanly as Unavailable
    res_off = client.get("/api/v1/telemetry/latest?farm_unit_id=3&species_id=oyster_mushroom&demo_mode=false")
    assert res_off.status_code == 200
    by_param_off = {r["parameter_id"]: r for r in res_off.json()["data"]["readings"]}
    for npk_key in ("nitrogen_mg_kg", "phosphorus_mg_kg", "potassium_mg_kg"):
        assert by_param_off[npk_key]["is_unavailable"] is True
        assert by_param_off[npk_key]["numeric_value"] is None


def test_mushroom_alerts_ignore_co2_and_evaluate_npk():
    """CO2/substrate_temperature must never generate Mushroom alerts; NPK configurable thresholds work."""
    svc = AlertService(db=None)
    assert svc.evaluate_telemetry_reading(3, "oyster_mushroom", "co2_ppm", 5000.0, "ppm") is None
    assert svc.evaluate_telemetry_reading(3, "oyster_mushroom", "substrate_temperature", 45.0, "°C") is None

    low_n = svc.evaluate_telemetry_reading(
        3, "oyster_mushroom", "nitrogen_mg_kg", settings.NPK_N_CRITICAL_LOW - 2.0, "mg/kg",
        source_type="hardware", is_simulated=False,
    )
    assert low_n is not None
    assert low_n.parameter_id == "nitrogen_mg_kg"
    assert low_n.domain_code == "mushroom"
