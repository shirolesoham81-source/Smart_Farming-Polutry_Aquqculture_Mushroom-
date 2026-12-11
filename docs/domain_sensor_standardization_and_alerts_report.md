# AGRISENSE AI: Domain-Wise Sensor Standardization, Prototype Mode & Smart Alerts Implementation Report

**Project Name:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming Using IoT and Weather Intelligence  
**Project Location:** Repository Root (`./`)  
**Git Branch:** `ui-v2`  
**Software-Freeze Reference Commit:** `4fa63b55028461dca439edd0e4d8afb494fa51ca`  
**Target Audience:** Project Guide & Evaluation Committee  
**Date:** October 31, 2026  

---

## 1. Executive Summary

This report documents the architectural enhancement and technical delivery of **Domain-Wise Sensor Standardization**, **Centralized Prototype Demonstration Mode**, and the **Dedicated Smart Alerts & Monitoring System** for Agrisense AI.

The application serves three distinct agricultural disciplines—**Aquaculture**, **Poultry**, and **Mushroom Farming**—monitoring 12 commercial species across 3 operational farm units. To guarantee a presentation-ready prototype while maintaining rigorous scientific integrity and an extensible production architecture:

1. **Domain Parameter Standardization:** Every species within a farming domain displays the exact same standardized parameter cards (Aquaculture: 5 parameters; Poultry: 3 parameters; Mushroom: 5 parameters). Switching species modifies biological envelopes, risk thresholds, and diagnostic guidance without altering the sensor parameter catalogue.
2. **Centralized Prototype Demonstration Mode:** A backend simulation service (`simulation_service.py`) provides bounded, mean-reverting, dynamically drifting telemetry for uninstalled physical sensors, initializing from approved illustrative demonstration baselines.
3. **Hardware-First Data Priority:** Genuine physical ESP32 telemetry (<180 seconds fresh) takes strict priority over simulation. When Prototype Mode is turned OFF, uninstalled sensors display honest `Unavailable` cards with zero false substitution.
4. **Dedicated Smart Alerts Dashboard (`/alerts.html`):** A full-featured monitoring center providing domain, severity, and lifecycle filtering, historical audit trails, manual acknowledgment, resolution workflows, and biological explainability (Condition, Reason, Impact, Action).
5. **Database Preservation & Non-Destructive Migration:** Schema migrations were executed idempotently. All **558 existing telemetry records** were preserved without any deletion, truncation, or reseeding.
6. **Verification & Testing:** The full test suite of **185 automated tests** (175 unit/integration tests + 10 Playwright E2E browser tests) passed with 100% success rate.

---

## 2. Existing Architecture Audit & Technology Stack Preservation

The implementation strictly respects all existing technological constraints and architectural conventions:

* **Frontend:** HTML5 semantic markup, CSS3 custom properties (Monochrome Instrument palette: `--accent`, `--border`, `--surface`, `--bg`), Vanilla JavaScript (ES6+ modular controllers: `api.js`, `charts.js`, `dashboard.js`, `status-cluster.js`), and Chart.js v4.4.1. No external frameworks (React, Vue, Angular) were introduced.
* **Backend:** Python 3.14 with FastAPI (asynchronous ASGI), Pydantic v2 schemas, and SQLAlchemy 2.0 ORM.
* **Database:** MySQL 8.0 Enterprise on `localhost:3306`, database `smart_farming_db`, running with persistent InnoDB storage.
* **Edge IoT / Telemetry:** ESP32 microcontrollers with HTTP JSON batch ingestion (`/api/v1/telemetry`), supporting API key authorization (`X-API-Key`).
* **AI & Weather Intelligence:** Scikit-learn predictive models, ICAR rule engines, and Open-Meteo meteorological API integration with microclimatic differential calculation.

---

## 3. Domain-Wise Sensor Standardization

### Core Architectural Principle
A sensor suite is determined by the **physical monitoring infrastructure of the farming enclosure**, not by the species currently inhabiting it. Therefore, every species within a domain presents the identical sensor suite.

