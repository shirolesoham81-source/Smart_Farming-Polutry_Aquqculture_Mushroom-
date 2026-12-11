# Phase 11A.1 — Agrisense AI Integration Audit Report

**Project Path:** `C:\Users\SOHAM\Desktop\EDI`  
**System:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming  
**Date of Audit:** October 27, 2026  
**Status:** Complete (Read-Only Audit — No project files modified)

---

## 1. Executive Summary

This audit evaluates the codebase to establish the exact software integration points for connecting an **ESP32 Dev Module** equipped with:
- **DHT11:** Air Temperature & Relative Humidity (DATA on GPIO 4)
- **Soil Moisture Sensor:** Analog Output on GPIO 34 (ADC1 channel 6)
- **MQ-135 Gas Sensor:** Analog Output on GPIO 35 (ADC1 channel 7, via voltage divider)
- **DS18B20:** GPIO 18 (currently unavailable / not detected)

### Key Audit Findings
1. **Existing Telemetry Ingestion Endpoint:** A production-ready REST endpoint already exists at `POST /api/v1/telemetry`. It accepts both single-parameter and batch JSON payloads from hardware edge devices.
2. **Hardware Sensor Suitability:** The attached hardware (DHT11, analog soil moisture, analog MQ-135) directly aligns with **Domain 2 (Poultry)** and **Domain 3 (Mushroom Farming)**. Because the DS18B20 water temperature probe is currently unavailable, direct deployment to Aquaculture ponds is constrained until water temperature can be sensed.
3. **Strict Validation Rules in Place:** The backend schema explicitly rejects uncalibrated MQ-135 readings submitted with unit `ppm` (raising HTTP 422). It requires MQ-135 to be reported as parameter `air_quality_index` with unit `index` (or `raw`), which matches the analog voltage output.
4. **Database Resilience:** A hybrid persistence model is implemented. If MySQL 8.0 is running, telemetry is stored in `telemetry_readings`. If MySQL is unavailable, a 2,000-reading in-memory ring buffer prevents server crashes.
5. **No Breaking Modifications Needed:** The existing API, Pydantic schemas, and database schema can ingest the ESP32 data immediately without changing any backend tables.

---

## 2. Existing Architecture & Verified File Paths

```
C:\Users\SOHAM\Desktop\EDI
├── backend/
│   ├── main.py                               # FastAPI application entry point & static routes
│   └── app/
│       ├── api/v1/
│       │   ├── api_router.py                 # Aggregator for v1 endpoints
│       │   └── endpoints/
│       │       ├── health.py                 # Health and database connectivity
│       │       ├── domains.py                # Domain list
│       │       ├── species.py                # 12 core species catalogues
│       │       ├── telemetry.py              # Telemetry ingestion, latest & history
│       │       ├── weather.py                # Outdoor weather & microclimate differential
│       │       ├── dashboard.py              # Summary metrics for overview page
│       │       └── prediction.py             # AI & rule-based bioclimatic evaluation
│       ├── core/
│       │   ├── config.py                     # Pydantic Settings (.env configuration)
│       │   └── database.py                   # SQLAlchemy engine, session maker & connection tester
│       ├── models/                           # SQLAlchemy ORM declarative models
│       │   ├── domain.py, species.py, farm_unit.py, device.py
│       │   ├── telemetry.py, weather.py, alert.py
│       │   └── __init__.py
│       ├── repositories/                     # Data access & dual-layer cache/DB persistence
│       │   ├── domain_repository.py
│       │   ├── species_repository.py         # Authoritative 12-species metadata
│       │   └── telemetry_repository.py       # Querying & saving time-series telemetry
│       ├── schemas/                          # Pydantic validation & response models
│       │   ├── common.py, domain.py, species.py, telemetry.py, weather.py, dashboard.py, prediction.py
│       │   └── __init__.py
│       └── services/                         # Business logic
│           ├── telemetry_service.py          # Validation & normalization of telemetry payloads
│           └── weather_service.py            # Open-Meteo & mock weather aggregator
├── database/
│   ├── schema.sql                            # Complete MySQL 8.0 DDL & baseline seed records
│   ├── setup_user.sql                        # User provisioning script (smart_farm_user)
│   └── provision_database.ps1                # PowerShell automated MySQL setup script
├── frontend/
│   ├── index.html                            # Executive dashboard overview
│   ├── aquaculture.html                      # Aquaculture pond monitoring view
│   ├── poultry.html                          # Poultry shed microclimate view
│   ├── mushroom.html                         # Mushroom grow room monitoring view
│   ├── css/style.css                         # CSS design system (Navy/Cyan/Emerald tokens)
│   └── js/
│       ├── api.js                            # Global REST API client (window.FarmAPI)
│       ├── charts.js                         # Chart.js time-series renderer (window.FarmCharts)
│       └── dashboard.js                      # UI polling controller (window.Dashboard)
├── simulation/
│   └── telemetry_generator.py                # Synthetic telemetry engine & hardware mapping
├── tests/                                    # Pytest test suite (118 test cases)
├── esp32/                                    # Reserved directory for firmware source files
└── requirements.txt                          # Python dependencies (FastAPI, SQLAlchemy, PyMySQL, etc.)
```

