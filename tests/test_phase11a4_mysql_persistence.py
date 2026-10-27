"""
Phase 11A.4 — Automated MySQL Hardware Telemetry Persistence Tests
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Validates:
1. Actual database connection status and storage mode reporting (/api/v1/health).
2. Live hardware telemetry ingestion (source_type="hardware", is_simulated=false).
3. Realistic parameters for DHT11 (temp & RH), Soil Moisture (index), and MQ-135 (index).
4. Omission of unavailable DS18B20 (no fabricated zero or placeholder values).
5. Retrieval through telemetry latest and history endpoints with storage_mode="persistent_mysql".
6. Persistence across simulated server restart (clearing _IN_MEMORY_TELEMETRY and querying fresh session).
7. Ingestion idempotency (preventing duplicate rows in MySQL on network retries).
8. Strict, isolated cleanup of only the records created by this fixture.
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.main import app
from backend.app.core.config import settings
from backend.app.core.database import check_database_connection, get_engine, get_session_factory
from backend.app.repositories.telemetry_repository import TelemetryRepository, _IN_MEMORY_TELEMETRY

client = TestClient(app)


@pytest.fixture(scope="module")
def mysql_connection_check():
    """Verify MySQL 8.0 connectivity before running live persistence tests."""
    is_connected, msg = check_database_connection()
    if not is_connected:
        pytest.skip(f"MySQL 8.0 is not available ({msg}). Skipping live MySQL persistence tests.")
    return True


@pytest.fixture
def hardware_telemetry_fixture(mysql_connection_check):
    """
    Manages isolated test records for hardware telemetry persistence.
    Tracks created IDs and deletes ONLY those records during teardown.
    Never alters, truncates, or deletes any existing project data.
    """
    created_ids = []
    yield created_ids

    # Teardown: Clean up only the specific records created by this fixture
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
                print(f"[WARN] Fixture cleanup warning: {e}")


def test_actual_database_storage_mode(mysql_connection_check):
    """Verify that the health check accurately reports MySQL connection and persistence."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "healthy"
    assert data["storage_mode"] == "persistent_mysql"
    assert data["is_persistent"] is True
    assert data["database"]["status"] == "connected"
    assert data["database"]["engine"] == "mysql-8.0"
    assert data["database"]["database"] == settings.DB_NAME

    # Ensure no credentials leaked in response
    assert settings.DB_PASSWORD not in str(data)


def test_hardware_telemetry_mysql_ingestion_and_persistence(hardware_telemetry_fixture):
    """
    Submits a hardware batch payload with realistic sensor readings.
    Verifies that records are committed to MySQL telemetry_readings table.
    """
    test_ts = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(minutes=1)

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
                "numeric_value": 23.40,
                "unit": "°C",
                "data_quality": "good",
            },
            {
                "parameter_id": "relative_humidity",
                "numeric_value": 86.50,
                "unit": "%",
                "data_quality": "good",
            },
            {
                "parameter_id": "substrate_moisture_index",
                "numeric_value": 68.20,
                "unit": "index",
                "data_quality": "good",
            },
            {
                "parameter_id": "air_quality_index",
                "numeric_value": 112.00,
                "unit": "index",
                "data_quality": "good",
            },
        ],
    }

    # 1. Post to ingestion endpoint
    response = client.post("/api/v1/telemetry", json=payload)
    assert response.status_code == 201
    res_data = response.json()
    assert res_data["success"] is True
    assert len(res_data["data"]) == 4

    created_records = res_data["data"]
    for rec in created_records:
        assert rec["source_type"] == "hardware"
        assert rec["is_simulated"] is False
        assert rec["id"] is not None
        hardware_telemetry_fixture.append(rec["id"])

    # 2. Verify DS18B20 omission (neither water_temperature nor substrate_temperature present)
    param_ids = [r["parameter_id"] for r in created_records]
    assert "water_temperature" not in param_ids
    assert "substrate_temperature" not in param_ids

    # 3. Verify MySQL database table directly contains the records
    engine = get_engine()
    with engine.connect() as conn:
        db_rows = conn.execute(
            text(
                "SELECT id, parameter_id, numeric_value, unit, source_type, is_simulated "
                "FROM telemetry_readings WHERE id IN :ids ORDER BY id ASC"
            ),
            {"ids": tuple(hardware_telemetry_fixture)},
        ).fetchall()

        assert len(db_rows) == 4
        db_map = {row[1]: row for row in db_rows}

        assert "indoor_temperature" in db_map
        assert float(db_map["indoor_temperature"][2]) == 23.40
        assert db_map["indoor_temperature"][4] == "hardware"
        assert bool(db_map["indoor_temperature"][5]) is False

        assert "relative_humidity" in db_map
        assert float(db_map["relative_humidity"][2]) == 86.50
        assert db_map["relative_humidity"][3] == "%"

        assert "substrate_moisture_index" in db_map
        assert float(db_map["substrate_moisture_index"][2]) == 68.20
        assert db_map["substrate_moisture_index"][3] == "index"

        assert "air_quality_index" in db_map
        assert float(db_map["air_quality_index"][2]) == 112.00
        assert db_map["air_quality_index"][3] == "index"