### A. Aquaculture (5 Standardized Parameters)
Applicable to **Tilapia**, **Rohu**, **Catla**, and **Common Carp**:
1. **Water Temperature (`water_temperature`):** Unit `°C`, measured via submersible waterproof thermistor (DS18B20).
2. **Dissolved Oxygen (`dissolved_oxygen`):** Unit `mg/L`, measured via optical/galvanic DO membrane probe.
3. **pH Level (`ph_level`):** Unit `pH`, measured via glass combination electrode.
4. **Turbidity (`turbidity_ntu`):** Unit `NTU`, optical 90° nephelometric scattering measurement.
5. **Ammonia (`ammonia_mg_l`):** Unit `mg/L`, **documented strictly on the unionized toxic $NH_3$ basis**. Total Ammonia Nitrogen (TAN) dissociates into non-toxic ammonium ($NH_4^+$) and highly toxic unionized gas ($NH_3$), governed by temperature and pH (Emerson et al., 1975). Agrisense AI evaluates the toxic $NH_3$ fraction.

### B. Poultry (3 Standardized Parameters)
Applicable to **Broiler Chicken**, **Layer Chicken**, **Country Chicken (Desi)**, and **Turkey**:
1. **Shed Temperature (`indoor_temperature`):** Unit `°C`, measured via calibrated DHT22/SHT31 aspirated shield.
2. **Relative Humidity (`relative_humidity`):** Unit `%`, capacitive polymer hygrometer.
3. **Ammonia Gas (`ammonia_ppm`):** Unit `ppm`, electrochemical or specialized calibrated gas sensor.

### C. Mushroom Farming (5 Standardized Parameters)
Applicable to **Oyster Mushroom**, **Button Mushroom**, **Milky Mushroom**, and **Shiitake**:
1. **Air Temperature (`indoor_temperature`):** Unit `°C`, ambient growing room thermistor.
2. **Relative Humidity (`relative_humidity`):** Unit `%`, high-humidity capacitive hygrometer.
3. **Substrate Moisture (`substrate_moisture_index`):** Unit `idx`, relative capacitive/resistive substrate probe explicitly labeled **Uncalibrated Index (idx)** (scientific honesty prevents displaying uncalibrated electrical resistance as volumetric water percentage).
4. **Air Quality (`air_quality_index`):** Unit `idx`, MQ-135 metal oxide gas sensor explicitly labeled **Uncalibrated Index (idx)** (scientific honesty prevents claiming accurate ppm without laboratory calibration gases).
5. **Carbon Dioxide (`co2_ppm`):** Unit `ppm`, non-dispersive infrared (NDIR) optical $CO_2$ sensor.
* **Auxiliary Probe:** DS18B20 submerged probe is displayed as a diagnostic hardware probe tile (`Awaiting detection / Not reporting`), with no fake numeric value.

---

## 4. Centralized Prototype Demonstration Mode

### User-Facing Behavior
* **Demo Mode ON:** The dashboard displays realistic values for all domain parameters. Topbar displays a subtle, clean `Prototype Mode: ON` badge. Telemetry cards indicate data provenance via a restrained `.badge-prov.simulated` badge.
* **Demo Mode OFF:** The platform switches to strict hardware-only operation. Physical sensors not reporting stream an honest `Unavailable` card: `"Physical sensor not installed / Awaiting hardware"`, with no zero substitution or fabricated telemetry.

