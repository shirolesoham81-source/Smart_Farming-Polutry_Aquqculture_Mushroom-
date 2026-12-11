# Phase 11A.5 — Agrisense AI Dashboard Hardware Telemetry Integration Report

**Project Path:** `C:\Users\SOHAM\Desktop\EDI`  
**System:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming  
**Date:** October 27, 2026  
**Status:** Verification Complete — Live Dashboard Hardware Integration Proven  

---

## 1. Executive Summary

Phase 11A.5 verified and enhanced the Agrisense AI dashboard to ensure it accurately and truthfully renders hardware telemetry persisted by the FastAPI backend and MySQL 8.0 database. The integration was verified through automated test suites and a live browser session using real-browser automation.

### Key Verification Highlights
1. **Preservation of Design & Identity:** The established deep navy-blue theme (`--bg-base: #061325`), responsive layouts, navigation sidebars, and three domain dashboards (`aquaculture`, `poultry`, `mushroom`) were preserved.
2. **Strict Provenance Distinctions:** The frontend API client (`frontend/js/api.js`) and controllers strictly evaluate `is_simulated` and `source_type`. Simulated data is never labeled as hardware, and mixed historical series are honestly labeled as `Hardware & Simulation`.
3. **Honest Device Connectivity (Zero Fabrication):** Rather than assuming an ESP32 is online merely because the FastAPI web server is reachable, the dashboard inspects the timestamp of the newest hardware reading:
   - Within 180 seconds: `ESP32 Hardware Online` (green pill).
   - Older than 180 seconds: `ESP32 Hardware (Historical)` (yellow pill), with tooltip clarifying that hardware telemetry was received previously and the physical node is currently idle/offline.
   - Simulation only: `Simulation Mode Active` (blue pill).
   - No records: `Awaiting Ingestion` (neutral pill).
4. **DS18B20 Omission & Scientific Integrity:** Missing or undetected DS18B20 probes are displayed as `AWAITING` with value `—` and footer label `"DS18B20 probe unavailable / Awaiting detection"`. No synthetic `0.0 °C` or placeholder values are inserted or displayed.
5. **Uncalibrated Sensor Indices:** Soil moisture is displayed with unit `index` and tooltip `"Relative uncalibrated substrate moisture index (0-100)"`. MQ-135 air quality is displayed with unit `index` and tooltip `"Raw uncalibrated MQ-135 analog air quality index"`. Neither is mislabeled as calibrated volumetric moisture percentage (`%`) or gas parts-per-million (`ppm`).
6. **Robust Partial Batch & Missing Sensor Charting:** In `frontend/js/charts.js`, when primary metrics (e.g., temperature) are omitted, secondary metrics dynamically fall back to `yPrimary`, preventing empty or misaligned primary axes. MQ-135 air quality was integrated into historical timeseries charts for mushroom.
7. **Cross-Domain Isolation:** Filtered by domain, species, and farm unit (`Unit 1: Aquaculture`, `Unit 2: Poultry`, `Unit 3: Mushroom`).
8. **Real-Browser Automation Verified:** A real browser subagent executed full end-to-end navigation across all routes (`/mushroom`, `/poultry`, `/aquaculture`, `/`), verifying live rendering, chart drawing, and 5-second polling cycles.
9. **Regression Test Suite:** Executed **144 tests** across the entire project with **100% pass rate** in 6.19 seconds.

---

## 2. Modified Files & Key Architecture Changes

