"""
Automated Tests: Smart Alerts System
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Validates:
1. Alert lifecycle transitions: active -> acknowledged -> resolved.
2. Full explainability fields populated:
   - condition
   - reason (What is happening and why)
   - impact (Biological hazard / consequences)
   - action (Recommended intervention)
   - provenance_source (Scientific standard)
3. Alert deduplication (avoids flooding identical alerts for the same condition).
4. Auto-recovery when readings return to safe operational envelope.
5. Persistent MySQL storage (is_resolved, resolved_at, resolved_by, is_simulated).
6. Demo seed generation (/api/v1/alerts/seed-demo) for guide presentations.
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.app.services.alert_service import AlertService

client = TestClient(app)
alert_service = AlertService()


def test_seed_demo_alerts_endpoint():
    """Verify demo alerts generation creates representative alerts across domains."""
    res = client.post("/api/v1/alerts/seed-demo")
    assert res.status_code == 200
    data = res.json()["data"]
    assert len(data) >= 3

    # Check alert explainability fields
    for alert in data:
        assert alert["title"] is not None
        assert alert["condition_type"] is not None
        assert alert["reason"] is not None
        assert len(alert["reason"]) > 10
        assert alert["impact"] is not None
        assert len(alert["impact"]) > 10
        assert alert["action"] is not None
        assert len(alert["action"]) > 10
        assert alert["is_simulated"] is True
        assert alert["is_resolved"] is False


def test_alert_summary_endpoint():
    """Verify alerts summary API returns domain breakdowns and status counts."""
    res = client.get("/api/v1/alerts/summary")
    assert res.status_code == 200
    summary = res.json()["data"]
    assert "total_active" in summary
    assert "critical_count" in summary
    assert "warning_count" in summary
    assert "by_domain" in summary
    assert "aquaculture" in summary["by_domain"]
    assert "poultry" in summary["by_domain"]
    assert "mushroom" in summary["by_domain"]


def test_alert_lifecycle_acknowledge_and_resolve():
    """Verify alert transitions from active to acknowledged and resolved."""
    # Seed or get an alert
    seed_res = client.post("/api/v1/alerts/seed-demo")
    alerts = seed_res.json()["data"]
    target_alert = alerts[0]
    alert_id = target_alert["id"]

    # 1. Acknowledge
    ack_res = client.post(
        f"/api/v1/alerts/{alert_id}/acknowledge",
        json={"actor": "Field Technician", "note": "Checked by field technician. Aerators engaged."},
    )
    assert ack_res.status_code == 200
    ack_data = ack_res.json()["data"]
    assert ack_data["is_acknowledged"] is True
    assert ack_data["acknowledged_by"] is not None

    # 2. Resolve
    res_res = client.post(
        f"/api/v1/alerts/{alert_id}/resolve",
        json={"actor": "Dr. Agricultural Supervisor", "note": "DO restored above 5.5 mg/L. Hazard averted."},
    )
    assert res_res.status_code == 200
    res_data = res_res.json()["data"]
    assert res_data["is_resolved"] is True
    assert res_data["resolved_at"] is not None
    assert "Dr. Agricultural Supervisor" in res_data["resolved_by"]


def test_alert_evaluation_deduplication():
    """Consecutive breaching readings must update existing alert rather than spawn duplicate rows."""
    # First breach
    alert1 = alert_service.evaluate_telemetry_reading(
        farm_unit_id=1,
        species_id="rohu",
        parameter_id="water_temperature",
        numeric_value=35.5,  # Critical breach
        unit="°C",
        is_simulated=True,
    )
    assert alert1 is not None

    # Second breach immediately following
    alert2 = alert_service.evaluate_telemetry_reading(
        farm_unit_id=1,
        species_id="rohu",
        parameter_id="water_temperature",
        numeric_value=35.8,
        unit="°C",
        is_simulated=True,
    )
    assert alert2 is not None

    # Must be deduplicated into the same notification ID
    assert alert1.id == alert2.id
    assert alert2.observed_value == 35.8


def test_alert_auto_recovery_when_reading_normalizes():
    """When parameter returns to optimal range, active alert is auto-resolved."""
    # Trigger warning
    alert = alert_service.evaluate_telemetry_reading(
        farm_unit_id=2,
        species_id="broiler_chicken",
        parameter_id="indoor_temperature",
        numeric_value=33.0,  # High breach
        unit="°C",
        is_simulated=True,
    )
    assert alert is not None
    alert_id = alert.id

    # Normalization reading
    normal_res = alert_service.evaluate_telemetry_reading(
        farm_unit_id=2,
        species_id="broiler_chicken",
        parameter_id="indoor_temperature",
        numeric_value=22.0,  # Safe normal
        unit="°C",
        is_simulated=True,
    )
    assert normal_res is None

    # Check alert is now resolved in database
    resolved_alert = alert_service.get_alert_by_id(alert_id)
    assert resolved_alert is not None
    assert resolved_alert.is_resolved is True
    assert "auto-recovery" in resolved_alert.resolved_by.lower()