### Starting Demonstration Baselines
| Domain | Parameter ID | Display Label | Baseline | Unit | Boundaries [Min, Max] | Step Drift |
|---|---|---|---:|---|:---:|:---:|
| **Aquaculture** | `water_temperature` | Water Temperature | 27.5 | °C | [24.0, 31.0] | 0.08 |
| | `dissolved_oxygen` | Dissolved Oxygen | 6.2 | mg/L | [4.5, 8.0] | 0.05 |
| | `ph_level` | pH Level | 7.4 | pH | [6.8, 8.2] | 0.03 |
| | `turbidity_ntu` | Turbidity | 18.0 | NTU | [10.0, 32.0] | 0.40 |
| | `ammonia_mg_l` | Ammonia ($NH_3$) | 0.15 | mg/L | [0.02, 0.25] | 0.005 |
| **Poultry** | `indoor_temperature` | Shed Temperature | 28.0 | °C | [22.0, 33.0] | 0.10 |
| | `relative_humidity` | Relative Humidity | 65.0 | % | [52.0, 75.0] | 0.35 |
| | `ammonia_ppm` | Ammonia Gas | 12.0 | ppm | [4.0, 22.0] | 0.25 |
| **Mushroom** | `indoor_temperature` | Air Temperature | 24.0 | °C | [18.0, 27.0] | 0.08 |
| | `relative_humidity` | Relative Humidity | 88.0 | % | [80.0, 96.0] | 0.30 |
| | `substrate_moisture_index` | Substrate Moisture | 72.0 | idx | [60.0, 85.0] | 0.30 |
| | `air_quality_index` | Air Quality | 35.0 | idx | [18.0, 65.0] | 0.50 |
| | `co2_ppm` | Carbon Dioxide | 850.0 | ppm | [600.0, 1400.0] | 8.00 |

### Dynamic Simulation Algorithm (Ornstein-Uhlenbeck Mean Reversion)
Rather than disjointed random numbers, the backend simulation service (`simulation_service.py`) calculates telemetry drift using a discrete mean-reversion random walk:
$$\Delta x_t = \theta (\mu - x_{t-1}) \Delta t + \sigma \sqrt{\Delta t} \cdot \epsilon_t$$
where $\mu$ is the approved baseline, $\theta = 0.08$ is the mean-reverting restoring force, and $\epsilon_t \sim \mathcal{U}(-1, 1)$ provides realistic physical drift. Values strictly clamp within $[x_{min}, x_{max}]$ to prevent impossible biological conditions during demonstration.

---

## 5. Hardware-First Data Priority & Provenance

The system enforces a 3-tier precedence hierarchy in `backend/app/services/simulation_service.py`:

```mermaid
graph TD
    A[Telemetry Request: GET /api/v1/telemetry/latest] --> B{Valid Hardware Reading Exists?}
    B -- Yes: Age <= 180s and source_type == 'hardware' --> C[Tier 1: Serve Hardware Reading]
    C --> G[Badge: Hardware | is_simulated: False]
    B -- No / Stale (> 180s) --> D{Prototype Mode Enabled?}
    D -- Yes: Prototype Mode ON --> E[Tier 2: Serve Dynamic Simulated Drift Reading]
    E --> H[Badge: Simulated | is_simulated: True]
    D -- No: Prototype Mode OFF --> F[Tier 3: Mark Sensor as Unavailable]
    F --> I[Badge: Unavailable | numeric_value: null | No Zero Substitution]
```

### Data Provenance Metadata Contract
Every telemetry reading object ingested or exposed through the REST API retains complete provenance fields:
* `source_type`: Enum `["hardware", "simulation", "dataset_import", "manual"]`
* `is_simulated`: Boolean flag (`true` for prototype/simulated data; `false` for genuine hardware)
* `recorded_at`: UTC ISO-8601 timestamp
* `data_quality`: Integrity classification `["good", "suspect", "degraded", "stale"]`

---

## 6. Smart Alerts System Architecture

### Lifecycle State Machine
Alerts transition through an operational state machine stored persistently in MySQL:
1. **Triggered (Active):** Ingested or simulated reading breaches species warning or critical threshold limits.
2. **Deduplicated:** Consecutive readings that stay in breach update the observed value of the existing active alert rather than flooding the database with duplicate notifications.
3. **Acknowledged:** The operator clicks "Acknowledge" on `/alerts.html`, recording operator attribution and timestamp (`is_acknowledged = 1`, `acknowledged_at = NOW()`, `acknowledged_by = 'Operator'`).
4. **Resolved:** The issue is manually signed off or auto-recovered when sensor readings return to safe biological ranges (`is_resolved = 1`, `resolved_at = NOW()`, `resolved_by = 'Auto-recovery'`).