---

## 3. Existing API Routes & Verification

All API routes are prefixed under `/api/v1` except for root UI routing.

| Method | Endpoint Path | Function / Handler | Verified Purpose |
|---|---|---|---|
| `GET` | `/` | `get_overview_page` | Serves `frontend/index.html` |
| `GET` | `/aquaculture` | `get_aquaculture_page` | Serves `frontend/aquaculture.html` |
| `GET` | `/poultry` | `get_poultry_page` | Serves `frontend/poultry.html` |
| `GET` | `/mushroom` | `get_mushroom_page` | Serves `frontend/mushroom.html` |
| `GET` | `/api` | `root_api_info` | Returns API metadata, status, and route catalog |
| `GET` | `/api/v1/health` | `get_health` | Reports health, MySQL connection status, and storage mode |
| `GET` | `/api/v1/domains` | `list_domains` | Lists the 3 registered agricultural domains |
| `GET` | `/api/v1/species` | `list_species` | Lists registered species (filters: `?domain=`, `?domain_id=`) |
| `GET` | `/api/v1/species/{species_id}` | `get_species_detail` | Retrieves growth stages, optimal envelopes, and thresholds |
| `POST` | `/api/v1/telemetry` | `ingest_telemetry` | **Primary Ingestion Endpoint:** Ingests single or batch sensor readings |
| `GET` | `/api/v1/telemetry/latest` | `get_latest_telemetry` | Returns most recent reading per parameter (`?farm_unit_id=`, `?species_id=`) |
| `GET` | `/api/v1/telemetry/history` | `get_telemetry_history` | Historical timeseries with filters (`farm_unit_id`, `species_id`, `parameter_id`, time range) |
| `GET` | `/api/v1/weather/current` | `get_current_weather` | Returns ambient outdoor conditions (`latitude`, `longitude`) |
| `GET` | `/api/v1/weather/differential` | `get_weather_differential`| Evaluates indoor vs outdoor thermodynamic differential |
| `GET` | `/api/v1/dashboard/summary` | `get_dashboard_summary` | Summary counts, active units, and recent telemetry for overview UI |
| `POST` | `/api/v1/predictions/evaluate` | `evaluate_prediction` | Runs scikit-learn models or bioclimatic rule engines |

---

## 4. MySQL Connection & Database Schema

### Connection Configuration (`backend/app/core/config.py`)
- **Driver:** `mysql+pymysql`
- **Host:** Configurable via `DB_HOST` in `.env` (default: `localhost`)
- **Port:** Configurable via `DB_PORT` in `.env` (default: `3306`)
- **Database:** `DB_NAME` (default: `smart_farming_db`)
- **User:** `DB_USER` (default: `smart_farm_user`)
- **Password:** Handled safely via environment variable `DB_PASSWORD` (never hardcoded in code)
- **Connection Pool:** `pool_size=10`, `max_overflow=20`, `pool_recycle=3600`, `pool_pre_ping=True`

### Migration Conventions
- Database setup is scripted in SQL (`database/schema.sql` and `database/setup_user.sql`) and automated via PowerShell (`database/provision_database.ps1`).
- Schema uses idempotent `CREATE TABLE IF NOT EXISTS` and `INSERT ... ON DUPLICATE KEY UPDATE` seed statements.
- There is no Alembic migration engine active in the project; modifications to tables must be performed via explicit SQL DDL.

### Relevant Tables for Hardware Telemetry

