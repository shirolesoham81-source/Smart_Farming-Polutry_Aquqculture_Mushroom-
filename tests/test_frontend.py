"""
Frontend Integration Tests
Tests static file serving, root overview route, domain routes, and asset availability.
"""
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_overview_page_loads_html():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "SmartFarm IoT" in response.text
    assert "Multi-Domain Executive Overview" in response.text


def test_overview_aliases_load():
    res_overview = client.get("/overview")
    assert res_overview.status_code == 200
    assert "SmartFarm IoT" in res_overview.text

    res_index = client.get("/index.html")
    assert res_index.status_code == 200
    assert "SmartFarm IoT" in res_index.text


def test_aquaculture_page_loads():
    response = client.get("/aquaculture")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "Aquaculture Sector" in response.text

    res_html = client.get("/aquaculture.html")
    assert res_html.status_code == 200
    assert "Aquaculture Sector" in res_html.text


def test_poultry_page_loads():
    response = client.get("/poultry")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "Poultry Sector" in response.text

    res_html = client.get("/poultry.html")
    assert res_html.status_code == 200
    assert "Poultry Sector" in res_html.text


def test_mushroom_page_loads():
    response = client.get("/mushroom")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "Mushroom Sector" in response.text

    res_html = client.get("/mushroom.html")
    assert res_html.status_code == 200
    assert "Mushroom Sector" in res_html.text


def test_static_css_and_js_assets_load():
    res_css = client.get("/css/style.css")
    assert res_css.status_code == 200
    assert "--bg:" in res_css.text and "--surface:" in res_css.text

    res_api = client.get("/js/api.js")
    assert res_api.status_code == 200
    assert "FarmAPIClient" in res_api.text

    res_charts = client.get("/js/charts.js")
    assert res_charts.status_code == 200
    assert "FarmChartsManager" in res_charts.text

    res_dash = client.get("/js/dashboard.js")
    assert res_dash.status_code == 200
    assert "FarmDashboardController" in res_dash.text

    res_vendor = client.get("/js/vendor/chart.umd.min.js")
    assert res_vendor.status_code == 200
    assert len(res_vendor.content) > 100000


def test_root_api_info_endpoint():
    response = client.get("/api")
    assert response.status_code == 200
    data = response.json()
    assert "version" in data
    assert data["documentation"] == "/docs"