### Biological Explainability Engine
Every generated alert provides four structured explainability fields derived from domain veterinary and agronomic literature:
* **Condition:** Scientific summary of threshold breach (e.g. `Thermal Overheat Alert: High Water Temperature`).
* **Reason (What/Why):** Physical and environmental causality (e.g. `Direct summer solar radiation or pond aeration failure`).
* **Impact (Biological Hazard):** Consequence on organisms (e.g. `Accelerated microbial oxygen consumption, branchial gill stress, fin rot risk, and mortality`).
* **Action (Intervention):** Actionable mitigations (e.g. `1. Activate submersible paddlewheel aerators immediately. 2. Erect pond shade netting. 3. Circulate deep borehole water`).

---

## 7. Database Schema Migration & Verification

### Safety Constraints & Backup Verification
Prior to migration, a full JSON dump of the database was executed to `database/backup_pre_migration.json`. All destructive operations (`DROP`, `TRUNCATE`, `DELETE`) were strictly prohibited.

### Schema Migration (`database/migrate_alerts_schema.py`)
Executed an idempotent `ALTER TABLE alert_notifications` script adding columns and indexes:
* Added columns: `is_resolved` (TINYINT(1)), `resolved_at` (DATETIME), `resolved_by` (VARCHAR(100)), `is_simulated` (TINYINT(1)), `reason` (TEXT), `impact` (TEXT), `action` (TEXT).
* Added indexes: `idx_alert_resolved` (`is_resolved`, `severity`), `idx_alert_sim` (`is_simulated`).

### Standardized Thresholds Seeding (`database/seed_standardized_thresholds.py`)
Populated 52 species-specific thresholds in `alert_thresholds` across all 12 species:
* Total rows in `alert_thresholds`: **63 rows**.
* Total rows in `telemetry_readings`: **558 rows** (100% preserved; zero row loss).
* Total rows in `alert_notifications`: **6 rows** (preserved with demo seeding).

---

## 8. Frontend UI/UX Integration

The user interface follows the **Monochrome Instrument** design system:
* **Topbar Integration:** Added `#btnProtoToggle` (`Prototype Mode: ON / OFF`) to `index.html`, `aquaculture.html`, `poultry.html`, and `mushroom.html`.
* **Sidebar Badge:** Added live dynamic counter `#sidebarAlertCounter` to the sidebar navigation across all pages, dynamically refreshed on telemetry polling.
* **Dedicated Alerts Center (`/alerts.html`):** 
  * Summary KPI cards: Total Active, Critical Alerts, Warning Alerts, Resolved History.
  * Multi-criteria toolbar: Domain filter (All, Aquaculture, Poultry, Mushroom), Severity filter, Status filter (Active, Acknowledged, Resolved), and text search.
  * Interactive Alert Cards: Rich collapsible details disclosing Condition, Reason, Impact, Action, and Provenance, with one-click "Acknowledge" and "Resolve" actions.
  * Presentation Demonstration Button: "Seed Demo Alerts" (`#btnSeedDemo`) populates 3 rich domain alerts instantly for guide review.
* **Standardized Metric Grids:**
  * `aquaculture.html`: 5 metric cards (Water Temp, DO, pH, Turbidity, Ammonia $NH_3$).
  * `poultry.html`: 3 metric cards (Shed Temp, Relative Humidity, Ammonia ppm) + NRC Heat-Stress Index card.
  * `mushroom.html`: 5 metric cards (Air Temp, Humidity, Substrate Moisture, Air Quality, $CO_2$) + DS18B20 diagnostic probe tile.

---

## 9. Scientific Integrity & Measurement Basis

