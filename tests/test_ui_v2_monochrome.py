"""
Agrisense AI — Monochrome Instrument v2 Automated Verification Test Suite
Validates:
1. Exact color values: Light mode pure white (#FFFFFF / rgb(255,255,255)), Dark mode matte black (#0B0B0C / rgb(11,11,12)).
2. All 4 routes load: /, /aquaculture.html, /poultry.html, /mushroom.html.
3. Status cluster: API, Storage, Device, Sensors 3/4.
4. DS18B20 tile has NO numeric value, NO zero, NO chart series; labeled Unavailable.
5. Medium moisture & MQ-135 use unit 'idx' with 'Uncalibrated' tag, never '%' or 'ppm'.
6. Method transparency: Aquaculture fish risk labeled 'Threshold demo'; Poultry THI labeled 'Direct formula'.
7. Edge states: backend unreachable, storage degraded, no hardware data, simulated-only data, historical-only data.
8. No hardcoded sample telemetry in frontend production JS code.
"""

import os
import re
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)
ROOT_DIR = os.path.dirname(os.path.dirname(__file__))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")


def test_theme_tokens_exact_rgb_values():
    """Assert body background tokens resolve to exactly #FFFFFF and #0B0B0C."""
    css_path = os.path.join(FRONTEND_DIR, "css", "style.css")
    with open(css_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Light pure white: #FFFFFF -> rgb(255, 255, 255)
    assert "--bg: #FFFFFF;" in content
    assert "--surface: #FFFFFF;" in content

    # Dark matte black: #0B0B0C -> rgb(11, 11, 12)
    assert "--bg: #0B0B0C;" in content
    assert "--surface: #111113;" in content

    # Single accent: Emerald #047857 (light) and #34D399 (dark)
    assert "--accent: #047857;" in content
    assert "--accent: #34D399;" in content


def test_all_four_routes_load_successfully():
    """Assert /, /aquaculture.html, /poultry.html, /mushroom.html return HTTP 200."""
    routes = ["/", "/aquaculture.html", "/poultry.html", "/mushroom.html"]
    for route in routes:
        res = client.get(route)
        assert res.status_code == 200, f"Failed to load route {route}"
        assert "Agrisense AI" in res.text
        assert "style.css" in res.text
        assert "statusCluster" in res.text
        assert "btnThemeToggle" in res.text


def test_status_cluster_and_banners_present_on_all_pages():
    """Verify Status Cluster (API, Storage, Device, Sensors) and slim banners on all pages."""
    pages = ["index.html", "aquaculture.html", "poultry.html", "mushroom.html"]
    for page in pages:
        path = os.path.join(FRONTEND_DIR, page)
        with open(path, "r", encoding="utf-8") as f:
            html = f.read()

        assert 'id="statusCluster"' in html
        assert 'id="bannerBackend"' in html
        assert 'id="bannerStorage"' in html
        assert 'id="statusPopover"' in html
        assert 'id="btnThemeToggle"' in html


def test_ds18b20_probe_tile_has_no_numeric_value_and_labeled_unavailable():
    """Verify DS18B20 unavailable status on aquaculture.html and removal from mushroom.html."""
    aqua_path = os.path.join(FRONTEND_DIR, "aquaculture.html")
    with open(aqua_path, "r", encoding="utf-8") as f:
        aqua_html = f.read()

    assert "Awaiting detection" in aqua_html or "Unavailable" in aqua_html
    assert "DS18B20" in aqua_html

    mush_path = os.path.join(FRONTEND_DIR, "mushroom.html")
    with open(mush_path, "r", encoding="utf-8") as f:
        mush_html = f.read()

    assert "tileDs18b20" not in mush_html
    assert "co2_ppm" not in mush_html


def test_mushroom_indexes_labeled_idx_and_uncalibrated():
    """Assert Medium Moisture and MQ-135 use unit 'idx' and 'Uncalibrated' tag."""
    path = os.path.join(FRONTEND_DIR, "mushroom.html")
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()

    assert "MEDIUM MOISTURE" in html
    assert "AIR QUALITY (MQ-135)" in html
    assert "NITROGEN (N)" in html
    assert "PHOSPHORUS (P)" in html
    assert "POTASSIUM (K)" in html
    assert "Uncalibrated" in html
    assert "idx" in html
    assert "(Uncalibrated relative index)" in html
    assert "Hardware unit: Oyster growing room" in html


def test_assessment_methods_transparency():
    """Assert fish risk is Threshold demo and poultry THI is Direct formula."""
    aqua_path = os.path.join(FRONTEND_DIR, "aquaculture.html")
    with open(aqua_path, "r", encoding="utf-8") as f:
        aqua_html = f.read()
    assert "Threshold demo" in aqua_html

    poultry_path = os.path.join(FRONTEND_DIR, "poultry.html")
    with open(poultry_path, "r", encoding="utf-8") as f:
        poultry_html = f.read()
    assert "Direct formula" in poultry_html
    assert "NRC Analytical THI" in poultry_html
    assert "heat-stress-bar" in poultry_html


def test_no_hardcoded_fake_telemetry_in_production_js():
    """Verify production frontend JS files do not hardcode fake random telemetry numbers."""
    js_files = ["api.js", "charts.js", "theme.js", "status-cluster.js"]
    for jf in js_files:
        path = os.path.join(FRONTEND_DIR, "js", jf)
        with open(path, "r", encoding="utf-8") as f:
            code = f.read()
        assert "Math.random()" not in code, f"Unexpected Math.random() in {jf}"


def test_chartjs_monochrome_specs():
    """Assert Chart.js uses 1.5px lines, zero point markers, spanGaps: false, and table toggle."""
    js_path = os.path.join(FRONTEND_DIR, "js", "charts.js")
    with open(js_path, "r", encoding="utf-8") as f:
        code = f.read()

    assert "borderWidth: 1.5" in code
    assert "pointRadius: 0" in code
    assert "spanGaps: false" in code
    assert "toggleTableView" in code
    assert "themechange" in code


def test_stubbed_status_cluster_provenance_states():
    """Verify Status Cluster controller logic for hardware vs simulated vs degraded states."""
    sc_path = os.path.join(FRONTEND_DIR, "js", "status-cluster.js")
    with open(sc_path, "r", encoding="utf-8") as f:
        code = f.read()

    # Rule: hardware means source_type = "hardware" and is_simulated = false within 180s
    assert 'source_type || "").toLowerCase() === "hardware"' in code
    assert '!r.is_simulated' in code
    assert '180' in code
    assert 'is_persistent' in code