#### 1. `telemetry_readings` (Primary Time-Series Storage)
```sql
CREATE TABLE `telemetry_readings` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `farm_unit_id` INT NOT NULL,
    `species_id` VARCHAR(64) NOT NULL,
    `recorded_at` TIMESTAMP NOT NULL,
    `parameter_id` VARCHAR(64) NOT NULL,
    `numeric_value` DECIMAL(12, 4) NOT NULL,
    `unit` VARCHAR(32) NOT NULL,
    `source_type` ENUM('hardware', 'simulation', 'dataset_import', 'manual') NOT NULL,
    `is_simulated` BOOLEAN NOT NULL DEFAULT FALSE,
    `device_id` INT NULL,
    `data_quality` ENUM('good', 'suspect', 'calibrating', 'error') NOT NULL DEFAULT 'good',
    `source_dataset_ref` VARCHAR(255) NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_telemetry_farm_unit` FOREIGN KEY (`farm_unit_id`) REFERENCES `farm_units` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_telemetry_species` FOREIGN KEY (`species_id`) REFERENCES `species` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_telemetry_device` FOREIGN KEY (`device_id`) REFERENCES `sensor_devices` (`id`) ON DELETE SET NULL,
    INDEX `idx_telemetry_unit_time` (`farm_unit_id`, `recorded_at`),
    INDEX `idx_telemetry_param_time` (`parameter_id`, `recorded_at`),
    INDEX `idx_telemetry_species_param` (`species_id`, `parameter_id`, `recorded_at`)
);
```

#### 2. `sensor_devices` (Hardware Registry)
```sql
CREATE TABLE `sensor_devices` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `device_uuid` VARCHAR(64) NOT NULL UNIQUE,
    `farm_unit_id` INT NULL,
    `hardware_model` VARCHAR(100) NOT NULL DEFAULT 'ESP32-DevKitV1',
    `mac_address` VARCHAR(32) NULL,
    `firmware_version` VARCHAR(32) NOT NULL DEFAULT '1.0.0',
    `ip_address` VARCHAR(45) NULL,
    `status` ENUM('online', 'offline', 'error', 'maintenance') NOT NULL DEFAULT 'offline',
    `last_heartbeat_at` TIMESTAMP NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_device_farm_unit` FOREIGN KEY (`farm_unit_id`) REFERENCES `farm_units` (`id`) ON DELETE SET NULL
);
```

#### Existing Seed Records Available for Association
- **Unit 1 (Aquaculture):** `id=1`, `species_id='rohu'`, `unit_identifier='pond_alpha_eluru_01'`, Device: `esp32-node-aqua-01`
- **Unit 2 (Poultry):** `id=2`, `species_id='broiler_chicken'`, `unit_identifier='poultry_shed_b1_pune'`, Device: `esp32-node-poultry-01`
- **Unit 3 (Mushroom):** `id=3`, `species_id='oyster_mushroom'`, `unit_identifier='mushroom_tunnel_solan_01'`, Device: `esp32-node-mushroom-01`

---

## 5. Frontend Dashboard Files & Data Consumption

### Frontend Architecture
- **Pages:** `frontend/index.html` (overview), `aquaculture.html`, `poultry.html`, `mushroom.html`
- **API Client:** `frontend/js/api.js` exposes singleton `window.FarmAPI`
  - `getHealth()` → queries `/api/v1/health`
  - `getLatestTelemetry(farmUnitId, speciesId)` → queries `/api/v1/telemetry/latest`
  - `getTelemetryHistory(options)` → queries `/api/v1/telemetry/history`
  - `ingestTelemetry(payload, apiKey)` → posts to `/api/v1/telemetry`
- **Chart Component:** `frontend/js/charts.js` exposes singleton `window.FarmCharts`
  - Canvas ID: `domainTimeSeriesChart`
  - Renders multi-axis Chart.js line graphs
  - Specifically supports:
    - Primary Y-Axis: Temperatures (`indoor_temperature`, `water_temperature`, `substrate_temperature` in `°C`)
    - Secondary Y-Axis: Relative Humidity (`%`) and Substrate Moisture Index (`%` / relative index 0-100)
    - Distinguishes provenance automatically: Hardware (`solid line`, `badge-hardware`), Simulation (`dashed line`, `badge-simulation`)
- **Dashboard Controller:** `frontend/js/dashboard.js` exposes singleton `window.Dashboard`
  - Polling cycle: polls `getLatestTelemetry` every **5,000 ms (5s)** and weather every **30,000 ms (30s)**
  - Auto-updates KPI parameter cards, threshold caution/danger statuses, alert notifications, and time-range trends (1H, 24H, 7D, 30D).

---

## 6. Hardware Mapping & Ingestion Validation Rules

### Sensor-to-Parameter Mapping

