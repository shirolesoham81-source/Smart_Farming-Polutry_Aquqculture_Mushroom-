# Agrisense AI — Final Browser-Based Audit, Error Detection & Verification Report

**Audit Date:** December 5, 2026  
**Branch inspected:** `ui-v2` (dirty working tree preserved; no commits or pushes executed)  
**Target Environment:** FastAPI + Uvicorn (`http://127.0.0.1:8000`) backed by MySQL 8.0 (`smart_farming_db`) + live ESP32 serial bridge on `COM3`  

---

## 1. Pages Inspected

All five application pages were audited in live Google Chrome via Playwright:

1. **Overview** (`/` and `/index.html`) — Title: `Overview | Agrisense AI — Smart Monitoring Instrument`
2. **Alerts** (`/alerts.html`) — Title: `Alerts | Agrisense AI — Smart Monitoring Instrument`
3. **Poultry** (`/poultry.html`) — Title: `Poultry | Agrisense AI — Smart Monitoring Instrument`
4. **Mushroom** (`/mushroom.html`) — Title: `Mushroom | Agrisense AI — Smart Monitoring Instrument`
5. **Aquaculture** (`/aquaculture.html`) — Title: `Aquaculture | Agrisense AI — Smart Monitoring Instrument`

Sidebar navigation order verified across all 5 pages at Desktop, Laptop, Tablet, and Mobile viewports:
`1. Overview -> 2. Alerts -> 3. Poultry -> 4. Mushroom -> 5. Aquaculture` (zero duplicate Dashboard entries).

---

## 2. Browser and Viewport Sizes Tested

- **Browser Engine:** Google Chrome (`C:\Program Files\Google\Chrome\Application\chrome.exe`) driven by Playwright (`sync_playwright`).
- **Viewports Tested Across All 5 Pages (20 matrix combinations):**
  - Desktop: `1440 x 900`
  - Laptop: `1366 x 768`
  - Tablet: `768 x 1024`
  - Mobile: `390 x 844`

---

## 3. Interactive Controls Tested

- **Global Controls (Top Bar & Sidebar):**
  - Sidebar navigation links (`Overview`, `Alerts`, `Poultry`, `Mushroom`, `Aquaculture`) and active-state highlighting.
  - `#statusCluster` click → opens `#statusPopover`; verified close button (`.btn-popover-close`) and `Escape` key dismissal.
  - `#btnThemeToggle` light (`rgb(255, 255, 255)`) ↔ dark (`rgb(11, 11, 12)`) toggle and Chart.js live re-theming (`themechange`).
  - `#btnProtoToggle` live backend toggle (`Prototype Mode: ON` -> `OFF` -> restored `ON`).
  - `#btnRefresh` manual telemetry/health/alerts refresh.
  - `.time-range-btn` (`1h`, `24h`, `7d`, `30d`) selector buttons.
- **Overview (`index.html`):**
  - Domain Telemetry Trends tab switching (`#tabTrendsAqua`, `#tabTrendsPoultry`, `#tabTrendsMushroom`).
  - Tabular view toggle (`#btnToggleOverviewTable` showing `#overviewTableContainer` with 50 rows and toggling back to canvas).
  - Verified zero individual alert cards/lists rendered on Overview.
- **Alerts (`alerts.html`):**
  - Domain filters (`#filterDomainGroup`: All, Aquaculture, Poultry, Mushroom).
  - Severity filters (`#filterSeverityGroup`: All, Critical, Warning, Info).
  - Status filters (`#filterStatusGroup`: All, Active, Acknowledged, Resolved).
  - Free-text search (`#alertSearchInput` tested with `"Ammonia"` -> 1 match, cleared -> 58 alerts).
  - Inline **Acknowledge** (`.btn-ack`) and **Mark Resolved** (`.btn-resolve`) buttons tested via non-mutating Playwright HTTP request interception (`POST /api/v1/alerts/*/acknowledge` and `POST /api/v1/alerts/*/resolve`), confirming payload dispatch and UI refresh trigger without mutating production alert rows.