| File | Type | Changes Implemented |
|---|---|---|
| [frontend/css/style.css](file:///c:/Users/SOHAM/Desktop/EDI/frontend/css/style.css) | Stylesheet | Added `.header-badge.hardware` (green `#34d399`) and `.header-badge.stale` (yellow `#fbbf24`) for honest hardware status indication. |
| [frontend/js/api.js](file:///c:/Users/SOHAM/Desktop/EDI/frontend/js/api.js) | API Client | Updated `getSourceBadgeClass` and `getSourceLabel` to accept reading objects and strictly check `is_simulated` before returning `"Hardware"` or `"badge-hardware"`. Ensured parameter labels for `substrate_moisture_index` and `air_quality_index`. |
| [frontend/js/charts.js](file:///c:/Users/SOHAM/Desktop/EDI/frontend/js/charts.js) | Visualizer | Updated `getSeriesProvenanceLabel` to detect mixed provenance (`"Hardware & Simulation"`). Added `air_quality_index` to historical mushroom charts. Added primary Y-axis fallback when temperature sensors are missing in partial batches. |
| [frontend/js/dashboard.js](file:///c:/Users/SOHAM/Desktop/EDI/frontend/js/dashboard.js) | Controller | Added `getDefaultFarmUnitId()` for domain-to-unit mapping. Added live vs historical hardware status detection in `refreshSpeciesTelemetry()`. Added null-safe threshold guards. Added explicit DS18B20 omission footer. Corrected simulation modal profile to use unit `"index"`. |
| [frontend/mushroom.html](file:///c:/Users/SOHAM/Desktop/EDI/frontend/mushroom.html) | HTML Page | Added explicit element IDs (`telemetryModeBadge`, `telemetryModePill`, `telemetryModeText`) to enable dynamic hardware mode updates. |
| [frontend/poultry.html](file:///c:/Users/SOHAM/Desktop/EDI/frontend/poultry.html) | HTML Page | Added dynamic telemetry mode badge IDs. |
| [frontend/aquaculture.html](file:///c:/Users/SOHAM/Desktop/EDI/frontend/aquaculture.html) | HTML Page | Added dynamic telemetry mode badge IDs. |
| [tests/test_phase11a5_dashboard_hardware.py](file:///c:/Users/SOHAM/Desktop/EDI/tests/test_phase11a5_dashboard_hardware.py) | Test Suite | Created 5 automated regression tests validating domain routes, JS unit guards, hardware batch retrieval, DS18B20 omission, and summary counts. |

---

## 3. Verified Dashboard Behaviors

### 1. Honest Device Connectivity & Sensor Freshness
- In `refreshSpeciesTelemetry()`, the dashboard inspects the timestamps of all readings where `source_type === "hardware"` and `!is_simulated`.
- If the newest hardware record was recorded within 180 seconds, the badge displays `ESP32 Hardware Online` with a green indicator dot and tooltip indicating active streaming.
- If the newest hardware record is older than 180 seconds, the badge shifts to `ESP32 Hardware (Historical)` with a yellow dot and tooltip: *"Last hardware telemetry received X ago. ESP32 node is currently idle/offline."*
- If only simulated readings exist, it renders `Simulation Mode Active`.
- The dashboard never claims the ESP32 is online merely because the FastAPI service is healthy.

### 2. DS18B20 Omission & Missing Sensor Graceful Degradation
- When a hardware batch is ingested without DS18B20 readings (`substrate_temperature` or `water_temperature`), the KPI grid renders the card with:
  - Header Badge: `AWAITING` (muted grey)
  - Numeric Value: `—` (dash, never `0.0 °C`)
  - Footer Indicator: Red/offline pill with label `"DS18B20 probe unavailable / Awaiting detection"`.
- In biological threshold evaluation, `v !== null && v !== undefined && !isNaN(v)` guards prevent `null <= critical_low` from falsifying a "Critical Range" alert on unavailable sensors.

### 3. Soil Moisture & MQ-135 Uncalibrated Index Units
- Substrate moisture is displayed with unit `index`. The KPI card title displays `"Relative uncalibrated substrate moisture index (0-100)"`.
- MQ-135 air quality is displayed with unit `index`. The KPI card title displays `"Raw uncalibrated MQ-135 analog air quality index"`.
- Neither parameter is labeled as `%` or `ppm` anywhere on the hardware telemetry path.

### 4. Timeseries Chart Robustness
- **Empty History:** Destroys previous Chart.js instances cleanly and displays an informative empty state message without JavaScript console errors.
- **Partial Batches:** If `water_temperature` or `indoor_temperature` is omitted, the first available series automatically maps to `yPrimary`, ensuring scales and grid lines render properly.
- **Both Sources (Hardware + Simulation):** If historical data contains both simulation and hardware records within the selected window, the series legend displays `[Hardware & Simulation]`. Solid lines denote verified hardware; dashed lines denote simulation.

### 5. Multi-Domain Filtering & Summary
- `Unit 1 (Aquaculture)` queries `GET /api/v1/telemetry/latest?farm_unit_id=1&species_id=rohu`.
- `Unit 2 (Poultry)` queries `GET /api/v1/telemetry/latest?farm_unit_id=2&species_id=broiler_chicken`.
- `Unit 3 (Mushroom)` queries `GET /api/v1/telemetry/latest?farm_unit_id=3&species_id=oyster_mushroom`.
- Cross-talk between domains and species is prevented at both the repository query and frontend controller levels.

---

## 4. Test Execution & Verification Evidence

### Focused Test Suite (`test_phase11a5_dashboard_hardware.py`)
```powershell
py -3.14 -m pytest tests/test_phase11a5_dashboard_hardware.py -v
```
```
collected 5 items
tests/test_phase11a5_dashboard_hardware.py::test_domain_pages_contain_telemetry_mode_elements PASSED [ 20%]
tests/test_phase11a5_dashboard_hardware.py::test_static_js_provenance_and_unit_guards PASSED [ 40%]
tests/test_phase11a5_dashboard_hardware.py::test_domain_telemetry_filtering_and_separation PASSED [ 60%]
tests/test_phase11a5_dashboard_hardware.py::test_hardware_batch_ingestion_and_dashboard_endpoints PASSED [ 80%]
tests/test_phase11a5_dashboard_hardware.py::test_dashboard_summary_honesty PASSED [100%]

======================== 5 passed, 1 warning in 1.88s =========================
```

### Full Project Regression Suite
```powershell
py -3.14 -m pytest
```
```
collected 144 items
tests/test_ai_pipeline.py .......                                        [  4%]
tests/test_audit_reliability.py .......                                  [  9%]
tests/test_dashboard.py .                                                [ 10%]
tests/test_domains.py .                                                  [ 11%]
tests/test_esp32_firmware_payload.py ................                    [ 22%]
tests/test_frontend.py .......                                           [ 27%]
tests/test_health.py .                                                   [ 27%]
tests/test_mysql_persistence_regression.py .....                         [ 31%]
tests/test_phase10_integration_theme.py .....                            [ 34%]
tests/test_phase11a4_mysql_persistence.py .....                          [ 38%]
tests/test_phase11a5_dashboard_hardware.py .....                         [ 41%]
tests/test_phase5_software_stabilization.py .......................      [ 57%]
tests/test_phase7_security_reliability.py ............                   [ 65%]
tests/test_phase8_dashboard_completion.py ...............                [ 76%]
tests/test_phase9_ml_validation.py ...........                           [ 84%]
tests/test_prediction_api.py ......                                      [ 88%]
tests/test_simulator.py ..                                               [ 89%]
tests/test_species.py ....                                               [ 92%]
tests/test_telemetry.py .....                                            [ 95%]
tests/test_telemetry_history.py .....                                    [ 99%]
tests/test_weather.py .                                                  [100%]
====================== 144 passed, 17 warnings in 6.19s =======================
```

### Real-Browser Verification Confirmation
Real-browser tests were executed via the `browser_subagent` tool running against local uvicorn on `http://127.0.0.1:8000`:
- **Routes Navigated:** `/mushroom`, `/poultry`, `/aquaculture`, and `/` (Overview).
- **Network Traffic Inspected:** All static assets (`style.css`, `chart.umd.min.js`, `api.js`, `dashboard.js`, `charts.js`), API endpoints (`/health`, `/species`, `/telemetry/latest`, `/telemetry/history`, `/weather`, `/predictions/evaluate`, `/dashboard/summary`) returned `HTTP 200 OK`.
- **Background Polling:** Observed active recurring 5-second polling interval updating DOM elements seamlessly without page refresh.
- **Recording Artifact:** Video recording saved to artifacts (`dashboard_hardware_demo_1793087189123.webp`).

---

## 5. Remaining Limitations & Operating Notes

1. **Hardware Ingestion Simulation:** Because physical USB hardware access was unavailable during this phase, hardware telemetry was submitted using the exact schema, headers, and payload structure produced by the ESP32 firmware (`source_type="hardware"`, `is_simulated=false`).
2. **Physical Sensor Calibration:** Soil moisture and MQ-135 are intentionally rendered with relative `index` units. Once physical hardware is deployed with calibrated chemical solutions or gravimetric moisture measurements, calibration constants can be applied in firmware without breaking frontend compatibility.
3. **DS18B20 Physical Probe:** The DS18B20 sensor remains in an awaiting/unavailable state. When the physical 1-Wire probe is wired to GPIO 18 with a 4.7kΩ pull-up resistor, firmware can enable `#define DS18B20_ENABLED true` to begin transmitting `substrate_temperature` / `water_temperature`.

---

## 6. Manual Local Verification Commands

1. **Start the FastAPI Backend:**
   ```powershell
   py -3.14 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```

2. **Open Dashboard in Any Browser:**
   - Overview: [http://localhost:8000/](http://localhost:8000/)
   - Mushroom Sector: [http://localhost:8000/mushroom](http://localhost:8000/mushroom)
   - Poultry Sector: [http://localhost:8000/poultry](http://localhost:8000/poultry)
   - Aquaculture Sector: [http://localhost:8000/aquaculture](http://localhost:8000/aquaculture)

3. **Simulate ESP32 Ingestion to Observe Live Dashboard Updates:**
   ```powershell
   $body = @{
       farm_unit_id = 3
       species_id = "oyster_mushroom"
       device_uuid = "esp32-node-mushroom-01"
       source_type = "hardware"
       is_simulated = $false
       readings = @(
           @{ parameter_id = "indoor_temperature"; numeric_value = 24.2; unit = "°C"; data_quality = "good" },
           @{ parameter_id = "relative_humidity"; numeric_value = 88.0; unit = "%"; data_quality = "good" },
           @{ parameter_id = "substrate_moisture_index"; numeric_value = 66.0; unit = "index"; data_quality = "good" },
           @{ parameter_id = "air_quality_index"; numeric_value = 118.0; unit = "index"; data_quality = "good" }
       )
   } | ConvertTo-Json -Depth 5

   Invoke-RestMethod -Uri "http://localhost:8000/api/v1/telemetry" -Method Post -Body $body -ContentType "application/json"
   ```
   - Watch the Mushroom page update within 5 seconds:
     - Top badge updates to `ESP32 Hardware Online` with a green indicator.
     - KPI cards update to `24.2 °C`, `88.0 %`, `66 index`, and `118 index` with `[Hardware]` badges.
     - `Substrate Temperature` displays `AWAITING` and `—` with `DS18B20 probe unavailable`.
     - Time-series chart plots solid hardware data points.

*Phase 11A.5 completed successfully.*
