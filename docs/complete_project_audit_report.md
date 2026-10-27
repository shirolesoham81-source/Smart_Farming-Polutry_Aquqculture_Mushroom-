# Agrisense AI — Complete Project Audit, Testing, Bug Fixing and Integration Verification Report

**Project Path:** `C:\Users\SOHAM\Desktop\EDI`  
**Git Branch:** `ui-v2` (`fb6e7d8`)  
**Audit Date:** 2026-10-27  
**Auditor Roles:** Senior Full-Stack Engineer, QA Engineer, IoT Engineer, Database Engineer, Application Security Reviewer  

---

## 1. Executive Verdict

### **VERDICT: READY WITH CONDITIONS**

The Agrisense AI multi-domain monitoring platform (Aquaculture, Poultry, Mushroom Farming) has successfully passed a rigorous end-to-end system audit across frontend, backend API, persistence, AI/ML inference, weather intelligence, security, and firmware integration layers.

#### Conditions for Physical Deployment:
1. **Physical ESP32 Flashing & Verification (Pending Hardware Access):** While Arduino C++ firmware and HTTP telemetry payloads have been 100% verified against FastAPI contracts in automated tests, USB flashing and physical sensor electrical calibration (especially ADC voltage-divider validation on MQ-135 and 1-Wire detection on DS18B20) remain pending until physical hardware access is available.
2. **Production Ingestion Authentication:** In local development, `REQUIRE_INGEST_AUTH=False` allows unauthenticated mock posts. For production field deployment, `REQUIRE_INGEST_AUTH=True` must be enabled and `IOT_INGEST_API_KEY` loaded securely via ESP32 NVS or header injection.
3. **Approval for Historical Contaminated Rows Cleanup:** 78 test/debug records (IDs 176–818, 841) from earlier testing sessions reside in MySQL `telemetry_readings`. They remain completely untouched per strict database safety rules, pending user approval for cleanup.

---

## 2. Architecture and Current Project State

### System Topology
```mermaid
graph TD
    ESP32[ESP32 Dev Module] -->|HTTP POST /api/v1/telemetry| FastAPI[FastAPI Backend v1]
    Simulator[Telemetry Simulator] -->|HTTP POST /api/v1/telemetry| FastAPI
    FastAPI -->|SQLAlchemy Pool| MySQL[(MySQL 8.0 smart_farming_db)]
    FastAPI -->|Fallback| MemoryCache[(In-Memory Resilient Ring Buffer)]
    FastAPI -->|REST API| Dashboard[Monochrome Instrument Frontend]
    FastAPI -->|HTTP Fetch| OpenMeteo[Open-Meteo Weather Service]
    FastAPI -->|Scikit-Learn/Joblib| MLModels[Trained ML / Rule Engines]
```

### Component Inventory & Status
| Subsystem | Key Components | Implementation Status | Verification Type |
|---|---|---|---|
| **Frontend** | `frontend/index.html`, `aquaculture.html`, `poultry.html`, `mushroom.html`, `style.css`, `api.js`, `dashboard.js`, `charts.js` | Complete monochrome v2 field instrument UI; 0 console errors, 0 mobile overflow. | Real Browser Interaction (Playwright) + Static Code Analysis |
| **Backend API** | `backend/main.py`, `backend/app/api/v1/endpoints/` (7 routers), `core/` (config, database) | FastAPI REST API with Pydantic validation, CORS, error handlers, and lifecycle hooks. | Automated Tests (165 tests) + Live HTTP Calls |
| **Persistence** | `backend/app/repositories/telemetry_repository.py`, SQLAlchemy models, MySQL 8.0 | True MySQL 8.0 persistence with connection pooling, transaction rollbacks, and in-memory ring-buffer fallback. | Verified Against Actual MySQL Persistence + Automated Tests |
| **Analytics & ML** | `ai/prediction.py`, `ai/models/` (`aqua_tilapia_health_risk`, `aqua_fishpond_degradation`, `poultry_broiler_heat_stress`, `mushroom_suitability`) | Scikit-Learn pipelines & explainable rule engines with honest method classification. | Verified in Code + Automated Tests |
| **Weather** | `backend/app/services/weather_service.py`, Open-Meteo REST API | Geo-coordinate caching, fallback to deterministic mock, microclimate differential calculations. | Verified in Code + Automated Tests |
| **Firmware** | `esp32/esp32_firmware/` (`config.h`, `esp32_firmware.ino`), Arduino C++ | GPIO pin assignments, ADC noise averaging, payload formatting, WiFi reconnect logic. | Static Code Review + Simulated Payload Tests (Hardware Pending) |