- **Domain Pages (`poultry.html`, `mushroom.html`, `aquaculture.html`):**
  - All 12 species switches via `#speciesSegmentedControl`:
    - Poultry: `Broiler Chicken`, `Layer Chicken`, `Country Chicken (Desi)`, `Turkey`
    - Mushroom: `Oyster`, `Button`, `Milky`, `Shiitake`
    - Aquaculture: `Tilapia`, `Rohu`, `Catla`, `Common Carp`
  - Table view toggles (`#btnToggleTable`, `#btnToggleTempTable`, `#btnToggleIndexTable`) verified functional on Poultry and Mushroom.
  - Priority alert Acknowledge/Resolve actions and Recommended Actions verified on all 3 domain pages.

---

## 4. Errors Discovered & Status Tracking

| # | Page / Component | Issue Observed | Root Cause | Fix Status |
|---|---|---|---|---|
| 1 | `poultry.html` (`1366x768` Laptop) `#cardPoultryHeroAmmonia` | Right provenance badge (`Prototype Data (Simulated)`) clipped horizontally inside `.col-3` (`scrollWidth: 266 > clientWidth: 248`) | `.metric-header` lacked `flex-wrap: wrap` outside Overview parameter grid, forcing wide header badges past 248px hero column width | **FIXED** |
| 2 | `alerts.html` `#statusCluster` & `#statusPopover` | Status cluster remained frozen at `Awaiting | Sensors 3/4`, and clicking close (`#btnPopoverClose`) inside `#statusPopover` failed to close modal (`closed_on_btn: false`) | `alerts.html` used mismatched legacy `.popover`/`#btnPopoverClose` markup without `#statusPopoverList` and `AlertsPageController.refresh()` never invoked `window.StatusCluster.update(...)` | **FIXED** |
| 3 | `aquaculture.html` Parameter Availability Matrix (`#param-matrix-heading`) | Displayed static hardcoded placeholder numbers (`28.5 °C`, `6.8 mg/L`, `7.6 pH`, `14.2 NTU`), omitted Ammonia row, and mislabeled live DHT11 proxy as `Simulated` | Matrix `<tbody>` had no dynamic DOM ID and was never updated by `refreshSpeciesTelemetry()` | **FIXED** |
| 4 | `aquaculture.html` & `mushroom.html` `#cardAssessment` (`#aiRiskPill`, `#aiMethodTag`, `#aiStatusExplanation`) | Assessment card stayed frozen with static Tilapia (`28.5 °C`) and Oyster (`20.5 °C`) prose across all species and changing live readings | `refreshAIPredictions()` in `dashboard.js` populated hidden `#aiInsightsBody` without updating `#aiRiskPill`, `#aiMethodTag`, or `#aiStatusExplanation` | **FIXED** |
| 5 | `poultry.html` & domain pages `#farmUnitText` | Sub-header stayed frozen on `Unit #2 • Broiler Shed` even when `Layer Chicken`, `Country Chicken (Desi)`, or `Turkey` was selected | `renderSpeciesProfile()` updated hidden species spans without updating `#farmUnitText` | **FIXED** |
| 6 | Domain pages (`poultry.html`, `mushroom.html`, `aquaculture.html`) `#statusCluster` | Topbar device indicator remained initial `Awaiting` on domain pages after telemetry refresh | `refreshSpeciesTelemetry()` did not call `window.StatusCluster.update(health, readings)` | **FIXED** |
| 7 | `overview` (`index.html`), `charts.js`, & navigation (prior phase remediation verified live) | Duplicate `Dashboard / Overview` nav label, individual alert cards on Overview, `Unit #undefined` labels on Edge Devices, UTC timezone shift (`+5h30m`) in Chart.js, blank species charts on Unit #2/#3 switches, and tablet horizontal overflow | Addressed prior edits; verified end-to-end across all 4 viewports | **FIXED** |
| 8 | Existing `poultry` MySQL alert row (`Thermal Stress Alert`) prose | Existing active `alerts` DB row for Poultry `indoor_temperature` stores descriptive `reason`/`action` text referencing a mushroom room | Historical/seeded record in MySQL `alerts` table predating domain KB separation (verified `test_alert_kb_domain_separation_poultry_vs_mushroom` passes for newly generated alerts) | **NOT REPRODUCED** (in backend generation) / Preserved untouched in MySQL |

---

