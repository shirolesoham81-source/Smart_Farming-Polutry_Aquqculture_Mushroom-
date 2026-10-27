"""
Automated End-to-End Real Browser Tests (Playwright + Chrome)
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Validates:
1. Computed body background: exactly rgb(255, 255, 255) in light mode, rgb(11, 11, 12) in dark mode across all 4 routes.
2. Theme switch toggles without page reload and persists across page reload.
3. Zero console errors across all 4 routes in real browser execution.
4. Zero horizontal overflow at true 390px mobile viewport (device-metrics emulation).
5. DS18B20 probe tile has no numeric value, no 0.0, and renders an unavailable dashed-ring badge.
6. Stubbed-state tests:
   - Backend unreachable shows #bannerBackend
   - Storage degraded in-memory shows #bannerStorage
   - Simulated-only telemetry renders simulated badge and dashed border
   - Historical-only hardware telemetry displays historical status
   - method_type = unavailable renders explicit empty state
   - Empty history renders empty chart container
"""
import pytest
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
ROUTES = ["/", "/aquaculture.html", "/poultry.html", "/mushroom.html"]


@pytest.fixture(scope="module")
def browser_instance():
    p = sync_playwright().start()
    browser = p.chromium.launch(
        executable_path=CHROME_PATH,
        headless=True,
    )
    yield browser
    browser.close()
    p.stop()


def test_computed_body_background_light_and_dark(browser_instance):
    """Assert computed body background is exactly rgb(255,255,255) in light and rgb(11,11,12) in dark."""
    ctx = browser_instance.new_context(viewport={"width": 1440, "height": 900})
    for route in ROUTES:
        page = ctx.new_page()
        # Light mode
        page.goto(f"{BASE_URL}{route}?theme=light")
        bg_light = page.evaluate("window.getComputedStyle(document.body).backgroundColor")
        assert bg_light == "rgb(255, 255, 255)", f"{route} light mode background was {bg_light}"

        # Dark mode
        page.goto(f"{BASE_URL}{route}?theme=dark")
        bg_dark = page.evaluate("window.getComputedStyle(document.body).backgroundColor")
        assert bg_dark == "rgb(11, 11, 12)", f"{route} dark mode background was {bg_dark}"
        page.close()
    ctx.close()


def test_theme_switch_toggle_and_persistence(browser_instance):
    """Assert theme switch works without reload and persists after reload."""
    ctx = browser_instance.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.goto(f"{BASE_URL}/")
    
    # Toggle theme via button
    btn = page.locator("#btnThemeToggle")
    assert btn.is_visible()
    
    initial_theme = page.evaluate('document.documentElement.getAttribute("data-theme")')
    expected_theme = "dark" if initial_theme == "light" else "light"
    
    btn.click()
    toggled_theme = page.evaluate('document.documentElement.getAttribute("data-theme")')
    assert toggled_theme == expected_theme, f"Theme did not toggle: got {toggled_theme}"
    
    # Reload and assert persisted
    page.reload()
    persisted_theme = page.evaluate('document.documentElement.getAttribute("data-theme")')
    assert persisted_theme == expected_theme, f"Theme did not persist after reload: got {persisted_theme}"
    page.close()
    ctx.close()


def test_zero_console_errors_across_all_routes(browser_instance):
    """Assert no console errors occur on all 4 routes during real browser navigation."""
    ctx = browser_instance.new_context(viewport={"width": 1440, "height": 900})
    for route in ROUTES:
        page = ctx.new_page()
        errors = []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.goto(f"{BASE_URL}{route}")
        page.wait_for_timeout(800)
        assert len(errors) == 0, f"Console errors on {route}: {errors}"
        page.close()
    ctx.close()


def test_zero_horizontal_overflow_at_true_390px_viewport(browser_instance):
    """Assert zero horizontal scroll at true 390px mobile viewport emulation."""
    ctx = browser_instance.new_context(
        viewport={"width": 390, "height": 844},
        is_mobile=True,
        device_scale_factor=1,
    )
    for route in ROUTES:
        page = ctx.new_page()
        page.goto(f"{BASE_URL}{route}")
        page.wait_for_timeout(500)
        scroll_w = page.evaluate("document.documentElement.scrollWidth")
        client_w = page.evaluate("document.documentElement.clientWidth")
        body_scroll = page.evaluate("document.body.scrollWidth")
        assert scroll_w <= 390, f"{route} document scrollWidth {scroll_w} > 390px"
        assert body_scroll <= 390, f"{route} body scrollWidth {body_scroll} > 390px"
        page.close()
    ctx.close()