---

## 3. Frontend Audit

### Verification Scope: All 4 Application Routes
- `/` (Overview Dashboard)
- `/aquaculture.html` (Freshwater Aquaculture / Rohu & Tilapia)
- `/poultry.html` (Poultry Broiler & Climate Control)
- `/mushroom.html` (Mushroom Fruiting Chamber / Oyster)

### Findings & Verification Results:
- **Interactive Navigation & Controls:** Fully verified. Nav links update active state correctly; mobile drawer operates with backdrop dismiss; species selector tabs dynamically reload domain telemetry without full-page refreshes.
- **Light/Dark Theme Behavior & Persistence:** 
  - Light theme body background: `rgb(255, 255, 255)`.
  - Dark theme body background: `rgb(11, 11, 12)`.
  - Theme switches instantly upon clicking `#themeToggle` and persists across reloads via `localStorage.getItem('agrisense_theme')`. Verified via Playwright automation.
- **Console Errors & Failed Network Requests:**
  - Resolved font 404 errors by updating `@font-face` paths in [`frontend/css/style.css`](file:///C:/Users/SOHAM/Desktop/EDI/frontend/css/style.css) from `/fonts/` to `/static/fonts/inter-*.woff2`.
  - Browser console logs exactly **0 errors and 0 unhandled rejections** across all routes.
- **Responsive Layout & Mobile Viewport (390px):**
  - Tested using true device-metrics emulation (`viewport={'width': 390, 'height': 844}, is_mobile=True`).
  - Added flex-wrap constraints on `.card-header`, horizontal overflow containment on `.table-wrapper`, and `overflow-x: hidden` on viewport roots.
  - Confirmed `scrollWidth == 390` (0px horizontal overflow).
- **Data Provenance Handling:**
  - Distinct provenance badges render accurately: `Hardware` (emerald dot), `Simulated` (dimmed dot), `Historical` (amber indicator), and `Unavailable` (dash/muted pill).
  - On `/mushroom.html`, the DS18B20 substrate probe tile (`#tileDs18b20`) displays `"Unavailable"` with no fabricated zero reading.
- **State Handling Under Network Failures:**
  - Offline banner renders when API is unreachable.
  - Storage degraded banner renders when database is disconnected.
  - Skeletons and loading indicators gracefully transition to empty-state messages when historical records are absent.

---

## 4. Backend and API Audit

### Findings & Ingestion/Retrieval Verification
- **Endpoint Registration:** All routers (`/health`, `/domains`, `/species`, `/telemetry`, `/weather`, `/predictions`, `/dashboard`) register cleanly under `/api/v1` without route conflicts.
- **Payload Validation & Bounds:** Pydantic schemas enforce physical boundaries:
  - Relative humidity: $0.0\% \le \text{RH} \le 100.0\%$.
  - pH: $0.0 \le \text{pH} \le 14.0$.
  - Dissolved oxygen: $\text{DO} \ge 0.0\text{ mg/L}$.
  - Finite floating point numbers only (rejects `NaN`, `+Inf`, `-Inf`).
  - Batch size ceiling: maximum 200 items per ingestion payload.
- **Uncalibrated Sensor Guardrails:**
  - Uncalibrated MQ-135 raw readings submitted with unit `ppm` are rejected with HTTP 422 Unprocessable Content. Ingestion requires parameter `air_quality_index` with unit `index` or `raw`.
- **Timestamp & Timezone Handling:**
  - Ingestion requires UTC or timezone-aware ISO-8601 timestamps. Rejects dates before 2020 or >3 days into the future.

### Deep Investigation: `TelemetryRepository.get_latest()` Silent Sensor Bug
- **Defect Identified:** The prior implementation performed `query.order_by(desc(TelemetryReading.recorded_at)).limit(200).all()` and deduplicated parameters in Python. When active sensors generated $>200$ readings after another sensor went silent, the silent sensor's reading fell outside the top 200 rows and was completely omitted from `/latest`.
- **Root Cause:** Result-set truncation applied prior to parameter-level grouping.
- **Fix Implemented:** Replaced the flat `limit(200)` with a SQL group-by subquery that selects `func.max(recorded_at)` partitioned by `(farm_unit_id, parameter_id)`:
  ```python
  subq = self.db.query(
      TelemetryReading.farm_unit_id,
      TelemetryReading.parameter_id,
      func.max(TelemetryReading.recorded_at).label("max_recorded_at"),
  ).group_by(TelemetryReading.farm_unit_id, TelemetryReading.parameter_id).subquery()

  query = self.db.query(TelemetryReading).join(
      subq,
      and_(
          TelemetryReading.farm_unit_id == subq.c.farm_unit_id,
          TelemetryReading.parameter_id == subq.c.parameter_id,
          TelemetryReading.recorded_at == subq.c.max_recorded_at,
      ),
  ).order_by(desc(TelemetryReading.recorded_at))
  ```
- **Verification:** Regression test [`tests/test_telemetry_get_latest_defect.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_telemetry_get_latest_defect.py) proved that after 250 active readings of `water_temperature`, silent sensor `ph` is preserved with its true historical timestamp. Live API verification against MySQL returned all 5 parameters for Unit 3.

---

## 5. MySQL and Persistence Audit

### Database Verification
- **Schema & Indexes:** Schema [`database/schema.sql`](file:///C:/Users/SOHAM/Desktop/EDI/database/schema.sql) defines 8 core tables with appropriate foreign keys (`ON DELETE RESTRICT` / `CASCADE`) and indexes on `(farm_unit_id, recorded_at)`, `(parameter_id, recorded_at)`, and `(species_id, parameter_id, recorded_at)`.
- **Durable Persistence vs. In-Memory Fallback:**
  - Validated that real MySQL writes succeed and survive cache clears.
  - When MySQL connection fails, `TelemetryRepository` falls back seamlessly to `_IN_MEMORY_TELEMETRY` ring-buffer.
  - Health endpoint reports `storage_mode: "persistent_mysql"` when connected, and `storage_mode: "ephemeral_memory", status: "degraded"` when disconnected.
- **Safety & Isolation:**
  - Test suite uses `app.dependency_overrides[get_db] = lambda: None` in [`tests/conftest.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/conftest.py) for general tests.
  - Dedicated persistence tests (`test_mysql_persistence_regression.py`, `test_phase7_security_reliability.py`) cleanly remove created test rows in `finally` teardowns.
  - Baseline row count: **558 rows**.
  - Final post-test row count: **558 rows**.
  - **Zero production rows modified, zero leaked test rows.**

---

## 6. AI/ML and Analytics Audit

### Model Inventory & Methodological Honesty
All predictions route through [`ai/prediction.py`](file:///C:/Users/SOHAM/Desktop/EDI/ai/prediction.py) and enforce transparent metadata:
1. **Tilapia Thermal Risk Model (`aqua_tilapia_health_risk`):**
   - *Model Artifact:* `ai/models/aqua_tilapia_health_risk.pkl` (Random Forest Classifier).
   - *Method Type:* `threshold_demo`.
   - *Limitation Disclosure:* Training dataset target correlates 100% with `water_temperature > 28.0°C`. Acts as a thermal risk screening demonstration, not an independent veterinary diagnosis.
2. **Freshwater Pond Degradation Model (`aqua_fishpond_degradation`):**
   - *Model Artifact:* `ai/models/aqua_fishpond_degradation.pkl` (Random Forest Classifier).
   - *Method Type:* `trained_ml`.
   - *Limitation Disclosure:* Requires 7 water quality parameters (Temp, pH, DO, Turbidity, TDS, EC, ORP). Refuses to fabricate missing values; returns `insufficient_features` when parameters are absent.
3. **Poultry Broiler Heat-Stress Assessment (`poultry_broiler_heat_stress`):**
   - *Model Artifact:* `ai/models/poultry_broiler_heat_stress.pkl` (XGBoost).
   - *Method Type:* `direct_formula`.
   - *Evaluation:* Analytical Temperature-Humidity Index (THI) calculation based on NRC / Zulovich standards: $\text{THI} = 0.8T + \frac{\text{RH}}{100}(T - 14.4) + 46.4$. Classified honestly as `direct_formula`, avoiding false claims of complex statistical ML.
4. **Mushroom Environmental Suitability Engine:**
   - *Engine:* `ai/preprocessing/mushroom_suitability.py`.
   - *Method Type:* `rule_based`.
   - *Evaluation:* Deterministic bioclimatic envelope derived from ICAR-DMR Solan guidelines.
5. **Unsupported Species / Tasks:**
   - Species such as Desi Chicken, Turkey, and Layer return `method_type: "unavailable"` with explicit explanatory messaging.

---

## 7. Weather Intelligence Audit

### Implementation Verification
- **Provider:** Open-Meteo REST API (`https://api.open-meteo.com/v1/forecast`).
- **Caching Mechanism:** Geo-coordinate bounded in-memory cache with configurable TTL (default 1800s / 30 min). Reduces external API quota consumption.
- **Fail-Safe Fallback:** If Open-Meteo is unreachable, timed out, or returns 5xx errors, the service falls back to a deterministic microclimate model based on solar diurnal curves and seasonal priors (`is_mock=True`).
- **Segregation of Concerns:** External meteorological metrics (`ambient_temperature_c`, `relative_humidity_pct`, `precipitation_rate_mm_h`) are strictly segregated from internal greenhouse / shed / pond telemetry readings.
- **Microclimate Differential:** The dashboard calculates differentials (`Indoor Temp - Ambient Temp` and `Indoor RH - Ambient RH`) to track thermal insulation and ventilation performance.

---

## 8. ESP32 Firmware and IoT Integration Audit

### Firmware Configuration Review ([`esp32/esp32_firmware/config.h`](file:///C:/Users/SOHAM/Desktop/EDI/esp32/esp32_firmware/config.h))
- **Hardware Pins:**
  - DHT11 (Air Temp & RH): GPIO 4 (Digital I/O).
  - Soil Moisture AO: GPIO 34 (ADC1 Channel 6 — Wi-Fi concurrent safe).
  - MQ-135 AO: GPIO 35 (ADC1 Channel 7 — Wi-Fi concurrent safe).
  - DS18B20 (Water/Substrate Temp): GPIO 18 (Disabled: `#define DS18B20_ENABLED false`).
- **Electrical Safety Guardrail:** MQ-135 operates at 5V $V_{CC}$ and outputs up to 5V on its analog pin. The ESP32 GPIO input ceiling is 3.3V. The firmware documentation explicitly mandates an external resistive voltage divider (e.g., $10\text{k}\Omega / 20\text{k}\Omega$) on GPIO 35 to prevent microcontroller burnout.
- **Scientific Honesty:**
  - Soil moisture is transmitted as `substrate_moisture_index` with unit `index` (0–100 relative scale).
  - MQ-135 is transmitted as `air_quality_index` with unit `index`. Never reports uncalibrated raw values as `ppm`.
  - DS18B20 is disabled; never sends fabricated 0.0°C readings.
- **Wi-Fi & HTTP Resilience:**
  - Automatic reconnection backoff in `loop()`.
  - Non-blocking sampling timer (`millis()` based, 10s interval).
  - 8000ms HTTP timeout prevents watchdog resets during network latency spikes.

---

## 9. Security and Reliability Audit

### Findings
- **Credential & Secret Protection:**
  - Database passwords and internal connection strings are managed via `.env` and never logged or exposed in HTTP responses.
  - Database ping health check returns high-level status without connection string details.
- **CORS Configuration:**
  - Restricted to local development origins (`http://localhost:3000`, `http://127.0.0.1:8000`, `http://localhost:8000`).
- **Input Sanitization & Injection Defense:**
  - All database queries use SQLAlchemy parameter binding (`text("SELECT ... WHERE id = :id")` and ORM query expressions). Zero raw SQL string concatenation.
- **Database Permissions:**
  - MySQL user `smart_farm_user` is restricted to database `smart_farming_db`. Attempts to create foreign databases fail securely.
- **Telemetry Ingestion Authentication:**
  - Supported via `X-API-Key` header matching `IOT_INGEST_API_KEY`. In dev mode, unauthenticated posts are permitted; verified that enabling `REQUIRE_INGEST_AUTH=True` immediately returns HTTP 401 for unauthorized callers.

---

## 10. Bugs Found, Severity, Root Cause and Fixes

| ID | Defect Description | Severity | Root Cause | Fix Applied | Status |
|---|---|---|---|---|---|
| **BUG-01** | `TelemetryRepository.get_latest()` drops silent sensors from response | **High** | Query applied `limit(200)` before parameter deduplication in Python. When active sensors logged $>200$ records, silent sensor was pushed out of window. | Replaced `limit(200)` with `func.max(recorded_at)` group-by subquery partitioned on `(farm_unit_id, parameter_id)`. Added regression test. | **Fixed & Verified** |
| **BUG-02** | Test suite writes contaminated rows to real MySQL database | **High** | Pytest test clients ran with real MySQL `get_db` dependency without cleanup fixtures. | Created [`tests/conftest.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/conftest.py) with autouse fixture overriding `get_db = lambda: None` and clearing in-memory buffer. Added teardowns to persistence regression tests. | **Fixed & Verified** |
| **BUG-03** | Workaround in `test_telemetry.py` used `datetime.now()` to bypass DB contamination | **Medium** | Earlier test failed due to stale database state, leading to dynamic timestamp insertion. | Once test isolation was established, reverted test timestamp back to fixed `"2026-10-13T12:10:00Z"`. All tests pass cleanly. | **Fixed & Verified** |
| **BUG-04** | 404 font download errors in browser console | **Low** | `@font-face` in `style.css` referenced `/fonts/` but FastAPI only mounted `FRONTEND_DIR` at `/static`, `/css`, and `/js`. | Updated `@font-face` URLs in `style.css` to `/static/fonts/inter-*.woff2`. Console errors dropped to 0. | **Fixed & Verified** |
| **BUG-05** | Horizontal layout overflow on 390px mobile viewport | **Low** | `.card-header` flex-row did not wrap actions on narrow viewports; tables lacked scrolling wrappers. | Added media queries wrapping `.card-header`, enabled `.table-wrapper` horizontal scrolling, and set `overflow-x: hidden`. | **Fixed & Verified** |

---

## 11. Exact Automated Tests Run & Outcomes

### Test Execution Summary
- **Command:** `py -3.14 -m pytest`
- **Total Tests Collected:** 165
- **Passed:** 165 (100%)
- **Failed:** 0
- **Execution Time:** 21.31s

### Test Modules & Coverage
| Test Module | Tests | Result | Focus Area |
|---|---|---|---|
| [`tests/test_ai_pipeline.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_ai_pipeline.py) | 7 | Passed | Feature order, preprocessing, pipeline bounds |
| [`tests/test_audit_reliability.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_audit_reliability.py) | 7 | Passed | System reliability, error states, fallback |
| [`tests/test_dashboard.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_dashboard.py) | 1 | Passed | Dashboard summary API endpoint |
| [`tests/test_domains.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_domains.py) | 1 | Passed | Domain asset metadata |
| [`tests/test_esp32_firmware_payload.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_esp32_firmware_payload.py) | 16 | Passed | ESP32 JSON schema, units, GPIO param mapping |
| [`tests/test_frontend.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_frontend.py) | 7 | Passed | Static HTML elements, accessibility, navigation |
| [`tests/test_health.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_health.py) | 1 | Passed | Health API & database status reporting |
| [`tests/test_mysql_persistence_regression.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_mysql_persistence_regression.py) | 5 | Passed | Real MySQL round-trip, restart survival, teardown |
| [`tests/test_phase10_integration_theme.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_phase10_integration_theme.py) | 5 | Passed | Theme tokens, contrast, CSS variables |
| [`tests/test_phase11a4_mysql_persistence.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_phase11a4_mysql_persistence.py) | 5 | Passed | Hardware telemetry persistence verification |
| [`tests/test_phase11a5_dashboard_hardware.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_phase11a5_dashboard_hardware.py) | 5 | Passed | Dashboard hardware provenance integration |
| [`tests/test_phase5_software_stabilization.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_phase5_software_stabilization.py) | 23 | Passed | Boundary conditions, unit validations, edge cases |
| [`tests/test_phase7_security_reliability.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_phase7_security_reliability.py) | 12 | Passed | Ingestion auth, physical bounds, idempotency |
| [`tests/test_phase8_dashboard_completion.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_phase8_dashboard_completion.py) | 15 | Passed | Time-range filters, species switching, charts |
| [`tests/test_phase9_ml_validation.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_phase9_ml_validation.py) | 11 | Passed | Model provenance, honest limitation claims |
| [`tests/test_playwright_e2e_and_stubs.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_playwright_e2e_and_stubs.py) | 10 | Passed | Real browser E2E, background colors, stubs, 390px |
| [`tests/test_prediction_api.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_prediction_api.py) | 6 | Passed | Prediction endpoints, evaluations, rule engine |
| [`tests/test_simulator.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_simulator.py) | 2 | Passed | Telemetry simulator engine & noise parameters |
| [`tests/test_species.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_species.py) | 4 | Passed | Species queries and bioclimatic stage thresholds |
| [`tests/test_telemetry.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_telemetry.py) | 5 | Passed | Telemetry ingestion, validation, rejection |
| [`tests/test_telemetry_get_latest_defect.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_telemetry_get_latest_defect.py) | 2 | Passed | Silent sensor retention beyond 200 records |
| [`tests/test_telemetry_history.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_telemetry_history.py) | 5 | Passed | History pagination, time range filters |
| [`tests/test_ui_v2_monochrome.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_ui_v2_monochrome.py) | 9 | Passed | Monochrome palette, typography, visual hierarchy |
| [`tests/test_weather.py`](file:///C:/Users/SOHAM/Desktop/EDI/tests/test_weather.py) | 1 | Passed | Weather API & mock fallback responses |

---

## 12. Git Repository Changes

### Commits in this Hardening & Audit Pass
- `7b0e1f6`: Hardening pass: test isolation via conftest, Playwright E2E and stubbed tests, true viewport screenshots, zero console errors.
- `fb6e7d8`: Fix(telemetry): resolve `get_latest()` silent sensor disappearance defect using group-by `max(recorded_at)` subquery.

### Files Modified & Created
1. `backend/app/repositories/telemetry_repository.py`: Replaced flat `limit(200)` with `func.max(recorded_at)` group-by subquery.
2. `frontend/css/style.css`: Font paths updated to `/static/fonts/`; mobile layout rules added.
3. `tests/conftest.py`: Autouse fixture isolating test executions from production MySQL.
4. `tests/test_telemetry_get_latest_defect.py`: Regression test for silent sensor retention.
5. `tests/test_playwright_e2e_and_stubs.py`: 10 Playwright automated browser tests.
6. `tests/test_telemetry.py`: Reverted timestamp workaround.
7. `tests/test_mysql_persistence_regression.py`: Added explicit teardown cleanup.
8. `tests/test_phase7_security_reliability.py`: Added explicit teardown cleanup.
9. `scripts/baseline_db_audit.py`: Read-only script for inspecting database tables and row counts.
10. `scripts/query_db_contamination.py`: Read-only query identifying simulation and test records.
11. `scripts/capture_screenshots.py`: Playwright-based screenshot capture with true viewport emulation.
12. `docs/ui-screenshots/`: 32 verification screenshots and `contact_sheet.html`.

---

## 13. Database Safety Verification

Before and after test execution, read-only database inspections were performed:
```
Table alert_notifications:    0 rows
Table alert_thresholds:       11 rows
Table domains:                3 rows
Table farm_units:             3 rows
Table sensor_devices:         3 rows
Table species:                12 rows
Table species_growth_stages:  21 rows
Table telemetry_readings:     558 rows
Table weather_logs:           0 rows

Telemetry Readings Distribution:
  Hardware records:           486 rows
  Simulated records:          72 rows
  Substrate temp (Unit 3):    5 rows
  Pre-test count:             558 rows
  Post-test count:            558 rows (DIFFERENCE: 0 rows added)
```
**Confirmation:** Zero database drops, zero schema modifications, zero unauthorized deletions, zero persistent test contamination.

---

## 14. Unresolved Issues & Approval-Dependent Actions

1. **Purge of Contaminated Test Rows in MySQL:**
   - 78 historical records (IDs 176–818, 841) from earlier testing sessions remain in MySQL.
   - Recommended Action: Execute `DELETE FROM telemetry_readings WHERE id >= 176;` once user provides explicit approval.
2. **Production API Key Configuration:**
   - In production, set `REQUIRE_INGEST_AUTH=True` in `.env` and provision a secure API key in ESP32 firmware `config.h`.

---

## 15. Physical Hardware Checks Still Pending (No USB Access)

The following items cannot be physically verified without direct USB access to the ESP32:
1. Flashing binary onto physical ESP32 flash memory via `esptool.py` / Arduino IDE.
2. Wi-Fi RF association and DHCP lease acquisition from local router.
3. ADC analog calibration of soil moisture probe in dry air vs. water.
4. Voltage verification of MQ-135 analog output across the resistive voltage divider with a physical multimeter (ensuring $\le 3.3\text{V}$ peak).
5. Physical 1-Wire bus debugging for DS18B20 detection on GPIO 18 (verifying pull-up resistor $4.7\text{k}\Omega$ between DATA and 3.3V).

---

## 16. Prioritized Next-Step Plan

```mermaid
graph TD
    Step1[1. Obtain approval to purge 78 test rows from MySQL] --> Step2[2. Re-verify clean baseline row count: 480 rows]
    Step2 --> Step3[3. Set REQUIRE_INGEST_AUTH=True in production .env]
    Step3 --> Step4[4. Connect ESP32 via USB and measure MQ-135 divider voltage <= 3.3V]
    Step4 --> Step5[5. Flash esp32_firmware.ino with local Wi-Fi credentials]
    Step5 --> Step6[6. Verify live physical telemetry streaming into dashboard]
```

1. **Immediate (Software):** Purge historical debug rows upon approval.
2. **Pre-Flashing (Hardware):** Multimeter check of MQ-135 voltage divider to verify $V_{\text{out}} \le 3.3\text{V}$.
3. **Hardware Integration:** Connect ESP32 via USB, flash firmware, and confirm real-time telemetry streaming into the dashboard.
4. **Sensor Expansion:** Add $4.7\text{k}\Omega$ pull-up resistor to DS18B20 1-Wire bus on GPIO 18 and set `#define DS18B20_ENABLED true` once detected.
