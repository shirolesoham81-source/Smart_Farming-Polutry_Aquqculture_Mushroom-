import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_get_dashboard_summary():
    response = client.get("/api/v1/dashboard/summary")
    assert response.status_code == 200
    res = response.json()
    assert res["success"] is True
    data = res["data"]
    assert "counts" in data
    assert "farm_units" in data
    assert data["counts"]["total_domains"] >= 3
    assert data["counts"]["total_species"] >= 12
    assert len(data["farm_units"]) >= 3
