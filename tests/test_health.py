import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_check_returns_status():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] in ["healthy", "degraded"]
    assert "database" in data
    assert "status" in data["database"]
    assert data["database"]["engine"] == "mysql-8.0"
    # Verify no credentials leaked
    assert "password" not in str(data).lower()
    assert "secret" not in str(data).lower()