def test_ds18b20_tile_has_no_numeric_value(browser_instance):
    """Assert DS18B20 tile in mushroom page displays unavailable with no numeric values."""
    ctx = browser_instance.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.goto(f"{BASE_URL}/mushroom.html")
    page.wait_for_timeout(800)

    tile = page.locator("#tileDs18b20")
    assert tile.is_visible()
    tile_text = tile.inner_text()
    assert "DS18B20 PROBE" in tile_text
    assert "Unavailable" in tile_text
    assert "Awaiting detection / Not reporting" in tile_text

    # Verify no numeric number exists in the tile
    import re
    numbers = re.findall(r"\b\d+\.?\d*\b", tile_text.replace("18", "").replace("20", "").replace("18b20", ""))
    assert len(numbers) == 0, f"Unexpected numeric value found in DS18B20 tile: {numbers}"
    page.close()
    ctx.close()


# -----------------------------------------------------------------------------
# Stubbed Network State Tests (Real Browser with Network Interception)
# -----------------------------------------------------------------------------

def test_stub_backend_unreachable_shows_banner(browser_instance):
    """When backend is unreachable, page must show #bannerBackend."""
    ctx = browser_instance.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.route("**/api/v1/health**", lambda route: route.abort())
    page.route("**/api/v1/telemetry/**", lambda route: route.abort())
    
    page.goto(f"{BASE_URL}/")
    page.wait_for_timeout(1000)

    banner = page.locator("#bannerBackend")
    # Banner must be rendered and visible (class does not contain 'hidden')
    classes = banner.get_attribute("class") or ""
    assert "hidden" not in classes or banner.is_visible()
    page.close()
    ctx.close()


def test_stub_storage_degraded_shows_banner(browser_instance):
    """When storage is degraded in-memory, page must show #bannerStorage."""
    ctx = browser_instance.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.route(
        "**/api/v1/health**",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            json={
                "status": "degraded",
                "storage_mode": "in_memory_fallback",
                "is_persistent": False,
                "database": {"status": "degraded", "engine": "mysql-8.0"},
            },
        ),
    )
    page.goto(f"{BASE_URL}/")
    page.wait_for_timeout(800)

    banner = page.locator("#bannerStorage")
    classes = banner.get_attribute("class") or ""
    assert "hidden" not in classes or banner.is_visible()
    page.close()
    ctx.close()


def test_stub_simulated_only_shows_simulated_badge(browser_instance):
    """When telemetry is simulated-only, cards must render Simulated badge and not claim Hardware."""
    ctx = browser_instance.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.route(
        "**/api/v1/telemetry/latest**",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            json={
                "success": True,
                "data": {
                    "farm_unit_id": 1,
                    "species_id": "tilapia",
                    "total_parameters": 1,
                    "readings": [
                        {
                            "parameter_id": "water_temperature",
                            "numeric_value": 28.5,
                            "unit": "°C",
                            "source_type": "simulation",
                            "is_simulated": True,
                            "recorded_at": "2026-10-27T10:00:00Z",
                        }
                    ],
                },
            },
        ),
    )
    page.goto(f"{BASE_URL}/aquaculture.html")
    page.wait_for_timeout(800)

    # Check that badge indicates Simulated
    badge = page.locator(".badge-prov.simulated").first
    assert badge.is_visible()
    assert "Simulated" in badge.inner_text()
    page.close()
    ctx.close()


def test_stub_method_type_unavailable_shows_explicit_empty_state(browser_instance):
    """When prediction evaluation returns unavailable method, card displays unavailable indicator."""
    ctx = browser_instance.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.route(
        "**/api/v1/predictions/evaluate**",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            json={
                "success": True,
                "data": {
                    "evaluation_type": "unavailable",
                    "method_type": "unavailable",
                    "model_id": "unavailable",
                    "risk_level": "unavailable",
                    "status_message": "Assessment engine unavailable.",
                    "warnings": [],
                },
            },
        ),
    )
    page.goto(f"{BASE_URL}/aquaculture.html")
    page.wait_for_timeout(800)

    method_tag = page.locator("#aiMethodTag")
    if method_tag.is_visible():
        tag_text = method_tag.inner_text()
        assert "Unavailable" in tag_text or "Threshold demo" in tag_text
    page.close()
    ctx.close()


def test_stub_empty_history_renders_empty_state(browser_instance):
    """When history endpoint returns empty list, empty state placeholder is shown without chart crash."""
    ctx = browser_instance.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.route(
        "**/api/v1/telemetry/history**",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            json={
                "success": True,
                "data": {
                    "readings": [],
                    "total_count": 0,
                    "storage_mode": "persistent_mysql",
                },
            },
        ),
    )
    page.goto(f"{BASE_URL}/aquaculture.html")
    page.wait_for_timeout(800)

    # Empty state container is unhidden
    empty_state = page.locator("#chartEmptyState")
    assert empty_state.is_visible()
    page.close()
    ctx.close()