## 5. Root Cause Summary & Applied Fixes

- **`frontend/css/style.css`:** Added `flex-wrap: wrap; gap: 6px;` to `.metric-header` and compact sizing (`font-size: 10px; padding: 2px 7px;`) to `.metric-card.hero .badge-prov` so hero provenance badges wrap cleanly at `1366x768` and smaller widths with zero clipping.
- **`frontend/alerts.html`:** Replaced legacy `#statusPopover` markup with standard `.popover-backdrop.hidden#statusPopover`, `.btn-popover-close`, and `#statusPopoverList`; updated `AlertsPageController.refresh()` to build `options` first, fetch `/api/v1/health` and `/api/v1/dashboard/summary` alongside `/api/v1/alerts`, and update `window.StatusCluster`.
- **`frontend/aquaculture.html`:** Assigned `id="aquaParamMatrixBody"` to the Parameter Availability Matrix `<tbody>`.
- **`frontend/js/dashboard.js`:**
  - Updated `renderSpeciesProfile()` to set `#farmUnitText` per selected domain & species (`Unit #2 • Turkey Shed`, `Unit #1 • Rohu Pond`, etc.).
  - Added live rendering of `#aquaParamMatrixBody` inside `refreshSpeciesTelemetry()` across all 5 Aquaculture parameters (`Ambient Temperature Proxy` + 4 Prototype Data parameters + `DS18B20 Submerged Probe Unavailable`).
  - Updated `refreshAIPredictions()` to dynamically update `#aiRiskPill`, `#aiMethodTag`, and `#aiStatusExplanation` across Tilapia/Rohu/Catla/Common Carp and Oyster/Button/Milky/Shiitake using live sensor values and backend prediction metadata (`Threshold demo`, `Rule-based`, `Direct formula`).
  - Added `window.FarmAPI.getHealth()` + `window.StatusCluster.update(healthRes, readings)` inside `refreshSpeciesTelemetry()` so topbar hardware status stays synchronized on domain pages.

---

## 6. Files Modified (Frontend Audit & Remediation)

- `frontend/index.html`
- `frontend/alerts.html`
- `frontend/poultry.html`
- `frontend/mushroom.html`
- `frontend/aquaculture.html`
- `frontend/js/dashboard.js`
- `frontend/js/charts.js`
- `frontend/js/api.js`
- `frontend/css/style.css`
- `docs/final_browser_audit_report.md` (new report)
- `docs/screenshots/*.png` (verification screenshots)

---

## 7. API Verification Results

- `GET /api/v1/health`: HTTP `200`, `status: "healthy"`, `storage_mode: "persistent_mysql"`, `is_persistent: true`, `database.engine: "mysql-8.0"`.
- `GET /api/v1/dashboard/summary`, `GET /api/v1/telemetry/latest`, `GET /api/v1/telemetry/history`, `GET /api/v1/telemetry/hardware-status`, `GET /api/v1/alerts`, `GET /api/v1/alerts/summary`, `POST /api/v1/predictions/evaluate`, `GET /api/v1/prototype-mode`: Zero HTTP `4xx`/`5xx` failures observed in browser network logs across all interactive flows.
- ESP32 Serial Bridge (`COM3`) active and streaming live DHT11, soil moisture ADC (`GPIO 34`), and MQ-135 (`GPIO 35`) readings to Units #3 and #2 (`DS18B20` honestly marked `ds18b20_detected: False` -> `Unavailable`).

---

## 8. Chart Verification Results

| Page | Canvas ID | Verified Status | Observations |
|---|---|---|---|
| Overview | `overviewTrendsChart` | **PASS** | Renders `1094x230` dual-axis lines (`Room Temperature °C`, `Relative Humidity %` / Poultry tab 60 points), local IST time labels, live table toggle works (`50` rows) |
| Alerts | `alertsPageFreqChart` | **PASS** | Renders `1094x230` stacked bar frequency chart (`Critical`, `Warning`, `Information`) across 3 logged days |
| Poultry | `domainTimeSeriesChart` | **PASS** | Renders `707x230`, 2 datasets, 100 labels across all 4 species + table view toggle |
| Mushroom | `domainTimeSeriesChart` & `mushroomIndexesChart` | **PASS** | Both render `514x230`, 2 datasets, 50 labels across all 4 species + table view toggles; uncalibrated labels intact |
| Aquaculture | `domainTimeSeriesChart` | **PASS** | Shows explicit empty state `#chartEmptyState` (`No historical data available yet for <species> within 24H`) with zero collapsed containers or console errors |