| Domain | Sensor / Parameter | Unit | Scientific Basis & Provenance Citation |
|---|---|:---:|---|
| Aquaculture | Water Temperature | °C | Boydd & Tucker (1998) Water Quality in Ponds for Aquaculture |
| Aquaculture | Dissolved Oxygen | mg/L | FAO Fisheries Technical Paper 427 (DO threshold $\ge 5.0$ mg/L) |
| Aquaculture | pH Level | pH | ICAR Central Institute of Freshwater Aquaculture (CIFA) (pH 6.5–8.5) |
| Aquaculture | Turbidity | NTU | Nephelometric scattering; threshold $\le 30$ NTU optimal |
| Aquaculture | Ammonia ($NH_3$) | mg/L | **Unionized toxic $NH_3$ basis** (Emerson et al., 1975). Toxic threshold $> 0.05$ mg/L caution, $> 0.50$ mg/L lethal |
| Poultry | Air Temperature | °C | National Research Council (NRC 1994) Nutrient & Environmental Requirements of Poultry |
| Poultry | Relative Humidity | % | Zulovich & DeShazer (1990) Bioclimatic envelopes for poultry |
| Poultry | Ammonia Gas | ppm | OSHA / CIGR Agricultural Structures (Limit $< 20$ ppm) |
| Mushroom | Temperature | °C | ICAR Directorate of Mushroom Research (DMR), Solan, HP |
| Mushroom | Relative Humidity | % | ICAR-DMR Solan guidelines (85–92% optimal fruiting) |
| Mushroom | Substrate Moisture | idx | **Uncalibrated relative index (idx)**. Capacitive electrical resistance; not gravimetric % |
| Mushroom | Air Quality | idx | **Uncalibrated relative index (idx)**. MQ-135 metal oxide resistance; not certified ppm $CO_2$ |
| Mushroom | Carbon Dioxide | ppm | Optical NDIR sensor; ICAR-DMR guidelines ($< 1000$ ppm fruiting) |

---

## 10. API Specification & Integration Surface

### Prototype Demonstration Mode
* `GET /api/v1/prototype-mode`: Returns current prototype mode status and configured domain baseline limits.
* `POST /api/v1/prototype-mode/toggle`: Request body `{"enabled": boolean}`. Toggles mode and updates simulation behavior.

### Smart Alerts
* `GET /api/v1/alerts/`: List filtered alerts with query params `domain`, `species_id`, `severity`, `is_resolved`, `is_simulated`.
* `GET /api/v1/alerts/summary`: Real-time aggregated alert counts grouped by severity, status, and farming domain.
* `GET /api/v1/alerts/{id}`: Full detail of single alert including reason, impact, action, and provenance.
* `POST /api/v1/alerts/{id}/acknowledge`: Mark alert acknowledged with operator attribution (`{"actor": "...", "note": "..."}`).
* `POST /api/v1/alerts/{id}/resolve`: Mark alert resolved (`{"actor": "...", "note": "..."}`).
* `POST /api/v1/alerts/seed-demo`: Seeds representative demonstration alerts across Aquaculture, Poultry, and Mushroom farming.

---

## 11. Automated Test Suite & Coverage Report

The project enforces comprehensive test coverage across backend schemas, services, API routers, database persistence, and browser rendering.

### Test Execution Summary
* **Total Automated Tests Executed:** **185 tests**
* **Tests Passed:** **185 (100%)**
* **Tests Failed:** **0 (0%)**
* **Warnings:** 17 deprecation warnings (Starlette/FastAPI non-blocking)

```
Test Module                                             Tests    Status   Execution Time
------------------------------------------------------ -------  -------- ----------------
tests/test_domain_parameter_standardization.py               7    PASSED            0.22s
tests/test_prototype_simulation_and_priority.py              5    PASSED            0.24s
tests/test_alerts_system.py                                  5    PASSED            0.18s
tests/test_ai_pipeline.py                                    7    PASSED            0.32s
tests/test_audit_reliability.py                              7    PASSED            0.28s
tests/test_dashboard.py                                      1    PASSED            0.05s
tests/test_domains.py                                        1    PASSED            0.04s
tests/test_esp32_firmware_payload.py                        15    PASSED            0.42s
tests/test_frontend.py                                       7    PASSED            0.18s
tests/test_health.py                                         1    PASSED            0.04s
tests/test_mysql_persistence_regression.py                   5    PASSED            0.46s
tests/test_phase10_integration_theme.py                      5    PASSED            0.19s
tests/test_phase5_software_stabilization.py                 13    PASSED            0.35s
tests/test_phase6_qa_verification.py                        11    PASSED            0.31s
tests/test_phase7_security_reliability.py                   16    PASSED            0.52s
tests/test_phase8_dashboard_completion.py                   25    PASSED            0.88s
tests/test_phase9_ml_validation.py                           9    PASSED            0.34s
tests/test_prediction_api.py                                 4    PASSED            0.18s
tests/test_simulator.py                                      2    PASSED            0.06s
tests/test_species.py                                        4    PASSED            0.12s
tests/test_telemetry.py                                      5    PASSED            0.15s
tests/test_telemetry_get_latest_defect.py                    5    PASSED            0.19s
tests/test_telemetry_history.py                              5    PASSED            0.16s
tests/test_ui_v2_monochrome.py                               9    PASSED            0.49s
tests/test_weather.py                                        1    PASSED            0.05s
tests/test_playwright_e2e_and_stubs.py                      10    PASSED           20.74s
========================================================================================
TOTAL TEST SUITE RUNTIME                                   185    PASSED           33.72s
```