def test_hardware_telemetry_api_retrieval(hardware_telemetry_fixture):
    """
    Submits hardware telemetry and verifies retrieval through /latest and /history API endpoints.
    Verifies that storage_mode is reported as 'persistent_mysql'.
    """
    test_ts = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(minutes=2)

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
                "numeric_value": 24.10,
                "unit": "°C",
                "data_quality": "good",
            },
            {
                "parameter_id": "relative_humidity",
                "numeric_value": 85.00,
                "unit": "%",
                "data_quality": "good",
            },
        ],
    }

    res_post = client.post("/api/v1/telemetry", json=payload)
    assert res_post.status_code == 201
    for r in res_post.json()["data"]:
        hardware_telemetry_fixture.append(r["id"])

    # 1. Query latest API (test_ts is newest, so it should be returned in latest)
    res_latest = client.get("/api/v1/telemetry/latest", params={"farm_unit_id": 3, "species_id": "oyster_mushroom"})
    assert res_latest.status_code == 200
    latest_data = res_latest.json()["data"]
    readings_map = {r["parameter_id"]: r for r in latest_data["readings"]}

    assert "indoor_temperature" in readings_map
    assert readings_map["indoor_temperature"]["numeric_value"] == 24.10
    assert readings_map["indoor_temperature"]["source_type"] == "hardware"
    assert readings_map["indoor_temperature"]["is_simulated"] is False

    assert "relative_humidity" in readings_map
    assert readings_map["relative_humidity"]["numeric_value"] == 85.00
    assert readings_map["relative_humidity"]["source_type"] == "hardware"

    # 2. Query history API with limit=100
    res_history = client.get(
        "/api/v1/telemetry/history",
        params={
            "farm_unit_id": 3,
            "species_id": "oyster_mushroom",
            "parameter_id": "indoor_temperature",
            "limit": 100,
        },
    )
    assert res_history.status_code == 200
    hist = res_history.json()["data"]
    assert hist["storage_mode"] == "persistent_mysql"
    assert hist["total_count"] > 0
    assert any(h["id"] in hardware_telemetry_fixture for h in hist["readings"])


def test_persistence_across_simulated_restart_and_fresh_session(hardware_telemetry_fixture):
    """
    Ingests a hardware record, completely clears the in-memory cache,
    and proves that a fresh application client and new DB session can retrieve it from MySQL.
    """
    test_ts = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(minutes=3)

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
                "numeric_value": 25.60,
                "unit": "°C",
                "data_quality": "good",
            }
        ],
    }

    res_post = client.post("/api/v1/telemetry", json=payload)
    assert res_post.status_code == 201
    saved_id = res_post.json()["data"][0]["id"]
    hardware_telemetry_fixture.append(saved_id)

    # Simulate complete server restart: purge in-memory cache deque
    _IN_MEMORY_TELEMETRY.clear()
    assert len(_IN_MEMORY_TELEMETRY) == 0

    # 1. Query directly via fresh SQLAlchemy DB session to verify on-disk MySQL persistence
    session_factory = get_session_factory()
    assert session_factory is not None
    with session_factory() as db_session:
        repo = TelemetryRepository(db=db_session)
        latest_readings = repo.get_latest(farm_unit_id=3, species_id="oyster_mushroom")
        temp_item = next((r for r in latest_readings if r.parameter_id == "indoor_temperature"), None)
        assert temp_item is not None
        assert float(temp_item.numeric_value) == 25.60
        assert temp_item.source_type == "hardware"
        assert temp_item.is_simulated is False

    # 2. Query via fresh TestClient instance through FastAPI history API
    fresh_client = TestClient(app)
    res_fresh = fresh_client.get(
        "/api/v1/telemetry/history",
        params={
            "farm_unit_id": 3,
            "species_id": "oyster_mushroom",
            "parameter_id": "indoor_temperature",
            "limit": 100,
        },
    )
    assert res_fresh.status_code == 200
    fresh_hist = res_fresh.json()["data"]
    assert fresh_hist["storage_mode"] == "persistent_mysql"
    found = [h for h in fresh_hist["readings"] if h["id"] == saved_id]
    assert len(found) == 1
    assert found[0]["numeric_value"] == 25.60
    assert found[0]["source_type"] == "hardware"
    assert found[0]["is_simulated"] is False


def test_mysql_idempotency_prevents_duplicate_rows(hardware_telemetry_fixture):
    """
    Submitting the exact same hardware telemetry reading twice (simulating Wi-Fi retry)
    must return the existing record and not create duplicate rows in MySQL.
    """
    test_ts = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(minutes=4)

    payload = {
        "farm_unit_id": 3,
        "species_id": "oyster_mushroom",
        "device_uuid": "esp32-node-mushroom-01",
        "recorded_at": test_ts.isoformat(),
        "source_type": "hardware",
        "is_simulated": False,
        "readings": [
            {
                "parameter_id": "air_quality_index",
                "numeric_value": 118.00,
                "unit": "index",
                "data_quality": "good",
            }
        ],
    }

    # First submission
    res1 = client.post("/api/v1/telemetry", json=payload)
    assert res1.status_code == 201
    id1 = res1.json()["data"][0]["id"]
    hardware_telemetry_fixture.append(id1)

    # Second submission with identical timestamp and parameters
    res2 = client.post("/api/v1/telemetry", json=payload)
    assert res2.status_code == 201
    id2 = res2.json()["data"][0]["id"]

    # Must return identical record ID without generating a second row
    assert id1 == id2

    # Verify directly in MySQL table that only one row exists for this timestamp
    engine = get_engine()
    with engine.connect() as conn:
        count = conn.execute(
            text(
                "SELECT COUNT(*) FROM telemetry_readings "
                "WHERE farm_unit_id = 3 AND parameter_id = 'air_quality_index' AND recorded_at = :ts"
            ),
            {"ts": test_ts},
        ).scalar()
        assert count == 1