---

## 9. Sensor Provenance Verification

- **Aquaculture (`5` parameters):** `Water Temperature` consistently displays `Ambient Temperature Proxy` badge sourced from live DHT11 `GPIO 4` with `DS18B20: Not Connected`; `Dissolved Oxygen`, `pH Level`, `Turbidity (NTU)`, and `Ammonia (NH3)` display `Prototype Data (Simulated)`. Parameter Availability Matrix matches live tiles and explicitly marks `DS18B20 Submerged Probe` (`GPIO 18`) as `Unavailable`.
- **Poultry (`3` parameters + THI):** `Indoor Temperature` and `Relative Humidity` display `Hardware Live`; `Ammonia Gas (ppm)` displays `Prototype Data (Simulated)`; Heat-Stress Index shows `Direct formula` (`NRC Analytical THI`).
- **Mushroom (`5` parameters + DS18B20 tile):** `Air Temp (DHT11)`, `Humidity (DHT11)`, `Medium Moisture` (`idx`, `Uncalibrated`), and `Air Quality (MQ-135)` (`idx`, `Uncalibrated`) display `Hardware Live`; `Carbon Dioxide (CO2)` displays `Prototype Data (Simulated)`; `#tileDs18b20` displays `Unavailable` with no numeric fabrication.
- **Prototype Mode Toggle:** Verified toggling `ON -> OFF -> ON` updates UI provenance state cleanly and restores `ON` cleanly.

---

## 10. Responsive Design Results (4 Viewports × 5 Routes)

All 20 viewport/route checks reported:
- `overflow: false` (`scrollWidth === clientWidth`) on `1440x900`, `1366x768`, `768x1024`, and `390x844`.
- `clippedCount: 0` across all 20 checks after fixing hero metric header wrapping.
- All 5 sidebar links visible on Desktop/Laptop (215px × 36px), Tablet collapsed rail (47px × 38px), and Mobile fixed bottom nav bar (44px × 55px).

---

## 11. Automated Test Results

- **JavaScript Syntax Check (`node --check`):** Passed (`exit code 0`) on `api.js`, `charts.js`, `dashboard.js`, `status-cluster.js`, `theme.js`, and `icons.js`.
- **Full Python + Playwright Regression (`py -m pytest tests/ -q` after final edit; `py -m pytest tests/ -v` prior full verbose confirmation):**
  - **192 passed**, 0 failed, 17 pre-existing Starlette deprecation warnings (`22.72s`).
  - Covers API routes, Emerson NH₃ unit equilibrium (`17/14` factor), threshold precedence, hardware priority/proxy/uncalibrated enforcement, Monochrome Instrument CSS/RGB tokens, Chart.js specs, and stubbed offline/degraded Playwright E2E scenarios.

---

## 12. Remaining Known Issues

1. **Historical Poultry Temperature Alert Wording in Live DB Row:** An existing active row in MySQL `alerts` for Poultry (`indoor_temperature`) still carries legacy room description wording (`"controlled-environment mushroom room"`); newly triggered alerts use domain-separated descriptions (`test_alert_kb_domain_separation_poultry_vs_mushroom` passes), and production DB records were left untouched per strict non-destructive policy.
2. **External Weather Fallback:** In offline/timeout scenarios against Open-Meteo (`api.open-meteo.com`), the weather panel cleanly falls back to `"Offline Mock Weather"` without blocking UI rendering (`status-200`).

---

## 13. Verification Screenshots (`docs/screenshots/`)

- `overview_desktop.png`, `overview_mobile.png`, `overview_trends_repaired.png`
- `alerts_desktop.png`, `alerts_mobile.png`
- `poultry_desktop.png`, `poultry_turkey_species.png`
- `mushroom_desktop.png`, `mushroom_shiitake_species.png`
- `aquaculture_desktop.png`, `aquaculture_rohu_species.png`
