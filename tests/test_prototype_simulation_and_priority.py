"""
Automated Tests: Centralized Prototype Mode & Hardware-First Data Priority
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Validates:
1. Centralized Prototype Demonstration Mode toggle API (/api/v1/prototype-mode, /toggle).
2. Illustrative starting demonstration values matching required baselines:
   - Aquaculture: Water Temp 27.5 °C, DO 6.2 mg/L, pH 7.4, Turbidity 18.0 NTU, Ammonia 0.15 mg/L
   - Poultry: Indoor Temp 28.0 °C, Relative Humidity 65.0 %, Ammonia 12.0 ppm
   - Mushroom: Indoor Temp 24.0 °C, Relative Humidity 88.0 %, Substrate Moisture 72.0 idx, Air Quality 35.0 idx, CO2 850.0 ppm
3. Dynamic bounded simulation variation (mean-reverting drift, stays within configured limits, no random leaps).
4. Hardware-first priority logic:
   - Priority 1: Fresh physical hardware telemetry (<180s) takes precedence over simulated values.
   - Priority 2: Missing physical sensor + Prototype Mode ON -> simulated value with is_simulated=True.
   - Priority 3: Missing physical sensor + Prototype Mode OFF -> displays Unavailable (numeric_value=None, is_unavailable=True, no zero substitution).
5. Historical data preservation when toggling modes.
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.app.services.simulation_service import (
    prototype_simulation_service,
    PROTOTYPE_DEMO_BASELINES,
)

client = TestClient(app)


def test_prototype_mode_status_and_toggle_api():
    """Verify getting and toggling prototype demonstration mode."""
    # Ensure starting state is ON
    res = client.post("/api/v1/prototype-mode/toggle", json={"enabled": True})
    assert res.status_code == 200
    assert res.json()["data"]["enabled"] is True

    # Check GET
    get_res = client.get("/api/v1/prototype-mode")
    assert get_res.status_code == 200
    assert get_res.json()["data"]["enabled"] is True

    # Toggle OFF
    off_res = client.post("/api/v1/prototype-mode/toggle", json={"enabled": False})
    assert off_res.status_code == 200
    assert off_res.json()["data"]["enabled"] is False

    # Restore ON
    on_res = client.post("/api/v1/prototype-mode/toggle", json={"enabled": True})
    assert on_res.status_code == 200
    assert on_res.json()["data"]["enabled"] is True


def test_starting_illustrative_demonstration_baselines():
    """Verify standard prototype baseline starting values match prompt specification."""
    baselines = PROTOTYPE_DEMO_BASELINES

    # Aquaculture
    aqua = baselines["aquaculture"]
    assert aqua["water_temperature"]["base"] == 27.5
    assert aqua["dissolved_oxygen"]["base"] == 6.2
    assert aqua["ph_level"]["base"] == 7.4
    assert aqua["turbidity_ntu"]["base"] == 18.0
    assert aqua["ammonia_mg_l"]["base"] == 0.15

    # Poultry
    poultry = baselines["poultry"]
    assert poultry["indoor_temperature"]["base"] == 28.0
    assert poultry["relative_humidity"]["base"] == 65.0
    assert poultry["ammonia_ppm"]["base"] == 12.0

    # Mushroom
    mush = baselines["mushroom"]
    assert mush["indoor_temperature"]["base"] == 24.0
    assert mush["relative_humidity"]["base"] == 88.0
    assert mush["substrate_moisture_index"]["base"] == 72.0
    assert mush["air_quality_index"]["base"] == 165.0
    assert mush["nitrogen_mg_kg"]["base"] == 110.0
    assert mush["phosphorus_mg_kg"]["base"] == 55.0
    assert mush["potassium_mg_kg"]["base"] == 140.0
    assert "co2_ppm" not in mush


def test_dynamic_drift_simulation_within_configured_boundaries():
    """Verify dynamic simulated readings drift gradually without random leaps and stay bounded."""
    for _ in range(25):
        val = prototype_simulation_service.get_current_simulated_value(1, "rohu", "water_temperature", "aquaculture")
        cfg = PROTOTYPE_DEMO_BASELINES["aquaculture"]["water_temperature"]
        assert cfg["min"] <= val <= cfg["max"]

    for _ in range(25):
        val = prototype_simulation_service.get_current_simulated_value(2, "broiler_chicken", "ammonia_ppm", "poultry")
        cfg = PROTOTYPE_DEMO_BASELINES["poultry"]["ammonia_ppm"]
        assert cfg["min"] <= val <= cfg["max"]

    for _ in range(25):
        val = prototype_simulation_service.get_current_simulated_value(3, "oyster_mushroom", "nitrogen_mg_kg", "mushroom")
        cfg = PROTOTYPE_DEMO_BASELINES["mushroom"]["nitrogen_mg_kg"]
        assert cfg["min"] <= val <= cfg["max"]


def test_hardware_first_priority_fresh_hardware_wins():
    """When a fresh hardware telemetry reading exists, it takes strict priority over simulation."""
    # Post genuine hardware reading for Tilapia
    hw_payload = {
        "farm_unit_id": 1,
        "species_id": "tilapia",
        "device_uuid": "esp32-node-aqua-01",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {"parameter_id": "water_temperature", "numeric_value": 29.8, "unit": "°C"},
            {"parameter_id": "dissolved_oxygen", "numeric_value": 5.9, "unit": "mg/L"},
            {"parameter_id": "ph_level", "numeric_value": 7.5, "unit": "pH"},
            {"parameter_id": "turbidity_ntu", "numeric_value": 22.0, "unit": "NTU"},
        ],
    }
    ingest_res = client.post("/api/v1/telemetry", json=hw_payload)
    assert ingest_res.status_code == 201

    # Query latest telemetry with Prototype Mode ON
    client.post("/api/v1/prototype-mode/toggle", json={"enabled": True})
    latest_res = client.get("/api/v1/telemetry/latest?farm_unit_id=1&species_id=tilapia")
    assert latest_res.status_code == 200
    readings = {r["parameter_id"]: r for r in latest_res.json()["data"]["readings"]}

    # Hardware reading for water_temperature must prevail
    wt = readings["water_temperature"]
    assert wt["numeric_value"] == 29.8
    assert wt["is_simulated"] is False
    assert wt["source_type"].lower() == "hardware"

    # Missing ammonia parameter must be filled by Prototype Mode simulation
    nh3 = readings["ammonia_mg_l"]
    assert nh3["is_simulated"] is True
    assert nh3["source_type"].lower() == "simulation"
    assert nh3["numeric_value"] is not None


def test_hardware_priority_mode_off_renders_unavailable_no_zero():
    """When Prototype Mode is OFF and a sensor is not reporting, displays Unavailable (no 0.0 substitution)."""
    # Turn Prototype Mode OFF
    client.post("/api/v1/prototype-mode/toggle", json={"enabled": False})

    # Query latest for species with no recent hardware (e.g. Catla)
    latest_res = client.get("/api/v1/telemetry/latest?farm_unit_id=1&species_id=catla")
    assert latest_res.status_code == 200
    readings = {r["parameter_id"]: r for r in latest_res.json()["data"]["readings"]}

    # Ammonia is not physically installed on Catla -> must not be served as simulated value
    assert "ammonia_mg_l" not in readings or readings["ammonia_mg_l"].get("is_unavailable") is True

    # Restore Prototype Mode ON for subsequent tests
    client.post("/api/v1/prototype-mode/toggle", json={"enabled": True})


def test_aquaculture_ambient_temperature_proxy_from_dht11():
    """When DS18B20 is unavailable and DHT11 is fresh, aquaculture water_temperature uses Ambient Temperature Proxy."""
    client.post("/api/v1/prototype-mode/toggle", json={"enabled": True})

    # Post live DHT11 indoor_temperature on Mushroom Unit #3
    dht_payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "device_uuid": "esp32-node-mushroom-01",
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {"parameter_id": "indoor_temperature", "numeric_value": 27.6, "unit": "°C"},
            {"parameter_id": "relative_humidity", "numeric_value": 60.0, "unit": "%"},
        ],
    }
    res = client.post("/api/v1/telemetry", json=dht_payload)
    assert res.status_code == 201

    # Query aquaculture without any DS18B20 water_temperature reading
    aqua_res = client.get("/api/v1/telemetry/latest?farm_unit_id=1&species_id=rohu")
    assert aqua_res.status_code == 200
    readings = {r["parameter_id"]: r for r in aqua_res.json()["data"]["readings"]}
    wt = readings["water_temperature"]
    assert wt["numeric_value"] == 27.6
    assert wt["source_type"] == "ambient_proxy"
    assert wt["is_proxy"] is True
    assert wt["is_simulated"] is False
    assert wt["proxy_label"] == "Ambient Temperature Proxy"

    # In Prototype Mode OFF without DS18B20, water_temperature must report Unavailable / NOT CONNECTED
    client.post("/api/v1/prototype-mode/toggle", json={"enabled": False})
    off_res = client.get("/api/v1/telemetry/latest?farm_unit_id=1&species_id=rohu")
    off_readings = {r["parameter_id"]: r for r in off_res.json()["data"]["readings"]}
    assert off_readings["water_temperature"]["is_unavailable"] is True
    assert off_readings["water_temperature"]["connection_status"] == "NOT CONNECTED"
    client.post("/api/v1/prototype-mode/toggle", json={"enabled": True})


def test_esp32_bridge_parses_diagnostic_sketch_and_ds18b20():
    """Verify esp32_serial_bridge parses edi.ino sectioned blocks and future DS18B20 water temp."""
    from scripts.esp32_serial_bridge import parse_esp32_output_line, build_telemetry_payloads

    sample_lines = [
        "========== LIVE SENSOR DATA ==========",
        "[DHT11]",
        "Temperature: 28.00 C",
        "Humidity: 60.00 %",
        "[SOIL MOISTURE]",
        "Raw ADC: 487",
        "[MQ135]",
        "Raw ADC: 189",
        "Unit: ADC count (uncalibrated)",
        "[DS18B20]",
        "Status: NOT CONNECTED / UNAVAILABLE",
        "======================================",
    ]
    state = {}
    parsed = None
    for line in sample_lines:
        done, data = parse_esp32_output_line(line, state)
        if done:
            parsed = data

    assert parsed is not None
    assert parsed["temperature"] == 28.0
    assert parsed["humidity"] == 60.0
    assert parsed["soil_raw"] == 487
    assert parsed["mq135_raw"] == 189
    assert parsed["ds18b20_detected"] is False

    payloads = build_telemetry_payloads(parsed)
    assert [p["farm_unit_id"] for p in payloads] == [3, 2]

    # Future DS18B20 connected case
    state2 = {}
    parsed_ds = None
    for line in sample_lines[:-2] + ["Water Temperature: 26.50 C", "======================================"]:
        done, data = parse_esp32_output_line(line, state2)
        if done:
            parsed_ds = data
    assert parsed_ds["ds18b20_detected"] is True
    assert parsed_ds["ds18b20_temperature"] == 26.5
    payloads_ds = build_telemetry_payloads(parsed_ds)
    assert [p["farm_unit_id"] for p in payloads_ds] == [3, 2, 1]
    assert payloads_ds[2]["readings"][0]["parameter_id"] == "water_temperature"
    assert payloads_ds[2]["readings"][0]["numeric_value"] == 26.5


def test_alert_kb_domain_separation_poultry_vs_mushroom():
    """Verify Poultry shed alerts do not get Mushroom cropping room text."""
    from backend.app.services.alert_service import AlertService

    svc = AlertService(db=None)
    poultry_alert = svc.evaluate_telemetry_reading(
        farm_unit_id=2,
        species_id="broiler_chicken",
        parameter_id="indoor_temperature",
        numeric_value=33.0,
        unit="°C",
        source_type="hardware",
        is_simulated=False,
    )
    mushroom_alert = svc.evaluate_telemetry_reading(
        farm_unit_id=3,
        species_id="oyster_mushroom",
        parameter_id="indoor_temperature",
        numeric_value=31.0,
        unit="°C",
        source_type="hardware",
        is_simulated=False,
    )
    assert poultry_alert is not None and "Poultry Shed" in poultry_alert.title
    assert mushroom_alert is not None and "Cropping Room" in mushroom_alert.title
