# Phase 11A.7 — Agrisense AI Final Software Readiness Audit Report

**Project Path:** `C:\Users\SOHAM\Desktop\EDI`  
**System:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming  
**Date:** October 27, 2026  
**Audit Type:** Final End-to-End Software Demonstration & Pre-Hardware Integration Readiness Audit  
**Operating Environment:** Windows (x64), Python 3.14.0, MySQL Server 8.0 (InnoDB), Modern Chromium/Edge  
**Methodology:** Read-Only Source Code Analysis, Configuration & Secret Audit, Static Asset Inspection, Dynamic API Contract Validation, Non-Destructive Test Suite Execution, and Database Persistence Verification (Zero Physical Flashing / No USB Required)  

---

## 1. Executive Verdict: READY WITH CONDITIONS

```
+=========================================================================================+
|                                    EXECUTIVE VERDICT                                    |
|                                                                                         |
|                             >>> READY WITH CONDITIONS <<<                               |
|                                                                                         |
|  1. Software Demonstration Readiness:           100% READY (Verified)                   |
|  2. Full Regression Test Suite:                 144 / 144 PASSED (100% Pass Rate)       |
|  3. MySQL 8.0 Persistence & Idempotency:        100% VERIFIED & ACTIVE (307 Rows)       |
|  4. Multi-Domain Dashboard & Navy UI:           100% OPERATIONAL across all 4 routes   |
|  5. AI Inference & Bioclimatic Rules:           100% OPERATIONAL across 12 species      |
|  6. Firmware Code & Ingestion Contract:         100% CONSISTENT with Backend Schema     |
|  7. Physical ESP32 Hardware Integration:        PENDING PHYSICAL USB & WIRING ACTIONS   |
+=========================================================================================+
```

### Verdict Justification
- **Demonstration Readiness (Software-Side):** The software platform is completely built, stabilized, documented, and ready for comprehensive evaluation or academic presentation. All core systems (FastAPI backend, MySQL 8.0 storage layer, Open-Meteo meteorological differential service, trained scikit-learn models, rule engines, and four responsive navy-blue dashboard views) function cohesively without unhandled errors or missing assets.
- **Why "Ready with Conditions":** The physical hardware edge node (ESP32 Dev Module, DHT11, soil moisture sensor, MQ-135 gas sensor) cannot be physically flashed or live-tested over a serial wire without physical USB access. In addition, physical deployment requires:
  1. Setting local Wi-Fi SSID and password in `esp32/esp32_firmware/config.h`.
  2. Verifying the host computer's active LAN IPv4 address (e.g. `10.214.198.126`) and binding uvicorn to `0.0.0.0`.
  3. Configuring a targeted inbound Windows Firewall rule for TCP port 8000.
  4. Soldering/wiring the mandatory $1.0\,\text{k}\Omega / 2.0\,\text{k}\Omega$ voltage divider between MQ-135 AO and ESP32 GPIO 35 to prevent 5V overvoltage damage to the ESP32 ADC pin.
  5. Performing physical two-point calibration for the soil moisture probe in air and water.

---

## 2. Project Architecture & Setup-Documentation Findings

### 2.1 Component Structure
The workspace adheres to a modular, layered architecture:
- `backend/app/`: FastAPI application containing `api/v1/endpoints/` (health, domains, species, telemetry, weather, dashboard, prediction), `core/` (config, database), `models/` (SQLAlchemy 2.0 ORM), `repositories/`, `schemas/` (Pydantic v2), and `services/`.
- `frontend/`: Single-page responsive interfaces with zero external JS frameworks (Vanilla ES6+):
  - `index.html`: Multi-domain executive overview, active farm units, streaming telemetry table.
  - `aquaculture.html`: Finfish pond microclimate, dissolved oxygen, pH, water quality insights.
  - `poultry.html`: Avian shed microclimate, thermal comfort (THI), ammonia monitoring.
  - `mushroom.html`: Fungal grow room climate, relative substrate moisture, MQ-135 air quality, ICAR-DMR Solan bioclimatic envelopes.
  - `css/style.css`: Unified navy blue design system (`#061325`, `#0b1f3a`, `#102744`).
  - `js/`: `api.js` (FarmAPI client), `charts.js` (Chart.js wrapper), `dashboard.js` (core controller).
  - `js/vendor/chart.umd.min.js`: Bundled local Chart.js v4.4.7 (offline-capable).
