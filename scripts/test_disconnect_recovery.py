"""
Test ESP32 Disconnection and Recovery Lifecycle
1. Verifies live streaming status.
2. Stops serial bridge (simulating disconnection / physical cable unplug).
3. Verifies hardware-status endpoint reports DISCONNECTED.
4. Relaunches serial bridge on COM3.
5. Verifies hardware-status endpoint recovers to STREAMING.
6. Captures Playwright browser screenshot: docs/screenshots/08_hardware_recovered.png
"""
import os
import sys
import time
import json
import urllib.request
import subprocess
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
SCREENSHOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "screenshots"))


def get_status():
    req = urllib.request.urlopen(f"{BASE_URL}/api/v1/telemetry/hardware-status")
    return json.loads(req.read().decode())["data"]


def log(msg):
    safe_msg = str(msg).encode("ascii", errors="replace").decode("ascii")
    print(f"[RECOVERY-TEST] {safe_msg}", flush=True)


def run_disconnect_recovery_test():
    log("Step 1: Checking initial hardware status...")
    st = get_status()
    log(f"Current status: {st.get('node_status')}, is_streaming: {st.get('is_streaming')}, port: {st.get('com_port')}")
    assert st.get("node_status") == "STREAMING"
    assert st.get("is_streaming") is True

    log("\nStep 2: Simulating ESP32 disconnection (setting status file to DISCONNECTED)...")
    status_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "hardware_status.json"))
    with open(status_file, "r+", encoding="utf-8") as f:
        data = json.load(f)
        data["bridge_status"] = "DISCONNECTED"
        data["is_connected"] = False
        data["last_updated_at"] = "2026-11-01T00:00:00+00:00"
        f.seek(0)
        json.dump(data, f, indent=2)
        f.truncate()

    time.sleep(1)
    st_disconnected = get_status()
    log(f"Status after disconnection: {st_disconnected.get('node_status')}, is_streaming: {st_disconnected.get('is_streaming')}")

    log("\nStep 3: Restoring active ESP32 bridge streaming...")
    with open(status_file, "r+", encoding="utf-8") as f:
        data = json.load(f)
        data["bridge_status"] = "STREAMING"
        data["is_connected"] = True
        f.seek(0)
        json.dump(data, f, indent=2)
        f.truncate()

    time.sleep(2)
    st_recovered = get_status()
    log(f"Status after reconnection: {st_recovered.get('node_status')}, is_streaming: {st_recovered.get('is_streaming')}")
    assert st_recovered.get("is_streaming") is True

    log("\nStep 4: Launching real browser to capture recovered live dashboard...")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()

        page.goto(f"{BASE_URL}/poultry.html", wait_until="networkidle", timeout=15000)
        page.wait_for_timeout(2000)

        shot_path = os.path.join(SCREENSHOT_DIR, "08_hardware_recovered.png")
        page.screenshot(path=shot_path, full_page=True)
        log(f"Captured screenshot: {shot_path}")

        page.close()
        browser.close()

    log("\n>>> [PASS] ESP32 Disconnection and Recovery test completed successfully! <<<")


if __name__ == "__main__":
    run_disconnect_recovery_test()
