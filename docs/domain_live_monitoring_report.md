# Agrisense AI – Domain-Specific Live Sensor Monitoring and Alerts Page Cleanup Report

**Date:** December 10, 2026  
**Branch:** `ui-v2` (uncommitted working changes per no-commit constraint)  
**Verified Server:** FastAPI (`http://127.0.0.1:8000`) + MySQL 8.0 (`3306`)

---

## 1. Files Modified

- [`frontend/css/style.css`](file:///d:/New%20folder/Desktop/SEM%203/EDI/frontend/css/style.css)
  - Added semantic sensor card status border/accent classes (`.metric-card.status-normal`, `.metric-card.status-warning`, `.metric-card.status-critical`).
  - Added `.metric-source-line` (flex-wrapped layout) and `.ds18b20-probe-strip` styling, and removed truncation/clipping on `.badge-prov` inside sensor cards.
  - Added responsive `.alerts-search-wrap` rules at `max-width: 639px` to prevent mobile horizontal overflow on Alerts search.
- [`frontend/poultry.html`](file:///d:/New%20folder/Desktop/SEM%203/EDI/frontend/poultry.html)
  - Standardized the 3 Poultry sensor hero cards (`INDOOR TEMPERATURE`, `RELATIVE HUMIDITY`, `AMMONIA (NH₃)`) with status pills (`#statusHeroTemp`, `#statusHeroRH`, `#statusHeroAmmonia`), sensor/source labels (`#sourceHero...`), live freshness timestamps, and cleared static initial placeholder numbers (`—` until live API response arrives).
  - Updated static asset cache-busters (`?v=20261210b`).
- [`frontend/mushroom.html`](file:///d:/New%20folder/Desktop/SEM%203/EDI/frontend/mushroom.html)
  - Restricted `#mushroomSensorTiles` strictly to the 5 standardized Mushroom parameter cards (`INDOOR TEMPERATURE`, `RELATIVE HUMIDITY`, `MEDIUM MOISTURE`, `AIR QUALITY (MQ-135)`, `CARBON DIOXIDE (CO₂)`), each with status pills, sensor/source descriptors, provenance badges, and freshness timestamps.
  - Corrected CO₂ footer label from misleading hardware GPIO text to honest prototype provenance (`Prototype Data (No NDIR sensor)` / `Not from MQ-135`) and cleared initial static placeholder numbers (`—`).
  - Separated `#tileDs18b20` (`DS18B20 PROBE (HARDWARE DIAGNOSTIC)`) into its own `.ds18b20-probe-strip` below the 5 Mushroom parameter cards so unconnected hardware status stays explicit without inflating the 5 Mushroom sensor cards.
- [`frontend/aquaculture.html`](file:///d:/New%20folder/Desktop/SEM%203/EDI/frontend/aquaculture.html)
  - Replaced hardcoded simulated fallback numbers in `#parameterKpiGrid` and `#aquaParamMatrixBody` with neutral `Awaiting` / `Loading` placeholders until live telemetry renders dynamically.
  - Updated static asset cache-busters (`?v=20261210b`).
- [`frontend/alerts.html`](file:///d:/New%20folder/Desktop/SEM%203/EDI/frontend/alerts.html)
  - Completely removed the Historical Alert Frequency graph section (`#alert-history-chart-heading`), `<canvas id="alertsPageFreqChart">`, `#alertsPageFreqEmpty`, `renderAlertFrequencyChart(...)` calls, and Chart.js `<script>` includes (`chart.umd.min.js`, `charts.js`) from the Alerts page.
  - Removed the `+ Demo Alerts` button and empty-state demo-alert generation prompt (`Do not generate fake alerts to fill the page`).
  - Reordered sections strictly to:
    1. **Alert Summary** (`TOTAL ACTIVE ALERTS`, `CRITICAL ALERTS`, `WARNING ALERTS`, `ACKNOWLEDGED ALERTS`, `RESOLVED ALERTS`, `PROTOTYPE / HW`)
    2. **Alert Filters** (`Severity`, `Domain`, `Status`, `Search`)
    3. **Alert List** (Severity, Title, Status chip, Provenance badge, Timestamp, Domain, Farm/Species, Parameter Name, Current Value vs Expected Limit, What Happened & Why, Biological Impact, Recommended Corrective Action, `Acknowledge` & `Mark Resolved`)
- [`frontend/js/charts.js`](file:///d:/New%20folder/Desktop/SEM%203/EDI/frontend/js/charts.js)
  - Removed the Alerts-page-only `renderAlertFrequencyChart(...)` method and `isAlertFrequency` theme listener branch while preserving Chart.js timeseries and index charts on Overview, Poultry, Mushroom, and Aquaculture.
- [`frontend/js/dashboard.js`](file:///d:/New folder/Desktop/SEM%203/EDI/frontend/js/dashboard.js)
  - Added `_evaluateParameterStatus(paramId, item, alerts)` to evaluate `Normal` (green), `Warning` (amber), `Critical` (red), or `Unavailable` (neutral) strictly against the selected species' threshold envelope (and fallback active alerts scoped to `species_id`).
  - Added `_getSensorSourceDescriptor(paramId, prov)` to map each sensor parameter cleanly to its real hardware GPIO or prototype/proxy provenance.
  - Enhanced `applyHeroTileState(...)` and `renderKPIParameterCards(...)` so all domain cards render prominent readings, units, sensor/source descriptor, provenance badge, status pill, semantic border accent, and last-updated timestamp.
  - Fixed `#sumHardwareStatus` in `renderFarmHealthSummary(...)` to recognize backend `node_status` values `STALE` (`Hardware Stale`) and `DISCONNECTED`/`OFFLINE` (`Hardware Offline`) rather than falling through to `Hybrid Mode`, and refined `#telemetryModeBadge` handling when ESP32 disconnects.
- [`frontend/index.html`](file:///d:/New%20folder/Desktop/SEM%203/EDI/frontend/index.html)
  - Bumped asset query version (`?v=20261210a`) for consistent CSS/JS cache invalidation.

---

## 2. Sensor-to-Domain Mapping (Preserved & Enforced)

| Domain | Farm Unit | Standardized Parameters | Live Sensor / Data Source |
|---|---|---|---|
| **Poultry** (3 parameters) | Unit `#2` | 1. `indoor_temperature` (`°C`)<br>2. `relative_humidity` (`%`)<br>3. `ammonia_ppm` (`ppm`) | DHT11 (`GPIO 4`) when ESP32 live; Prototype fallback otherwise.<br>DHT11 (`GPIO 4`) when ESP32 live; Prototype fallback otherwise.<br>Prototype Data (`No physical probe`), or `Unavailable` in Prototype OFF. |
| **Mushroom** (5 parameters) | Unit `#3` | 1. `indoor_temperature` (`°C`)<br>2. `relative_humidity` (`%`)<br>3. `substrate_moisture_index` (`idx`)<br>4. `air_quality_index` (`idx`)<br>5. `co2_ppm` (`ppm`) | DHT11 (`GPIO 4`).<br>DHT11 (`GPIO 4`).<br>ESP32 Soil Moisture ADC (`GPIO 34`, uncalibrated relative index).<br>ESP32 MQ-135 (`GPIO 35`, raw uncalibrated gas index; never converted to CO₂ ppm).<br>Prototype Data (`No NDIR sensor`), or `Unavailable` in Prototype OFF. |
| **Aquaculture** (5 parameters) | Unit `#1` | 1. `water_temperature` (`°C`)<br>2. `dissolved_oxygen` (`mg/L`)<br>3. `ph_level` (`pH`)<br>4. `turbidity_ntu` (`NTU`)<br>5. `ammonia_mg_l` (`mg/L`) | Live DHT11 labeled **Ambient Temperature Proxy** (`DS18B20 GPIO 18` remains `Unavailable`/`NOT CONNECTED` when absent); Prototype Data if DHT11 offline and Demo ON.<br>Prototype Data (`No physical probe`), or `Unavailable` in Prototype OFF.<br>Prototype Data (`No physical probe`), or `Unavailable` in Prototype OFF.<br>Prototype Data (`No physical probe`), or `Unavailable` in Prototype OFF.<br>Prototype Data (`Unionized toxic NH₃ basis`), or `Unavailable` in Prototype OFF. |

Cross-domain isolation was verified on all three domain pages: no Poultry, Mushroom, or Aquaculture sensor cards appear on unrelated domain pages, and domain alert sections query `GET /api/v1/alerts?domain=<domain>` exclusively.

---

## 3. Live Update Mechanism & Disconnect Behaviour

- **Transport & Storage:** Existing single-instance ESP32 USB serial bridge (`scripts/esp32_serial_bridge.py`, locked against duplicate COM3 connections) posts physical telemetry batches to `POST /api/v1/telemetry`, stored in MySQL 8.0 (`telemetry_readings`) with automatic alert evaluation (`AlertService`).
- **Frontend Polling:** `FarmDashboardController` polls `GET /api/v1/telemetry/latest?farm_unit_id=...&species_id=...`, `GET /api/v1/alerts?domain=...`, `GET /api/v1/telemetry/hardware-status`, and `GET /api/v1/health` every **5 seconds** without full-page reloads (pausing cleanly when browser tab visibility is hidden).
- **Disconnect / Stale Handling:**
  - Freshness window in backend `PrototypeSimulationManager` (`_staleness_window_seconds = 180`): hardware readings `<= 180s` old take priority as `Hardware Live` (and `Ambient Temperature Proxy` in Aquaculture when `Prototype Mode = ON`).
  - When ESP32 disconnects (`age > 180s` or bridge offline): `#sumHardwareStatus` now accurately switches to `Hardware Stale` / `Hardware Offline`, `#telemetryModeBadge` reports `ESP32 Hardware (Historical)` / `Hardware Offline`, old physical values are marked `Stale Hardware` (never presented as fresh live readings), Prototype Mode ON falls back only for missing sensors, and Prototype Mode OFF displays `Unavailable` (`NOT CONNECTED` for DS18B20) without fabricating telemetry.

---

## 4. Alerts Page Changes

- Removed Historical Alert Frequency `<canvas id="alertsPageFreqChart">`, `#alertsPageFreqEmpty`, heading/container, `renderAlertFrequencyChart(...)`, and Chart.js `<script>` tags from `frontend/alerts.html` (verified `canvas_count = 0` and `window.Chart = undefined` on `/alerts.html`).
- Preserved Chart.js across Overview (`/`), Poultry (`/poultry.html`), Mushroom (`/mushroom.html`), and Aquaculture (`/aquaculture.html`).
- Verified filter groups (`Severity`, `Domain`, `Status`), free-text `Search`, and `Acknowledge` / `Mark Resolved` lifecycle controls work cleanly without generating fake alerts.

---

## 5. Tests & Live Verification Results

### A. JavaScript Syntax Checks (`node --check`)
- `api.js`, `charts.js`, `dashboard.js`, `icons.js`, `status-cluster.js`, `theme.js`, and inline HTML `<script>` blocks: **ALL PASSED** (exit code `0`).

### B. Full Python Automated Suite (`py -m pytest tests/ -q`)
- **`192 passed, 17 warnings in 29.63s`** (all backend API, sensor provenance, alerts, domain standardization, Playwright E2E, and Monochrome UI v2 suites passed).

### C. Live Chrome Browser Verification (Headless Chrome via Playwright against `http://127.0.0.1:8000`)
- **Console Errors:** `0` across `/poultry.html`, `/mushroom.html`, `/aquaculture.html`, `/alerts.html`.
- **HTTP/API Failures (`>= 400`):** `0` across all 4 inspected routes.
- **Species Tested (12 / 12):** All 4 Poultry (`broiler_chicken`, `layer_chicken`, `country_chicken_desi`, `turkey`), 4 Mushroom (`oyster_mushroom`, `button_mushroom`, `milky_mushroom`, `shiitake`), and 4 Aquaculture (`tilapia`, `rohu`, `catla`, `common_carp`) verified live.
- **Provenance & Disconnect Verification:**
  - Verified live ESP32 Mushroom payload (`24.3 °C`, `64.0 idx`, `182 idx`, `co2_ppm: Prototype Data (Simulated)`, `Hardware Live`).
  - Verified hardware stale/disconnect transition (`Hardware Stale`, `Stale Hardware` badge, `co2_ppm: Unavailable`).
  - Verified Aquaculture `Ambient Temperature Proxy` rendering when live DHT11 is active while DS18B20 remains `Not Connected` in the matrix.
  - Verified live `Prototype Mode: ON` -> `OFF` (`Unavailable`) -> `ON` (`11.8 ppm`) toggle on `/poultry.html`.
- **Alerts Page Verification:** `canvas_count = 0`, `freq_heading_count = 0`, `chart_js_omitted = true`, search filter matched, `Acknowledge` and `Resolve` verified cleanly via isolated Playwright route interception (no production alert records altered).
- **Responsive Mobile (`390x844`):** `scrollWidth === 390 === clientWidth` (zero horizontal overflow) on `/alerts.html`, `/poultry.html`, `/mushroom.html`, and `/aquaculture.html`.

### D. Updated Screenshots
- `docs/screenshots/poultry_live_readings.png`
- `docs/screenshots/mushroom_live_readings.png`
- `docs/screenshots/aquaculture_live_readings.png`
- `docs/screenshots/alerts_clean_no_graphs.png`

---

## 6. Remaining Limitations

- **Physical Hardware Absent During Test Run:** No ESP32 USB COM serial device was physically attached on this workstation during verification (`GetPortNames()` empty), so physical `DHT11` / `Soil ADC` / `MQ-135` live ingestion and disconnect recovery paths were verified in Chrome using realistic Playwright telemetry stubs alongside real MySQL `Prototype Mode ON/OFF` API calls and the existing backend hardware-priority unit/integration tests.
- **Physical Sensors Not Installed:** `DS18B20` submerged probe (`GPIO 18`), Poultry `NH₃` sensor, Mushroom `NDIR CO₂` sensor, and Aquaculture `DO`/`pH`/`Turbidity`/`NH₃` probes remain physically uninstalled and continue to rely honestly on `Prototype Data` or `Ambient Temperature Proxy` (`Prototype Mode ON`) / `Unavailable` (`Prototype Mode OFF`).
