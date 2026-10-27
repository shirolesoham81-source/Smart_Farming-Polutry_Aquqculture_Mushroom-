import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_list_domains_returns_three_domains():
    response = client.get("/api/v1/domains")
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["success"] is True
    domains = res_data["data"]
    assert len(domains) == 3
    codes = [d["code"] for d in domains]
    assert "aquaculture" in codes
    assert "poultry" in codes
    assert "mushroom" in codes
