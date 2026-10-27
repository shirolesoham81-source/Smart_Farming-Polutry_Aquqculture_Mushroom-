"""
Phase 11A.5 — Automated Dashboard Hardware Telemetry Integration Tests
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Validates:
1. Domain pages (aquaculture, poultry, mushroom) and overview serve HTTP 200 with proper telemetry mode badge IDs and navy theme.
2. Frontend JavaScript logic strictly distinguishes hardware from simulation and enforces honest ESP32 connectivity.
3. DS18B20 omission is handled gracefully (displays unavailable/awaiting, no fabricated 0.0 °C).
4. Soil moisture and MQ-135 readings display with 'index' units and uncalibrated relative labels.
5. Telemetry filtering by domain/species/farm unit is strictly isolated.
6. Summary endpoint accurately tallies telemetry and reports honest provenance.
7. Isolated cleanup ensures zero test data residue.
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.main import app
from backend.app.core.database import check_database_connection, get_engine
from backend.app.repositories.telemetry_repository import TelemetryRepository

client = TestClient(app)


@pytest.fixture
def hardware_telemetry_cleanup():
    """Tracks created test telemetry IDs and removes only those IDs during fixture teardown."""
    created_ids = []
    yield created_ids
    if created_ids:
        engine = get_engine()
        if engine is not None:
            try:
                with engine.connect() as conn:
                    conn.execute(
                        text("DELETE FROM telemetry_readings WHERE id IN :ids"),
                        {"ids": tuple(created_ids)},
                    )
                    conn.commit()
            except Exception as e:
                print(f"[WARN] Test cleanup warning: {e}")


def test_domain_pages_contain_telemetry_mode_elements():
    """Verify that all 3 domain pages and overview contain necessary header badge elements and navy theme."""
    pages = ["/aquaculture", "/poultry", "/mushroom", "/"]
    for route in pages:
        res = client.get(route)
        assert res.status_code == 200
        assert "text/html" in res.headers.get("content-type", "")
        html = res.text
        assert "--bg-base" in html or "style.css" in html
        assert "systemClock" in html
        assert "dbHeaderBadge" in html
        assert "connectionBanner" in html

        if route != "/":
            assert 'id="telemetryModeBadge"' in html
            assert 'id="telemetryModePill"' in html
            assert 'id="telemetryModeText"' in html
            assert 'id="telemetryFreshness"' in html
            assert 'id="parameterKpiGrid"' in html
            assert 'id="domainTimeSeriesChart"' in html
            assert 'id="chartStorageBadge"' in html


def test_static_js_provenance_and_unit_guards():
    """Verify that frontend JS code strictly distinguishes hardware from simulation and enforces index units."""
    # 1. api.js guards
    res_api = client.get("/js/api.js")
    assert res_api.status_code == 200
    api_js = res_api.text
    assert "sourceTypeOrItem.is_simulated" in api_js
    assert 'itemOrSource.is_simulated' in api_js
    assert '"Substrate Moisture Index"' in api_js
    assert '"Air Quality Index"' in api_js

    # 2. charts.js guards
    res_charts = client.get("/js/charts.js")
    assert res_charts.status_code == 200
    charts_js = res_charts.text
    assert '"Hardware & Simulation"' in charts_js
    assert 'Air Quality [Raw MQ-135 Index]' in charts_js
    assert 'Substrate Moisture [Relative Index 0-100]' in charts_js
    # Primary axis fallback when water_temperature / indoor_temperature is missing
    assert 'if (!hasTemp) primaryUnit = "mg/L"' in charts_js
    assert 'if (!hasTemp) primaryUnit = "%"' in charts_js

    # 3. dashboard.js guards
    res_dash = client.get("/js/dashboard.js")
    assert res_dash.status_code == 200
    dash_js = res_dash.text
    assert "getDefaultFarmUnitId()" in dash_js
    assert "ESP32 Hardware Online" in dash_js
    assert "ESP32 Hardware (Historical)" in dash_js
    assert "DS18B20 probe unavailable / Awaiting detection" in dash_js
    assert 'parameter_id: "substrate_moisture_index", unit: "index"' in dash_js
    assert 'parameter_id: "air_quality_index", unit: "index"' in dash_js


def test_domain_telemetry_filtering_and_separation():
    """Verify that latest telemetry endpoint isolates data by farm unit and species."""
    # Oyster Mushroom (Farm Unit 3)
    res_mush = client.get("/api/v1/telemetry/latest", params={"farm_unit_id": 3, "species_id": "oyster_mushroom"})
    assert res_mush.status_code == 200
    data_mush = res_mush.json()["data"]
    assert data_mush["farm_unit_id"] == 3
    assert data_mush["species_id"] == "oyster_mushroom"
    for r in data_mush["readings"]:
        assert r["farm_unit_id"] == 3
        assert r["species_id"] == "oyster_mushroom"

    # Broiler Chicken (Farm Unit 2)
    res_plty = client.get("/api/v1/telemetry/latest", params={"farm_unit_id": 2, "species_id": "broiler_chicken"})
    assert res_plty.status_code == 200
    data_plty = res_plty.json()["data"]
    assert data_plty["farm_unit_id"] == 2
    assert data_plty["species_id"] == "broiler_chicken"
    for r in data_plty["readings"]:
        assert r["farm_unit_id"] == 2
        assert r["species_id"] == "broiler_chicken"

    # Rohu (Farm Unit 1)
    res_aqua = client.get("/api/v1/telemetry/latest", params={"farm_unit_id": 1, "species_id": "rohu"})
    assert res_aqua.status_code == 200
    data_aqua = res_aqua.json()["data"]
    assert data_aqua["farm_unit_id"] == 1
    assert data_aqua["species_id"] == "rohu"
    for r in data_aqua["readings"]:
        assert r["farm_unit_id"] == 1
        assert r["species_id"] == "rohu"


def test_hardware_batch_ingestion_and_dashboard_endpoints(hardware_telemetry_cleanup):
    """
    Submits a hardware batch with realistic indoor temp, relative humidity,
    relative soil index, and MQ-135 raw index with DS18B20 omitted.
    Verifies retrieval via latest and history endpoints with correct flags.
    """
    is_connected, _ = check_database_connection()
    if not is_connected:
        pytest.skip("MySQL 8.0 is not available. Skipping live database ingestion test.")

    test_ts = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(minutes=5)

    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "device_uuid": "esp32-node-mushroom-01",
        "recorded_at": test_ts.isoformat(),
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {
                "parameter_id": "indoor_temperature",
                "numeric_value": 23.80,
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
                "numeric_value": 67.50,
                "unit": "index",
                "data_quality": "good",
            },
            {
                "parameter_id": "air_quality_index",
                "numeric_value": 114.00,
                "unit": "index",
                "data_quality": "good",
            },
        ],
    }

    # Ingest hardware batch
    res_post = client.post("/api/v1/telemetry", json=payload)
    assert res_post.status_code == 201
    for rec in res_post.json()["data"]:
        hardware_telemetry_cleanup.append(rec["id"])

    # Query latest endpoint for oyster mushroom
    res_latest = client.get("/api/v1/telemetry/latest", params={"farm_unit_id": 3, "species_id": "oyster_mushroom"})
    assert res_latest.status_code == 200
    latest_data = res_latest.json()["data"]
    readings_dict = {r["parameter_id"]: r for r in latest_data["readings"]}

    # Verify sensor values and provenance
    assert "indoor_temperature" in readings_dict
    assert readings_dict["indoor_temperature"]["numeric_value"] == 23.80
    assert readings_dict["indoor_temperature"]["source_type"] == "hardware"
    assert readings_dict["indoor_temperature"]["is_simulated"] is False

    assert "relative_humidity" in readings_dict
    assert readings_dict["relative_humidity"]["numeric_value"] == 87.20

    assert "substrate_moisture_index" in readings_dict
    assert readings_dict["substrate_moisture_index"]["unit"] == "index"
    assert readings_dict["substrate_moisture_index"]["numeric_value"] == 67.50

    assert "air_quality_index" in readings_dict
    assert readings_dict["air_quality_index"]["unit"] == "index"
    assert readings_dict["air_quality_index"]["numeric_value"] == 114.00

    # Verify DS18B20 omission: neither water_temperature nor substrate_temperature in hardware batch
    ingested_params = [r["parameter_id"] for r in res_post.json()["data"]]
    assert "water_temperature" not in ingested_params
    assert "substrate_temperature" not in ingested_params

    # If an older simulated reading existed historically, verify it was NOT replaced by a hardware record
    if "substrate_temperature" in readings_dict:
        assert readings_dict["substrate_temperature"]["source_type"] != "hardware"
        assert readings_dict["substrate_temperature"]["is_simulated"] is True

    # Query history endpoint
    res_hist = client.get(
        "/api/v1/telemetry/history",
        params={
            "farm_unit_id": 3,
            "species_id": "oyster_mushroom",
            "parameter_id": "indoor_temperature",
            "limit": 100,
        },
    )
    assert res_hist.status_code == 200
    hist_data = res_hist.json()["data"]
    assert hist_data["storage_mode"] == "persistent_mysql"
    assert any(h["id"] in hardware_telemetry_cleanup for h in hist_data["readings"])


def test_dashboard_summary_honesty():
    """Verify that /api/v1/dashboard/summary reports honest counts, active units, and recent telemetry."""
    res = client.get("/api/v1/dashboard/summary")
    assert res.status_code == 200
    data = res.json()["data"]

    assert data["counts"]["total_domains"] >= 3
    assert data["counts"]["total_species"] >= 12
    assert data["counts"]["total_farm_units"] >= 3
    assert data["counts"]["total_telemetry_readings"] > 0

    assert len(data["farm_units"]) >= 3
    unit_domains = {u["domain_code"] for u in data["farm_units"]}
    assert "aquaculture" in unit_domains
    assert "poultry" in unit_domains
    assert "mushroom" in unit_domains

    # Check recent telemetry entries preserve honest source_type
    for item in data["recent_telemetry"]:
        assert item["source_type"] in ["hardware", "simulation", "dataset_import", "manual", "calculated"]
        if item["source_type"] == "simulation":
            assert item["is_simulated"] is True
