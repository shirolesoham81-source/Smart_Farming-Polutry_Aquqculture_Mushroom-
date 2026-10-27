"""
MySQL Persistence & Data Integrity Regression Test Suite
Validates database connection configuration, credential safety, health check reporting,
graceful memory fallback, and real MySQL persistence across simulated application restart.
"""
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from backend.main import app
from backend.app.core.config import settings
from backend.app.core.database import check_database_connection, get_engine, get_session_factory
from backend.app.repositories.telemetry_repository import TelemetryRepository, _IN_MEMORY_TELEMETRY
from sqlalchemy import text

client = TestClient(app)


def test_database_connection_configuration():
    """Verify that SQLAlchemy connection URL is constructed safely with URL.create()."""
    url = settings.sync_database_url
    assert "mysql+pymysql://" in url
    assert settings.DB_USER in url
    assert settings.DB_NAME in url
    # Ensure host is localhost or 127.0.0.1 without corrupted host parsing
    assert "@localhost" in url or "@127.0.0.1" in url


def test_safe_behavior_when_mysql_unavailable():
    """Verify safe fallback and clean error reporting without credential leakage."""
    is_connected, msg = check_database_connection()
    assert isinstance(is_connected, bool)
    assert isinstance(msg, str)
    assert settings.DB_PASSWORD not in msg
    assert "password" not in msg.lower() or "using password" in msg.lower() or "check credentials" in msg.lower()


def test_health_endpoint_reports_correct_storage_status():
    """Verify /api/v1/health storage_mode and is_persistent contract."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()

    assert "storage_mode" in data
    assert "is_persistent" in data
    assert data["storage_mode"] in ["persistent_mysql", "ephemeral_memory"]

    if data["is_persistent"]:
        assert data["storage_mode"] == "persistent_mysql"
        assert data["database"]["status"] == "connected"
    else:
        assert data["storage_mode"] == "ephemeral_memory"
        assert data["database"]["status"] == "disconnected"

    # Strict credential leak assertion
    assert settings.DB_PASSWORD not in str(data)
    assert "password" not in str(data).lower()


def test_no_credential_leakage_in_error_responses():
    """Verify that simulated 422, 404, or internal responses never echo DB credentials."""
    res_404 = client.get("/api/v1/nonexistent-route")
    assert settings.DB_PASSWORD not in res_404.text

    res_422 = client.post("/api/v1/telemetry", json={})
    assert settings.DB_PASSWORD not in res_422.text


def test_real_mysql_persistence_and_restart_survival():
    """
    Integration test: Verifies that when MySQL is connected, telemetry records
    are committed to MySQL 8.0, and remain recoverable even when in-memory cache is purged.
    """
    is_connected, _ = check_database_connection()
    if not is_connected:
        pytest.skip("MySQL is not yet provisioned or running. Skipping live persistence verification.")

    session_factory = get_session_factory()
    assert session_factory is not None

    db = session_factory()
    repo = TelemetryRepository(db=db)

    unique_ts = datetime.now(timezone.utc)
    unique_val = 14.75

    # 1. Ingest test record for broiler_chicken on farm_unit_id=2
    records = [{
        "farm_unit_id": 2,
        "species_id": "broiler_chicken",
        "recorded_at": unique_ts,
        "parameter_id": "ammonia_ppm",
        "numeric_value": unique_val,
        "unit": "ppm",
        "source_type": "simulation",
        "is_simulated": True,
        "data_quality": "good",
    }]

    saved = repo.save_readings(records)
    assert len(saved) == 1
    record_id = saved[0].id
    db.close()

    try:
        # 2. Query MySQL directly to prove persistence in database table
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute(
                text("SELECT numeric_value, is_simulated FROM telemetry_readings WHERE id = :id"),
                {"id": record_id}
            ).fetchone()
            assert result is not None
            assert float(result[0]) == unique_val
            assert bool(result[1]) is True

        # 3. Simulate Complete Server Restart by clearing in-memory ring-buffer
        _IN_MEMORY_TELEMETRY.clear()

        # 4. Open fresh session and retrieve from MySQL
        new_db = session_factory()
        new_repo = TelemetryRepository(db=new_db)

        latest = new_repo.get_latest(farm_unit_id=2, species_id="broiler_chicken")
        matched = [r for r in latest if r.parameter_id == "ammonia_ppm"]
        assert len(matched) > 0
        assert float(matched[0].numeric_value) == unique_val
        assert matched[0].is_simulated is True

        history, total = new_repo.get_history(farm_unit_id=2, species_id="broiler_chicken", parameter_id="ammonia_ppm")
        assert total > 0
        assert any(h.id == record_id for h in history)

        new_db.close()
    finally:
        # Strict isolated teardown: delete the test record created
        engine = get_engine()
        if engine is not None:
            with engine.connect() as conn:
                conn.execute(text("DELETE FROM telemetry_readings WHERE id = :id"), {"id": record_id})
                conn.commit()