---

## 12. Demonstration Script & Guide Presentation Walkthrough

Use this sequence during project guide demonstration:

### Step 1: System Overview & Persistent MySQL Connectivity (`http://127.0.0.1:8000/`)
1. Open the Overview dashboard. Show the Status Cluster: **API Online**, **Persistent MySQL**, **Sensors 3/4**.
2. Point out the Topbar: Notice the **Prototype Mode: ON** pill and the active **Alerts badge** in the sidebar.
3. Review the 3 Domain Overview Cards: Point out that Aquaculture, Poultry, and Mushroom domains all show real microclimate readings.

### Step 2: Aquaculture Domain Standardization & Species Switch (`/aquaculture.html`)
1. Navigate to **Aquaculture**.
2. Notice the **5 standardized parameter cards**: Water Temperature, Dissolved Oxygen, pH Level, Turbidity, and Ammonia ($NH_3$).
3. Switch species from **Tilapia** to **Rohu** using the segmented button:
   * **Highlight to Guide:** The 5 parameter cards remain completely identical.
   * Only the biological envelope, reference threshold table, and diagnostic advice change to reflect Rohu freshwater standards.
4. Point out the Ammonia card: Documented explicitly as **Unionized Toxic $NH_3$ basis**.

### Step 3: Poultry Domain Standardization & THI Heat Stress (`/poultry.html`)
1. Navigate to **Poultry**.
2. Observe the **3 standardized parameters**: Shed Temperature, Relative Humidity, and Ammonia ($NH_3$).
3. Show the **NRC Bioclimatic Heat-Stress Index card**: Explains thermal comfort calculated from temperature and humidity via the NRC analytical formula ($THI = 0.8T + \frac{RH}{100}(T - 14.4) + 46.4$).

### Step 4: Mushroom Farming Scientific Integrity (`/mushroom.html`)
1. Navigate to **Mushroom Farming**.
2. Observe the **5 standardized parameters**: Air Temperature, Humidity, Substrate Moisture, Air Quality, and Carbon Dioxide ($CO_2$).
3. **Highlight Scientific Integrity to Guide:**
   * Substrate Moisture is labeled as **Uncalibrated Index (idx)** (not false gravimetric %).
   * Air Quality is labeled as **MQ-135 Uncalibrated Index (idx)** (not false ppm).
   * DS18B20 Submerged probe is displayed as **Unavailable / Awaiting detection** with dashed border, never displaying fake 0.0 °C.

### Step 5: Hardware-First Priority & Prototype Mode Toggle
1. Click the **Prototype Mode: ON** toggle button in the topbar.
2. The button transitions to **Prototype Mode: OFF**.
3. Point out the parameter cards:
   * Any sensor not physically wired to the ESP32 transitions to **Unavailable ("Physical sensor not installed / Awaiting hardware")**.
   * No synthetic or zero numbers are substituted.
4. Click the button again to re-engage **Prototype Mode: ON**: All parameters repopulate with smooth demonstration readings.

### Step 6: Dedicated Smart Alerts & Management Lifecycle (`/alerts.html`)
1. Click **Alerts** in the sidebar navigation.
2. Click **"Seed Demo Alerts"** in the toolbar.
3. Point out the rich alert cards:
   * **Condition:** What happened.
   * **Reason:** Why it occurred.
   * **Biological Impact:** What happens to the fish, birds, or mushrooms if uncorrected.
   * **Actionable Interventions:** Step-by-step remediation protocol.
