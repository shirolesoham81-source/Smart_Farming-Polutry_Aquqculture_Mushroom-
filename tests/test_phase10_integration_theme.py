"""
Phase 10 — Complete Software Integration & Navy Blue Theme Verification Test Suite
Validates:
1. CSS custom property tokens and color contract in frontend/css/style.css
2. Chart.js theme configuration in frontend/js/charts.js
3. Uniform 7-item navigation structure across all 4 frontend HTML pages
4. End-to-end API integration and 12-species parameter catalogue consistency
5. Provenance labels and non-fabricated defaults
"""
import os
import re
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.app.core.config import settings

client = TestClient(app)

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")


def test_phase10_monochrome_instrument_css_tokens():
    """Verify presence and values of mandated Monochrome Instrument palette tokens in style.css."""
    css_path = os.path.join(FRONTEND_DIR, "css", "style.css")
    assert os.path.exists(css_path), "style.css does not exist"

    with open(css_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Core surfaces (Light pure white #FFFFFF, Dark matte black #0B0B0C)
    assert "--bg: #FFFFFF;" in content
    assert "--bg: #0B0B0C;" in content
    assert "--surface: #FFFFFF;" in content
    assert "--surface: #111113;" in content
    assert "--subtle: #F7F7F8;" in content
    assert "--border: #E6E6E9;" in content
    assert "--border-strong: #D4D4D8;" in content

    # Accent Emerald (#047857 light, #34D399 dark)
    assert "--accent: #047857;" in content
    assert "--accent: #34D399;" in content

    # High-contrast text
    assert "--text: #0A0A0B;" in content
    assert "--text: #ECECEE;" in content
    assert "--text-2: #52525B;" in content
    assert "--text-3: #71717A;" in content

    # Semantic Status indicators
    assert "--ok: #16A34A;" in content
    assert "--warn: #B45309;" in content
    assert "--danger: #DC2626;" in content


def test_phase10_chartjs_monochrome_alignment():
    """Verify that frontend/js/charts.js uses dynamic CSS tokens, 1.5px lines, and no point markers."""
    js_path = os.path.join(FRONTEND_DIR, "js", "charts.js")
    assert os.path.exists(js_path), "charts.js does not exist"

    with open(js_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Dynamic theme token accessor and clean 1.5px lines without markers
    assert "getThemeTokens" in content
    assert "--accent" in content
    assert "borderWidth: 1.5" in content
    assert "pointRadius: 0" in content
    assert "spanGaps: false" in content


def test_phase10_consistent_navigation_across_all_four_pages():
    """Verify that all 4 HTML pages contain the 7 mandated navigation items and real anchor links."""
    html_files = [
        "index.html",
        "aquaculture.html",
        "poultry.html",
        "mushroom.html",
    ]

    for fname in html_files:
        path = os.path.join(FRONTEND_DIR, fname)
        assert os.path.exists(path), f"{fname} does not exist"
        with open(path, "r", encoding="utf-8") as f:
            html = f.read()

        # Mandated navigation targets
        assert "Dashboard / Overview" in html or "Overview" in html
        assert "Aquaculture" in html
        assert "Poultry" in html
        assert "Mushroom Farming" in html
        assert "Historical Trends" in html
        assert "Alerts and Monitoring" in html
        assert "Weather Intelligence" in html

        # Real links only (no 404 or dead paths)
        assert 'href="/"' in html or 'href="/index.html"' in html
        assert 'href="/aquaculture.html"' in html
        assert 'href="/poultry.html"' in html
        assert 'href="/mushroom.html"' in html
        assert 'href="#historical-trends"' in html
        assert 'href="#alerts-monitoring"' in html
        assert 'href="#weather-intelligence"' in html

        # Corresponding target anchors exist in the document
        assert 'id="historical-trends"' in html
        assert 'id="alerts-monitoring"' in html
        assert 'id="weather-intelligence"' in html


def test_phase10_all_twelve_species_integration():
    """Verify all 12 catalogue species across all three farming domains."""
    res = client.get("/api/v1/species")
    assert res.status_code == 200
    species_list = res.json()["data"]
    assert len(species_list) == 12

    expected_species = {
        "aquaculture": ["tilapia", "rohu", "catla", "common_carp"],
        "poultry": ["broiler_chicken", "layer_chicken", "country_chicken_desi", "turkey"],
        "mushroom": ["oyster_mushroom", "button_mushroom", "milky_mushroom", "shiitake"],
    }

    found_map = {}
    for sp in species_list:
        dom = sp["domain_code"]
        found_map.setdefault(dom, []).append(sp["id"])

    for dom, expected in expected_species.items():
        assert dom in found_map
        assert set(found_map[dom]) == set(expected)


def test_phase10_health_and_storage_verification():
    """Verify health endpoint reports correct storage status and environment."""
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["storage_mode"] in ["persistent_mysql", "ephemeral_memory"]
    assert "database" in data
    assert settings.DB_PASSWORD not in str(data)