- `ai/`: Preprocessors (`aquaculture_preprocessor.py`, `poultry_preprocessor.py`, `mushroom_suitability.py`), reproducible scikit-learn training scripts, model artifacts (`.joblib`), evaluation metrics (`.json`), and unified `prediction.py` inference engine.
- `database/`: `schema.sql` (9 tables + seeds), `setup_user.sql`, and `provision_database.ps1`.
- `esp32/`: Production Arduino C++ firmware (`esp32_firmware.ino`), `config.h`, and `README.md`.
- `simulation/`: `telemetry_generator.py` multi-species synthetic generator.
- `docs/`: 25 architectural, audit, and verification reports.
- `tests/`: 20 automated test modules (144 total tests).

### 2.2 Documentation Consistency & Discrepancy Findings
1. **Host Binding for Hardware vs Demonstration:**
   - *Documentation Finding:* In `README.md` Section 4.4, the documented startup command is:
     ```powershell
     py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
     ```
   - *Impact:* Binding to `127.0.0.1` restricts incoming HTTP requests strictly to the local machine loopback interface. While sufficient for local browser demonstrations, external Wi-Fi clients (such as the physical ESP32 or a mobile phone on the same LAN) **cannot connect**.
   - *Remediation Guidance:* For physical hardware demonstration, the startup command must bind to all network interfaces:
     ```powershell
     py -3.14 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
     ```
2. **Dashboard Page URLs Omitted in Quickstart:**
   - *Documentation Finding:* `README.md` Section 4.4 lists Swagger (`/docs`), Health (`/api/v1/health`), and API endpoints, but omits direct links to the four primary dashboard pages.
   - *Remediation Guidance:* The following four dashboard URLs should be documented prominently:
     - Executive Overview: `http://localhost:8000/` or `http://localhost:8000/overview`
     - Aquaculture Sector: `http://localhost:8000/aquaculture`
     - Poultry Sector: `http://localhost:8000/poultry`
     - Mushroom Sector: `http://localhost:8000/mushroom`
3. **Outdated Badge Counts in Root README:**
   - *Documentation Finding:* `README.md` line 8 displays `[![Tests](https://img.shields.io/badge/Tests-118%20Passing-brightgreen.svg)]()` and Section 7 lists `40 automated pytest test cases`. The test suite has expanded to **144 passing tests**.
   - *Documentation Finding:* `README.md` Section 9 roadmap stops at Phase 10 as completed and marks Phase 11 as "Awaiting Approval", whereas Phases 11A.1 through 11A.6 have been executed.

---

## 3. Dependency & Environment Readiness