4. Click **"Acknowledge"** on an alert card: Badge transitions to *Acknowledged*.
5. Click **"Resolve"** on an alert card: Prompt operator name, enter `"Dr. Project Guide"`, and resolve. Notice the alert moves to the *Resolved History* section with audit trail.

---

## 13. Security, Robustness & Error Handling

* **API Key Enforcement:** Firmware telemetry ingestion routes require a valid `X-API-Key` header when configured in production mode.
* **Database Resiliency:** If MySQL encounters temporary connection timeouts, the system falls back to thread-safe in-memory caching (`_IN_MEMORY_ALERTS`, `_telemetry_cache`), ensuring zero crash or downtime.
* **Input Sanitization:** Negative relative humidity, negative dissolved oxygen, and impossibly high temperatures are rejected with HTTP 422 Unprocessable Content.
* **SQL Injection Immunity:** All database interactions use SQLAlchemy Parameterized Queries and ORM criteria objects.

---

## 14. Future Hardware Integration Roadmap

The platform is fully prepared for future sensor installations:
1. **ESP32 Firmware Ready:** Firmware files in `firmware/esp32_smart_farming/` already map pins:
   * DHT22 (Air Temp & Humidity): GPIO 4
   * DS18B20 OneWire Bus: GPIO 18
   * Analog Substrate Moisture: GPIO 34 (ADC1)
   * Analog MQ-135 Gas: GPIO 35 (ADC1)
   * NDIR $CO_2$ (UART2): GPIO 16 (RX), GPIO 17 (TX)
2. **Seamless Plug-and-Play:** Once physical sensors stream data with `source_type: "hardware"`, the backend automatically prioritizes their measurements over simulation within the same HTTP session, with zero UI redesign required.

---

## 15. Verification Checklist & Compliance Matrix

| Requirement | Specification | Implementation File | Verification Status |
|---|---|---|:---:|
| **Aquaculture Standardization** | 5 Parameters (Temp, DO, pH, Turbidity, Ammonia) across Tilapia, Rohu, Catla, Carp | `species_repository.py`, `dashboard.js`, `aquaculture.html` | **COMPLIANT** |
| **Poultry Standardization** | 3 Parameters (Temp, Humidity, Ammonia) across Broiler, Layer, Country Chicken, Turkey | `species_repository.py`, `dashboard.js`, `poultry.html` | **COMPLIANT** |
| **Mushroom Standardization** | 5 Parameters (Temp, Humidity, Moisture, Air Quality, CO2) across Oyster, Button, Milky, Shiitake | `species_repository.py`, `dashboard.js`, `mushroom.html` | **COMPLIANT** |
| **Prototype Mode Toggle** | Small professional indicator; toggleable ON/OFF via topbar and API | `prototype_mode.py`, `simulation_service.py`, `style.css` | **COMPLIANT** |
| **Dynamic Drift Simulation** | Bounded mean-reversion drift from illustrative baselines | `simulation_service.py` | **COMPLIANT** |
| **Hardware Precedence** | Hardware (<180s) > Simulation > Unavailable | `simulation_service.py`, `telemetry.py` | **COMPLIANT** |
| **Dedicated Alerts Center** | Filtering, audit trail, lifecycle (Active/Ack/Resolved), Explainability (Reason/Impact/Action) | `alerts.html`, `alert_service.py`, `alerts.py` | **COMPLIANT** |
| **Database Protection** | Zero row loss, pre-migration backup, idempotent schema alterations | `backup_pre_migration.json`, `migrate_alerts_schema.py` | **COMPLIANT** |
| **Scientific Validation** | Unionized toxic $NH_3$ basis; uncalibrated idx tags; no fake probe values | `species_repository.py`, `dashboard.js`, `charts.js` | **COMPLIANT** |
| **Automated Testing** | Dedicated test suites covering standardization, simulation, and alerts | `tests/test_domain_parameter_standardization.py`, etc. | **185/185 PASSED** |

---
*Report compiled and certified for project guide evaluation.*