| Sensor Component | Physical Pin | Target Parameter ID | Physical Unit | Supported Domains | Validation Enforced |
|---|---|---|---|---|---|
| **DHT11 (Temp)** | GPIO 4 | `indoor_temperature` | `°C` | Poultry, Mushroom | Finite float, -40°C to +80°C |
| **DHT11 (RH)** | GPIO 4 | `relative_humidity` | `%` | Poultry, Mushroom | Strictly bounded 0.0% to 100.0% |
| **Soil Moisture** | GPIO 34 (Analog) | `substrate_moisture_index` | `%` | Mushroom | Finite float, 0.0% to 100.0% |
| **MQ-135 Gas** | GPIO 35 (Analog) | `air_quality_index` | `index` | Poultry, Mushroom | Uncalibrated raw voltage index |
| **DS18B20** | GPIO 18 (1-Wire) | *(Unavailable)* | `°C` | *Omit from payload* | Treated as disconnected |

### Critical Codebase Rule for MQ-135
In `backend/app/schemas/telemetry.py` (lines 157–175):
```python
if ("mq135" in pid or "mq-135" in pid) and "ppm" in u:
    raise ValueError(
        "Uncalibrated MQ-135 raw readings cannot be submitted as ppm. "
        "Report as parameter_id='air_quality_index' or 'mq135_raw' with unit='index' or 'raw'."
    )
```
> **Notice:** The ESP32 must transmit MQ-135 readings with `parameter_id="air_quality_index"` and `unit="index"`. Sending `ammonia_ppm` or `ppm` without laboratory calibration will cause FastAPI to return `422 Unprocessable Entity`.

---

## 7. Recommended ESP32 Integration Specification

### Ingestion API Details
- **Protocol:** HTTP/1.1 POST
- **Target URL:** `http://<SERVER_IP>:8000/api/v1/telemetry`
- **Headers:**
  ```http
  Content-Type: application/json
  X-API-Key: <IOT_INGEST_API_KEY>
  ```
  *(Note: `X-API-Key` is required if `REQUIRE_INGEST_AUTH=True` in `.env` or in production environments. In default development mode, `REQUIRE_INGEST_AUTH=False` allows unauthenticated ingestion, but passing the header is best practice).*

### Recommended Batch JSON Payload (For Mushroom Unit 3)
```json
{
  "farm_unit_id": 3,
  "species_id": "oyster_mushroom",
  "device_uuid": "esp32-node-mushroom-01",
  "recorded_at": "2026-10-27T10:45:00Z",
  "source_type": "hardware",
  "is_simulated": false,
  "readings": [
    {
      "parameter_id": "indoor_temperature",
      "numeric_value": 22.4,
      "unit": "°C",
      "data_quality": "good"
    },
    {
      "parameter_id": "relative_humidity",
      "numeric_value": 86.5,
      "unit": "%",
      "data_quality": "good"
    },
    {
      "parameter_id": "substrate_moisture_index",
      "numeric_value": 68.2,
      "unit": "%",
      "data_quality": "good"
    },
    {
      "parameter_id": "air_quality_index",
      "numeric_value": 112.0,
      "unit": "index",
      "data_quality": "good"
    }
  ]
}
```

### Alternative Batch JSON Payload (For Poultry Unit 2)
```json
{
  "farm_unit_id": 2,
  "species_id": "broiler_chicken",
  "device_uuid": "esp32-node-poultry-01",
  "recorded_at": "2026-10-27T10:45:00Z",
  "source_type": "hardware",
  "is_simulated": false,
  "readings": [
    {
      "parameter_id": "indoor_temperature",
      "numeric_value": 24.8,
      "unit": "°C",
      "data_quality": "good"
    },
    {
      "parameter_id": "relative_humidity",
      "numeric_value": 61.2,
      "unit": "%",
      "data_quality": "good"
    },
    {
      "parameter_id": "air_quality_index",
      "numeric_value": 140.0,
      "unit": "index",
      "data_quality": "good"
    }
  ]
}
```

---

## 8. Safest Storage & Data Integrity Strategy

1. **Foreign Key Integrity:**
   - Every telemetry insert references `farm_units.id` and `species.id`.
   - Never use arbitrary `farm_unit_id` or unregistered `species_id`. Use `farm_unit_id=3` / `species_id="oyster_mushroom"` or `farm_unit_id=2` / `species_id="broiler_chicken"`.
2. **Idempotency Safeguard:**
   - The repository executes a uniqueness check before inserting into `telemetry_readings`:
     `filter(farm_unit_id == rec.farm_unit_id, parameter_id == rec.parameter_id, recorded_at == rec.recorded_at)`
   - If an ESP32 experiences network jitter and retries the exact same timestamp, the database returns the existing record without generating duplicate rows.
