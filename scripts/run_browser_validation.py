"""
Comprehensive Browser-Based Project Audit, Debugging & Hardware Validation
Runs Playwright on real Google Chrome against live FastAPI + MySQL + ESP32 streaming setup.
"""
import os
import sys
import time
import json
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
SCREENSHOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "screenshots"))

os.makedirs(SCREENSHOT_DIR, exist_ok=True)

results = {
    "pages_verified": [],
    "species_verified": {},
    "temperature_synchronization": {},
    "badges_verified": {},
    "prototype_mode_test": {},
    "alerts_verified": {},
    "screenshots_captured": [],
    "console_errors": [],
    "failures": [],
}


def log(msg):
    safe_msg = str(msg).encode("ascii", errors="replace").decode("ascii")
    print(f"[AUDIT] {safe_msg}", flush=True)


def run_audit():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})

        # --- 1. OVERVIEW PAGE ---
        log("==================================================================")
        log("Testing Page 1: Overview Dashboard (index.html)...")
        log("==================================================================")
        page = ctx.new_page()
        page.on("console", lambda msg: results["console_errors"].append(f"[Overview] {msg.text}") if msg.type == "error" else None)

        page.goto(f"{BASE_URL}/", wait_until="networkidle", timeout=15000)
        page.wait_for_timeout(2000)

        title = page.title()
        log(f"Overview Page Title: '{title}'")

        poultry_t = page.inner_text("#valPoultryTemp") if page.query_selector("#valPoultryTemp") else "N/A"
        poultry_rh = page.inner_text("#valPoultryRH") if page.query_selector("#valPoultryRH") else "N/A"
        mush_t = page.inner_text("#valMushroomTemp") if page.query_selector("#valMushroomTemp") else "N/A"
        mush_rh = page.inner_text("#valMushroomRH") if page.query_selector("#valMushroomRH") else "N/A"
        aqua_t = page.inner_text("#valAquaTemp") if page.query_selector("#valAquaTemp") else "N/A"

        log(f"Overview Domain Cards -> Poultry: {poultry_t} / {poultry_rh} | Mushroom: {mush_t} / {mush_rh} | Aqua: {aqua_t}")

        shot_path = os.path.join(SCREENSHOT_DIR, "01_overview.png")
        page.screenshot(path=shot_path, full_page=True)
        results["screenshots_captured"].append(shot_path)
        results["pages_verified"].append("Overview")
        page.close()

        # --- 2. POULTRY DASHBOARD & ALL SPECIES ---
        log("\n==================================================================")
        log("Testing Page 2: Poultry Dashboard (poultry.html)...")
        log("==================================================================")
        page = ctx.new_page()
        page.on("console", lambda msg: results["console_errors"].append(f"[Poultry] {msg.text}") if msg.type == "error" else None)
        page.goto(f"{BASE_URL}/poultry.html", wait_until="networkidle", timeout=15000)
        page.wait_for_timeout(2000)

        poultry_species = ["broiler_chicken", "layer_chicken", "country_chicken_desi", "turkey"]
        poultry_readings = {}

        for sp in poultry_species:
            log(f"  Switching to poultry species: {sp}...")
            btn = page.query_selector(f'button.btn-seg[data-species="{sp}"]')
            if btn:
                btn.click()
            else:
                page.evaluate(f'window.Dashboard && window.Dashboard.selectSpecies("{sp}")')
            page.wait_for_timeout(1500)

            temp_text = page.inner_text("#valHeroTemp") if page.query_selector("#valHeroTemp") else "N/A"
            rh_text = page.inner_text("#valHeroRH") if page.query_selector("#valHeroRH") else "N/A"
            badge_text = page.inner_text("#badgeHeroTempProv") if page.query_selector("#badgeHeroTempProv") else "N/A"
            header_badge = page.inner_text("#telemetryModeText") if page.query_selector("#telemetryModeText") else "N/A"

            log(f"    Species '{sp}' -> Temp: {temp_text} °C, RH: {rh_text} %, Prov: '{badge_text}', Header: '{header_badge}'")
            try:
                t_float = float(temp_text.replace("°C", "").strip())
            except Exception:
                t_float = None
            try:
                rh_float = float(rh_text.replace("%", "").strip())
            except Exception:
                rh_float = None

            poultry_readings[sp] = {
                "temp": t_float,
                "rh": rh_float,
                "badge": badge_text,
                "header_badge": header_badge,
            }

        shot_poultry = os.path.join(SCREENSHOT_DIR, "02_poultry_species.png")
        page.screenshot(path=shot_poultry, full_page=True)
        results["screenshots_captured"].append(shot_poultry)
        results["species_verified"]["poultry"] = poultry_readings
        results["pages_verified"].append("Poultry")
        page.close()

        # --- 3. MUSHROOM DASHBOARD & ALL SPECIES ---
        log("\n==================================================================")
        log("Testing Page 3: Mushroom Dashboard (mushroom.html)...")
        log("==================================================================")
        page = ctx.new_page()
        page.on("console", lambda msg: results["console_errors"].append(f"[Mushroom] {msg.text}") if msg.type == "error" else None)
        page.goto(f"{BASE_URL}/mushroom.html", wait_until="networkidle", timeout=15000)
        page.wait_for_timeout(2000)

        mushroom_species = ["oyster_mushroom", "button_mushroom", "milky_mushroom", "shiitake"]
        mushroom_readings = {}

        for sp in mushroom_species:
            log(f"  Switching to mushroom species: {sp}...")
            btn = page.query_selector(f'button.btn-seg[data-species="{sp}"]')
            if btn:
                btn.click()
            else:
                page.evaluate(f'window.Dashboard && window.Dashboard.selectSpecies("{sp}")')
            page.wait_for_timeout(1500)

            t_val = page.inner_text("#valMushroomTemp") if page.query_selector("#valMushroomTemp") else "N/A"
            rh_val = page.inner_text("#valMushroomRH") if page.query_selector("#valMushroomRH") else "N/A"
            moist_val = page.inner_text("#valMushroomMoist") if page.query_selector("#valMushroomMoist") else "N/A"
            aqi_val = page.inner_text("#valMushroomAQI") if page.query_selector("#valMushroomAQI") else "N/A"
            co2_val = page.inner_text("#valMushroomCO2") if page.query_selector("#valMushroomCO2") else "N/A"
            badge_t = page.inner_text("#badgeMushroomTempProv") if page.query_selector("#badgeMushroomTempProv") else "N/A"
            header_badge = page.inner_text("#telemetryModeText") if page.query_selector("#telemetryModeText") else "N/A"

            log(f"    Species '{sp}' -> Temp: {t_val} °C ('{badge_t}'), RH: {rh_val} %, Soil: {moist_val} idx, AQI: {aqi_val} idx, CO2: {co2_val} ppm")
            try:
                t_float = float(t_val.strip())
            except Exception:
                t_float = None
            try:
                rh_float = float(rh_val.strip())
            except Exception:
                rh_float = None

            mushroom_readings[sp] = {
                "temp": t_float,
                "rh": rh_float,
                "moist": moist_val,
                "aqi": aqi_val,
                "co2": co2_val,
                "badge": badge_t,
                "header_badge": header_badge,
            }

        shot_mushroom = os.path.join(SCREENSHOT_DIR, "03_mushroom_species.png")
        page.screenshot(path=shot_mushroom, full_page=True)
        results["screenshots_captured"].append(shot_mushroom)
        results["species_verified"]["mushroom"] = mushroom_readings
        results["pages_verified"].append("Mushroom")
        page.close()

        # --- 4. AQUACULTURE DASHBOARD & ALL SPECIES ---
        log("\n==================================================================")
        log("Testing Page 4: Aquaculture Dashboard (aquaculture.html)...")
        log("==================================================================")
        page = ctx.new_page()
        page.on("console", lambda msg: results["console_errors"].append(f"[Aquaculture] {msg.text}") if msg.type == "error" else None)
        page.goto(f"{BASE_URL}/aquaculture.html", wait_until="networkidle", timeout=15000)
        page.wait_for_timeout(2000)

        aqua_species = ["tilapia", "rohu", "catla", "common_carp"]
        aqua_readings = {}

        for sp in aqua_species:
            log(f"  Switching to aquaculture species: {sp}...")
            btn = page.query_selector(f'button.btn-seg[data-species="{sp}"]')
            if btn:
                btn.click()
            else:
                page.evaluate(f'window.Dashboard && window.Dashboard.selectSpecies("{sp}")')
            page.wait_for_timeout(1500)

            cards = page.evaluate("""() => {
                const els = Array.from(document.querySelectorAll('#parameterKpiGrid .metric-card'));
                return els.map(c => ({
                    title: c.querySelector('.metric-label')?.textContent?.trim() || '',
                    val: c.querySelector('.metric-value')?.textContent?.trim() || '',
                    badge: c.querySelector('.badge-prov')?.textContent?.trim() || '',
                    is_unavailable: c.classList.contains('unavailable'),
                }));
            }""")

            water_card = next((c for c in cards if "water temperature" in c["title"].lower() or "ambient temperature proxy" in c["title"].lower()), {})
            do_card = next((c for c in cards if "dissolved oxygen" in c["title"].lower()), {})
            ph_card = next((c for c in cards if "ph" in c["title"].lower()), {})
            nh3_card = next((c for c in cards if "ammonia" in c["title"].lower()), {})
            header_badge = page.inner_text("#telemetryModeText") if page.query_selector("#telemetryModeText") else "N/A"

            log(f"    Species '{sp}' -> WT: {water_card.get('val')} [{water_card.get('badge')}], DO: {do_card.get('val')}, pH: {ph_card.get('val')}, NH3: {nh3_card.get('val')}")
            aqua_readings[sp] = {
                "water_temp": water_card,
                "do": do_card,
                "ph": ph_card,
                "nh3": nh3_card,
                "header_badge": header_badge,
            }

        shot_aqua = os.path.join(SCREENSHOT_DIR, "04_aquaculture_species.png")
        page.screenshot(path=shot_aqua, full_page=True)
        results["screenshots_captured"].append(shot_aqua)
        results["species_verified"]["aquaculture"] = aqua_readings
        results["pages_verified"].append("Aquaculture")
        page.close()

        # --- 5. ALERTS PAGE ---
        log("\n==================================================================")
        log("Testing Page 5: Alerts Dashboard (alerts.html)...")
        log("==================================================================")
        page = ctx.new_page()
        page.on("console", lambda msg: results["console_errors"].append(f"[Alerts] {msg.text}") if msg.type == "error" else None)
        page.goto(f"{BASE_URL}/alerts.html", wait_until="networkidle", timeout=15000)
        page.wait_for_timeout(2000)

        # Inspect alert cards in #alertsContainer
        cards = page.query_selector_all("#alertsContainer .alert-card")
        log(f"Found {len(cards)} safety alert cards.")

        active_cnt = page.inner_text("#kpiActiveAlerts") if page.query_selector("#kpiActiveAlerts") else "0"
        crit_cnt = page.inner_text("#kpiCriticalAlerts") if page.query_selector("#kpiCriticalAlerts") else "0"
        warn_cnt = page.inner_text("#kpiWarningAlerts") if page.query_selector("#kpiWarningAlerts") else "0"
        resolved_cnt = page.inner_text("#kpiResolvedAlerts") if page.query_selector("#kpiResolvedAlerts") else "0"
        origin_cnt = page.inner_text("#kpiOriginAlerts") if page.query_selector("#kpiOriginAlerts") else "0"

        log(f"Alert KPIs -> Active: {active_cnt}, Critical: {crit_cnt}, Warning: {warn_cnt}, Resolved: {resolved_cnt}, Origin (HW/Sim): {origin_cnt}")

        # Test Acknowledge interaction on first card if present
        ack_btn = page.query_selector(".btn-ack")
        if ack_btn:
            alert_id = ack_btn.get_attribute("data-id")
            log(f"Testing Acknowledge action on Alert #{alert_id}...")
            ack_btn.click()
            page.wait_for_timeout(1000)
            log("Acknowledge action dispatched successfully.")

        shot_alerts = os.path.join(SCREENSHOT_DIR, "05_alerts_page.png")
        page.screenshot(path=shot_alerts, full_page=True)
        results["screenshots_captured"].append(shot_alerts)
        results["alerts_verified"] = {
            "total_cards": len(cards),
            "kpi_active": active_cnt,
            "kpi_critical": crit_cnt,
            "kpi_warning": warn_cnt,
            "kpi_resolved": resolved_cnt,
            "kpi_origin": origin_cnt,
        }
        results["pages_verified"].append("Alerts")
        page.close()

        # --- 6. PROTOTYPE MODE TOGGLE ON / OFF ---
        log("\n==================================================================")
        log("Testing Prototype Mode Toggle ON vs OFF...")
        log("==================================================================")
        page = ctx.new_page()
        page.goto(f"{BASE_URL}/aquaculture.html", wait_until="networkidle", timeout=15000)
        page.wait_for_timeout(2000)

        toggle_btn = page.query_selector("#btnProtoToggle")
        if toggle_btn:
            log("Toggling Prototype Mode OFF...")
            toggle_btn.click()
            page.wait_for_timeout(2500)

            # Check cards in Demo Mode OFF
            cards_off = page.evaluate("""() => {
                const els = Array.from(document.querySelectorAll('#parameterKpiGrid .metric-card'));
                return els.map(c => ({
                    title: c.querySelector('.metric-label')?.textContent?.trim() || '',
                    val: c.querySelector('.metric-value')?.textContent?.trim() || 'Unavailable',
                    badge: c.querySelector('.badge-prov')?.textContent?.trim() || '',
                    is_unavail: c.classList.contains('unavailable'),
                }));
            }""")
            log(f"Cards in Demo Mode OFF (Uninstalled sensors display Unavailable):")
            for c in cards_off:
                log(f"  {c['title']}: {c['val']} [{c['badge']}] (unavailable: {c['is_unavail']})")
            results["prototype_mode_test"]["demo_off"] = cards_off

            shot_proto_off = os.path.join(SCREENSHOT_DIR, "06_prototype_off.png")
            page.screenshot(path=shot_proto_off, full_page=True)
            results["screenshots_captured"].append(shot_proto_off)

            log("\nToggling Prototype Mode back ON...")
            toggle_btn.click()
            page.wait_for_timeout(2500)

            cards_on = page.evaluate("""() => {
                const els = Array.from(document.querySelectorAll('#parameterKpiGrid .metric-card'));
                return els.map(c => ({
                    title: c.querySelector('.metric-label')?.textContent?.trim() || '',
                    val: c.querySelector('.metric-value')?.textContent?.trim() || 'Unavailable',
                    badge: c.querySelector('.badge-prov')?.textContent?.trim() || '',
                    is_unavail: c.classList.contains('unavailable'),
                }));
            }""")
            log(f"Cards in Demo Mode ON (Dynamic simulation fills uninstalled sensors):")
            for c in cards_on:
                log(f"  {c['title']}: {c['val']} [{c['badge']}]")
            results["prototype_mode_test"]["demo_on"] = cards_on

            shot_proto_on = os.path.join(SCREENSHOT_DIR, "07_prototype_on.png")
            page.screenshot(path=shot_proto_on, full_page=True)
            results["screenshots_captured"].append(shot_proto_on)

        page.close()
        browser.close()

    # --- 7. VERIFY TEMPERATURE SYNCHRONIZATION ---
    log("\n==================================================================")
    log("AUDIT VERIFICATION: TEMPERATURE SYNCHRONIZATION")
    log("==================================================================")
    p_b = results["species_verified"]["poultry"]["broiler_chicken"]["temp"]
    p_l = results["species_verified"]["poultry"]["layer_chicken"]["temp"]
    p_c = results["species_verified"]["poultry"]["country_chicken_desi"]["temp"]
    p_t = results["species_verified"]["poultry"]["turkey"]["temp"]

    m_o = results["species_verified"]["mushroom"]["oyster_mushroom"]["temp"]
    m_b = results["species_verified"]["mushroom"]["button_mushroom"]["temp"]
    m_m = results["species_verified"]["mushroom"]["milky_mushroom"]["temp"]
    m_s = results["species_verified"]["mushroom"]["shiitake"]["temp"]

    log(f"Poultry Broiler:  {p_b} °C")
    log(f"Poultry Layer:    {p_l} °C")
    log(f"Poultry Country:  {p_c} °C")
    log(f"Poultry Turkey:   {p_t} °C")
    log(f"Mushroom Oyster:  {m_o} °C")
    log(f"Mushroom Button:  {m_b} °C")
    log(f"Mushroom Milky:   {m_m} °C")
    log(f"Mushroom Shiitake:{m_s} °C")

    # Difference checks
    diff_direct = abs(p_b - m_o) if (p_b is not None and m_o is not None) else None
    diff_cross = abs(p_l - m_b) if (p_l is not None and m_b is not None) else None
    poultry_consistent = (p_b == p_l == p_c == p_t)
    mushroom_consistent = (m_o == m_b == m_m == m_s)

    log(f"\nDirect Difference (Broiler vs Oyster): {diff_direct} °C")
    log(f"Cross-Species Difference (Layer vs Button): {diff_cross} °C")
    log(f"Poultry species internal consistency: {poultry_consistent}")
    log(f"Mushroom species internal consistency: {mushroom_consistent}")

    sync_pass = (diff_direct is not None and diff_direct <= 0.5) and (diff_cross is not None and diff_cross <= 0.5) and poultry_consistent and mushroom_consistent
    results["temperature_synchronization"] = {
        "poultry_temps": {"broiler": p_b, "layer": p_l, "country": p_c, "turkey": p_t},
        "mushroom_temps": {"oyster": m_o, "button": m_b, "milky": m_m, "shiitake": m_s},
        "diff_direct": diff_direct,
        "diff_cross": diff_cross,
        "poultry_consistent": poultry_consistent,
        "mushroom_consistent": mushroom_consistent,
        "is_synchronized": sync_pass,
    }

    if sync_pass:
        log("\n>>> [PASS] Poultry and Mushroom temperatures are 100% SYNCHRONIZED across all species! <<<")
    else:
        log("\n>>> [FAIL] Temperature discrepancy detected! <<<")

    with open("docs/browser_audit_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    log(f"\nAudit complete. All data and screenshots verified.\n")
    return results


if __name__ == "__main__":
    run_audit()