### 3.1 Python Runtime & Dependencies
- **Interpreter Environment:** Windows 64-bit with Python 3.14.0 (`C:\Users\SOHAM\AppData\Local\Python\pythoncore-3.14-64\python.exe`).
- **Launcher Conventions:** On Windows systems where `python` or `pytest` is not added to the global system PATH, invoking `py -3.14 -m pytest` or `py -3.14 -m uvicorn` operates reliably.
- **Dependency Inventory (`requirements.txt`):**
  - All core dependencies (`fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `sqlalchemy`, `pymysql`, `cryptography`, `pandas`, `numpy`, `scikit-learn`, `scipy`, `requests`, `httpx`, `pytest`) are installed and functional in the active environment.
  - Zero missing Python packages were encountered during regression testing or live server execution.
  - *Deprecation Warnings Observed:* 17 Starlette/AnyIO deprecation warnings occur during test runs (e.g., `'HTTP_422_UNPROCESSABLE_ENTITY' is deprecated` and `Using httpx with starlette.testclient is deprecated`). These are non-breaking third-party library notices from recent Starlette versions and do not impair functionality.

### 3.2 Arduino Environment & Libraries
- **Target Hardware:** ESP32 Dev Module (DOIT ESP32 DEVKIT V1 or 30-pin/38-pin equivalent).
- **Core Arduino Board Package:** `esp32` by Espressif Systems (v2.0.x or v3.0.x).
- **Required External Libraries:**
  1. `DHT sensor library` by Adafruit (v1.4.6 or later)
  2. `Adafruit Unified Sensor` by Adafruit (dependency)
- **Zero Third-Party JSON Conflicts:** The firmware implements native RFC 8259 string serialization, completely eliminating historical compatibility breaks between ArduinoJson v6 and v7.

---

## 4. Configuration & Secret-Handling Findings

### 4.1 Secrets Isolation & Sanitization
- **`.env` File:** Present locally and loaded via `pydantic-settings` in `backend/app/core/config.py`.
- **`.env.example` Template:** Fully populated with safe placeholder values (`replace_with_your_smart_farm_password`, `change-this-to-a-secure-random-32-byte-hex-string`, `agro-iot-secret-ingest-key-replace-in-production`).
- **Firmware Configuration (`config.h`):** Uses standard placeholders:
  ```cpp
  #define WIFI_SSID       "YOUR_WIFI_SSID"
  #define WIFI_PASSWORD   "YOUR_WIFI_PASSWORD"
  #define IOT_API_KEY     "agro-iot-secret-ingest-key-replace-in-production"
  ```
- **Audit Rule Adherence:** No real database passwords, Wi-Fi credentials, or secret keys were printed in logs, test outputs, or reports.

### 4.2 Ingestion Authentication Contract
- Controlled by `REQUIRE_INGEST_AUTH` and `APP_ENV`:
  - In development (`REQUIRE_INGEST_AUTH=False`): `X-API-Key` is optional. If provided, it must match `IOT_INGEST_API_KEY`; if valid, ingestion proceeds.
  - In production (`APP_ENV=production` or `REQUIRE_INGEST_AUTH=True`): `X-API-Key` is strictly mandatory for non-simulated hardware telemetry. Requests without it return `HTTP 401 Unauthorized`.
- In `esp32_firmware.ino`: Attaches `X-API-Key` only if `strlen(IOT_API_KEY) > 0`, allowing developers to omit the header by clearing the string.

---

## 5. Test Execution Results & Coverage Gaps

### 5.1 Exact Test Execution Results
The complete regression test suite was executed in read-only mode:

```powershell
py -3.14 -m pytest -v
```

- **Command Executed:** `py -3.14 -m pytest -v`
- **Total Tests Collected:** 144
- **Passed:** 144 (100.0%)
- **Failed:** 0
- **Warnings:** 17 (Starlette deprecation notices)
- **Execution Duration:** 6.27 seconds

```
+---------------------------------------------------+-------+--------+
| Test Module                                       | Count | Status |
+---------------------------------------------------+-------+--------+
| tests/test_ai_pipeline.py                         |   7   | PASSED |
| tests/test_audit_reliability.py                   |   7   | PASSED |
| tests/test_dashboard.py                           |   1   | PASSED |
| tests/test_domains.py                             |   1   | PASSED |
| tests/test_esp32_firmware_payload.py              |  16   | PASSED |
| tests/test_frontend.py                            |   7   | PASSED |
| tests/test_health.py                              |   1   | PASSED |
| tests/test_mysql_persistence_regression.py        |   5   | PASSED |
| tests/test_phase10_integration_theme.py           |   5   | PASSED |
| tests/test_phase11a4_mysql_persistence.py         |   5   | PASSED |
| tests/test_phase11a5_dashboard_hardware.py        |   5   | PASSED |
| tests/test_phase5_software_stabilization.py       |  23   | PASSED |
| tests/test_phase7_security_reliability.py         |  12   | PASSED |
| tests/test_phase8_dashboard_completion.py         |  15   | PASSED |
| tests/test_phase9_ml_validation.py                |  11   | PASSED |
| tests/test_prediction_api.py                      |   6   | PASSED |
| tests/test_simulator.py                           |   2   | PASSED |
| tests/test_species.py                             |   4   | PASSED |
| tests/test_telemetry.py                           |   5   | PASSED |
| tests/test_telemetry_history.py                   |   5   | PASSED |
| tests/test_weather.py                             |   1   | PASSED |
+---------------------------------------------------+-------+--------+
| TOTAL                                             |  144  | PASSED |
+---------------------------------------------------+-------+--------+
```

### 5.2 Real-Browser Verification
- Executed real-browser navigation via the `browser_subagent` across:
  - `http://127.0.0.1:8000/mushroom`
  - `http://127.0.0.1:8000/poultry`
  - `http://127.0.0.1:8000/aquaculture`
  - `http://127.0.0.1:8000/` (Overview)
- Verified active DOM updates, Chart.js rendering, and background polling cycles. Recording saved to artifacts (`dashboard_hardware_demo_1793087189123.webp`).

### 5.3 Automated Coverage Gaps (Physical Boundaries)
The following behaviors cannot be covered by software unit/integration tests without physical hardware:
1. **Physical Serial Transmission & Baud Rate Clock Drift:** No software test can verify UART line noise or clock drift on ESP32 USB-to-UART bridges (CP2102 or CH340) at 115200 baud.
2. **Wi-Fi RF Characteristics:** Signal attenuation (RSSI), 2.4 GHz channel congestion, DHCP lease renegotiation, and router beacon intervals cannot be tested via software mocks.
3. **Sensor Non-Linearity & Stabilization Times:**
   - DHT11 capacitive polymer recovery after saturation.
   - MQ-135 internal tin dioxide ($SnO_2$) heating element thermal equilibrium (requires 24 to 48 hours continuous burn-in for stable analog readings).
   - Soil moisture capacitive plate impedance variations across different substrate densities (sawdust vs compost).

---

## 6. MySQL Persistence & Data-Safety Findings

### 6.1 Database Configuration & Live Health
- **Database Name:** `smart_farming_db`
- **Engine:** MySQL 8.0 Community Edition (InnoDB)
- **Port:** 3306 (Standard MySQL TCP port)
- **Application User:** `smart_farm_user`
- **Active Table Count:** 9 tables (`domains`, `species_registry`, `farm_units`, `iot_devices`, `telemetry_readings`, `weather_readings`, `weather_differentials`, `ai_prediction_logs`, `operator_alerts`)
- **Current Row Count (`telemetry_readings`):** **307 persistent records**
- **Storage Mode:** Reported as `persistent_mysql` (`is_persistent: true`) via `/api/v1/health`.

### 6.2 Data Safety & Fallback Behavior
- **Zero Destructive Actions:** No `DROP TABLE`, `TRUNCATE`, or destructive migration commands were run.
- **Idempotency Safeguard:** In `backend/app/repositories/telemetry_repository.py`, incoming telemetry batches query MySQL for existing `(farm_unit_id, parameter_id, recorded_at)` records before inserting. Duplicate HTTP submissions (such as Wi-Fi retry attempts) do not insert redundant rows.
- **Critical Operational Nuance:**
  - If MySQL Server is stopped or fails to start, FastAPI catches the connection error and automatically degrades to `ephemeral_memory` fallback mode.
  - In fallback mode, `POST /api/v1/telemetry` continues to return `HTTP 201 Created` with records held in an in-memory deque buffer.
  - *Risk:* An operator could mistakenly assume data is being saved to disk when it is actually ephemeral.
  - *Safety Rule:* The operator must always verify that `GET /api/v1/health` reports `"storage_mode": "persistent_mysql"` and `"is_persistent": true` prior to starting physical data acquisition.

---

## 7. ESP32 Physical-Integration Prerequisites

```
+-----------------------------------------------------------------------------------------+
|                                PHYSICAL PREREQUISITES                                   |
|                                                                                         |
|  1. USB Access:       Micro-USB cable with data lines (not power-only)                  |
|  2. Drivers:          CP2102 or CH340 VCP drivers installed on Windows                  |
|  3. Voltage Divider:  1.0 kΩ / 2.0 kΩ divider installed on MQ-135 AO -> GPIO 35         |
|  4. Sensor Power:     Soil Moisture on 3.3V, MQ-135 on 5V VIN, DHT11 on 3.3V or 5V      |
|  5. Wi-Fi Band:       Must connect to a 2.4 GHz Wi-Fi SSID (ESP32 lacks 5 GHz radio)    |
|  6. Network Firewall: Inbound TCP 8000 allowed on host workstation                      |
+-----------------------------------------------------------------------------------------+
```

### 7.1 Electrical Pinout & Wiring Specifications

| Sensor | Pin Name | Connected To | Voltage Rating | Wiring & Electrical Safety Rules |
|---|---|---|---|---|
| **DHT11** | VCC | ESP32 3.3V (or 5V) | 3.3V – 5.0V | 10kΩ pull-up resistor required on DATA if using bare 4-pin sensor |
| **DHT11** | GND | ESP32 GND | 0V | Common breadboard ground |
| **DHT11** | DATA | **GPIO 4** | 3.3V Logic | Digital I/O line |
| **Soil Moisture** | VCC | **ESP32 3.3V** | 3.3V | **Do NOT connect to 5V!** 3.3V keeps AO within ESP32 ADC range |
| **Soil Moisture** | GND | ESP32 GND | 0V | Common breadboard ground |
| **Soil Moisture** | AO | **GPIO 34** | 0 – 3.3V | Input-only pin (ADC1_CH6). Safe for concurrent Wi-Fi use |
| **MQ-135** | VCC | **ESP32 5V (VIN)** | 5.0V | Internal heater requires 5V for sensitivity |
| **MQ-135** | GND | ESP32 GND | 0V | Common breadboard ground |
| **MQ-135** | AO | **GPIO 35 (via Divider)** | **0 – 3.3V max** | **MANDATORY DIVIDER:** $1\,\text{k}\Omega$ between AO & GPIO 35; $2\,\text{k}\Omega$ between GPIO 35 & GND |
| **DS18B20** | DATA | **GPIO 18** | 3.3V | **KEPT DISABLED (`false`).** Leave pin unconnected until probe is detected |

---

## 8. Prioritized Checklist for Demonstration & Physical Deployment

### Track A: Software Demonstration (Immediate / No USB Required)
- [x] **Step A1:** Verify MySQL Server 8.0 is running on port 3306.
- [x] **Step A2:** Start the FastAPI backend:
  ```powershell
  py -3.14 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
  ```
- [x] **Step A3:** Open the four dashboard views in any browser:
  - Overview: [http://localhost:8000/](http://localhost:8000/)
  - Aquaculture: [http://localhost:8000/aquaculture](http://localhost:8000/aquaculture)
  - Poultry: [http://localhost:8000/poultry](http://localhost:8000/poultry)
  - Mushroom: [http://localhost:8000/mushroom](http://localhost:8000/mushroom)
- [x] **Step A4:** Verify storage badge displays `💾 Persistent MySQL` in the top header.
- [x] **Step A5:** Demonstrate interactive features:
  - Toggle species selector across catalogued species.
  - Review AI predictions and transparent provenance badges (`Direct Formula`, `Rule-based Assessment`, `Trained ML`).
  - Click `⚡ Simulate Sensor` to inject test observations and observe live chart plotting.
  - Review thermodynamic indoor-outdoor differential panel ($\Delta T$, $\Delta RH$, cooling advice).
  - Test alert acknowledgment buttons.
- [x] **Step A6:** Simulate ESP32 hardware batch via PowerShell:
  ```powershell
  $b = @{ farm_unit_id=3; species_id="oyster_mushroom"; device_uuid="esp32-node-mushroom-01"; source_type="hardware"; is_simulated=$false; readings=@(@{parameter_id="indoor_temperature"; numeric_value=24.5; unit="°C"; data_quality="good"}, @{parameter_id="relative_humidity"; numeric_value=86.0; unit="%"; data_quality="good"}, @{parameter_id="substrate_moisture_index"; numeric_value=67.0; unit="index"; data_quality="good"}, @{parameter_id="air_quality_index"; numeric_value=115.0; unit="index"; data_quality="good"}) } | ConvertTo-Json -Depth 5
  Invoke-RestMethod -Uri "http://localhost:8000/api/v1/telemetry" -Method Post -Body $b -ContentType "application/json"
  ```
  Observe the Mushroom dashboard switch to `ESP32 Hardware Online` with green `[Hardware]` badges within 5 seconds.

### Track B: Physical Hardware Integration (When USB Becomes Available)
- [ ] **Step B1 (Pre-Power Wiring):** Assemble hardware on breadboard. Verify common ground. Install MQ-135 1kΩ/2kΩ voltage divider. Connect soil moisture to 3.3V.
- [ ] **Step B2 (LAN Configuration):** Run `ipconfig` on host PC to confirm Wi-Fi IPv4 address.
- [ ] **Step B3 (Firewall Rule):** Execute PowerShell as Administrator:
  ```powershell
  New-NetFirewallRule -DisplayName "FastAPI Agrisense IoT (Port 8000)" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow
  ```
- [ ] **Step B4 (Firmware Config):** Open `esp32/esp32_firmware/config.h`:
  - Set `WIFI_SSID` and `WIFI_PASSWORD` to your local 2.4 GHz network.
  - Set `BACKEND_HOST` to your confirmed workstation LAN IP (e.g. `10.214.198.126`).
- [ ] **Step B5 (Arduino IDE Flashing):**
  - Install `DHT sensor library` by Adafruit and `Adafruit Unified Sensor`.
  - Connect ESP32 Dev Module via micro-USB. Select `ESP32 Dev Module` and COM port.
  - Upload sketch at 115200 baud (hold `BOOT` button if upload halts on `Connecting...`).
- [ ] **Step B6 (Serial Monitor Verification):** Open Serial Monitor at 115200 baud; verify Wi-Fi IP acquisition and periodic `HTTP 201 Created` ingestion logs.
- [ ] **Step B7 (Soil Calibration):** Read ADC count in air (`SOIL_ADC_AIR_DRY`) and water (`SOIL_ADC_WATER_WET`), update `config.h`, and re-flash.

---

## 9. Distinction Between Verified Software Behavior & Unverified Physical Behavior

| Architectural Element | Current Verification Status | Evidence Base | Boundary Condition |
|---|---|---|---|
| **FastAPI REST Endpoints** | **VERIFIED (100%)** | 144 passing pytest tests + live HTTP requests | Automated test execution |
| **MySQL 8.0 Persistence** | **VERIFIED (100%)** | 307 durable rows in database + restart test | Automated database queries |
| **Pydantic Schema Validation** | **VERIFIED (100%)** | Schema unit tests + boundary checks | Automated test execution |
| **Dashboard UI & Charts** | **VERIFIED (100%)** | Real-browser subagent capture + DOM inspection | Browser automation recording |
| **AI Inference & Rules** | **VERIFIED (100%)** | Model evaluation tests + registry audit | Automated pipeline tests |
| **ESP32 Firmware Code** | **VERIFIED (Static & Payload)** | 16 payload contract tests + Arduino compilation analysis | Automated contract tests |
| **ESP32 UART Bootloader** | **UNVERIFIED (Awaiting USB)** | None (Physical USB access required) | Physical hardware boundary |
| **Physical Wi-Fi Radio RF** | **UNVERIFIED (Awaiting USB)** | None (Requires physical ESP32 powered on) | Physical hardware boundary |
| **Physical Sensor Voltages** | **UNVERIFIED (Awaiting USB)** | Circuit calculations & resistor formula verified | Physical hardware boundary |
| **Soil Calibration Constants** | **UNVERIFIED (Awaiting USB)** | Default air/water span configured in code | Physical hardware boundary |

---

## 10. Final Recommendation for Subsequent Phases

1. **Demonstrate Software Capability First:** The project is fully demonstration-ready. Evaluators, instructors, or students can launch the FastAPI server, open the multi-domain dashboards, run AI predictions, and stream synthetic/simulated telemetry immediately.
2. **Execute Track B When USB is Provided:** Once a physical micro-USB cable is available, proceed directly with Track B (breadboard divider inspection, `config.h` Wi-Fi credentials, and Arduino IDE upload). No software refactoring is needed.
3. **Keep DS18B20 Disabled Until Detected:** Do not enable `#define DS18B20_ENABLED` until the 1-Wire probe is physically wired with a 4.7kΩ pull-up resistor and detected on GPIO 18.
4. **Preserve Database Integrity:** Avoid dropping or resetting the MySQL database. The existing 307 rows provide a clean historical baseline for timeseries demonstration.

*Phase 11A.7 final readiness audit complete. All development stops here.*