3. **Data Provenance Preservation:**
   - Setting `"source_type": "hardware"` and `"is_simulated": false` ensures that frontend UI and AI pipelines treat the data as authentic empirical telemetry, displaying the green `[Hardware]` badge.
4. **Append-Only Time Series:**
   - Ingestion only uses `INSERT`. Existing records are never updated or deleted during ingestion.

---

## 9. Required Files for Subsequent Integration Phases

| Component / Subsystem | Target File | Nature of Expected Future Change |
|---|---|---|
| **ESP32 Firmware** | `esp32/firmware.ino` or `esp32/src/main.cpp` | Implement Wi-Fi connection, DHT11 reading, ADC reads on GPIO 34/35, JSON serialization, and HTTP POST |
| **Environment Config** | `.env` | Configure `IOT_INGEST_API_KEY`, ensure `API_HOST="0.0.0.0"` so ESP32 can connect across LAN |
| **Device Table Seed** | `database/schema.sql` (or direct INSERT) | Register new ESP32 MAC address / custom UUID in `sensor_devices` if not reusing default seeds |
| **Backend Config** | `backend/app/core/config.py` | Verify `CORS_ALLOWED_ORIGINS` and ingest intervals if needed |
| **Hardware Tests** | `tests/test_hardware_ingest.py` | Add unit tests to simulate real ESP32 payloads with DHT11 and MQ-135 bounds |

---

## 10. Commands to Run Backend, Frontend, and Tests

### 1. Run the Backend API & Integrated Frontend
FastAPI serves both the REST API and the frontend dashboard from port 8000:
```powershell
# Using Python 3.14 launcher
py -3.14 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
- Web UI Overview: `http://localhost:8000/`
- Poultry Dashboard: `http://localhost:8000/poultry`
- Mushroom Dashboard: `http://localhost:8000/mushroom`
- Interactive Swagger API Docs: `http://localhost:8000/docs`

### 2. Run the Existing Test Suite
The project contains 118 verified unit and regression tests:
```powershell
# Run the entire test suite
py -3.14 -m pytest

# Run telemetry and security tests specifically
py -3.14 -m pytest tests/test_telemetry.py tests/test_phase7_security_reliability.py
```

---

## 11. Risks, Missing Information & Mitigations

1. **Local Area Network IP Accessibility:**
   - **Risk:** If the FastAPI backend binds only to `127.0.0.1` or if Windows Firewall blocks incoming TCP port 8000, the ESP32 on the Wi-Fi network will fail to connect.
   - **Mitigation:** Ensure FastAPI runs on `0.0.0.0` and the ESP32 is configured with the workstation's local LAN IPv4 address (e.g., `192.168.x.x`).
2. **ESP32 ADC Pin Selection & Wi-Fi Contention:**
   - **Risk:** ESP32 ADC2 channels cannot be used when Wi-Fi is active.
   - **Verified Status:** GPIO 34 (Soil Moisture) and GPIO 35 (MQ-135) belong to **ADC1** (`ADC1_CHANNEL_6` and `ADC1_CHANNEL_7`), which operate safely concurrently with Wi-Fi.
3. **MQ-135 Voltage Divider Requirement:**
   - **Risk:** The MQ-135 module typically operates at 5V. Supplying 5V analog output directly into ESP32 GPIO 35 will exceed the maximum 3.3V ADC tolerance and damage the microcontroller.
   - **Mitigation:** Ensure the specified resistive voltage divider (e.g., 1kΩ / 2kΩ or 10kΩ / 20kΩ) is correctly in place between the MQ-135 analog output and GPIO 35.
4. **DS18B20 Unavailability:**
   - **Risk:** Attempting to force water temperature or substrate temperature readings without a functioning sensor leads to false data.
   - **Mitigation:** The system handles missing sensors gracefully. By omitting `water_temperature` from the payload, the UI displays "AWAITING" without errors or fake data.
5. **Timestamp Source for ESP32:**
   - **Risk:** If the ESP32 has no RTC or SNTP synchronization, it may transmit invalid timestamps (e.g., epoch 1970), which will be rejected by the backend validator (`year >= 2020`).
   - **Mitigation:** ESP32 firmware should use `configTime()` via SNTP on Wi-Fi connection, or omit `recorded_at` so the FastAPI backend automatically assigns the current UTC timestamp (`datetime.now(timezone.utc)`).

---
*Audit completed under strict read-only constraints. Ready for Phase 11A.2 (ESP32 Firmware Development & Hardware Wiring).*
