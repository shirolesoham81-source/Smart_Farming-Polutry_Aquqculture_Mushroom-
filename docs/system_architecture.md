# System Architecture & Technical Design Document

**Project Title:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming Using IoT and Weather Intelligence  
**Document Type:** Technical System Architecture, Modular Design & Relational Blueprint  
**Version:** 1.0.0 (Phase 1 Baseline)  
**Author:** Senior Full-Stack Developer, IoT Systems Architect & AI/ML Engineer  

---

## 1. Architectural Vision & Technology Stack

The system is designed as an enterprise-grade, modular, microclimate-aware monitoring and intelligence platform for multi-domain precision agriculture. It integrates physical IoT sensing, local meteorological intelligence, validated historical datasets, and machine learning models to safeguard farm productivity and animal/crop welfare.

```
+--------------------------------------------------------------------------------------------------------------------+
|                                              TECHNOLOGY STACK SPECIFICATION                                        |
+--------------------------+-------------------------------------+---------------------------------------------------+
| Layer / Component        | Selected Technology                 | Mandatory Architectural Constraints               |
+--------------------------+-------------------------------------+---------------------------------------------------+
| User Interface (Frontend)| HTML5, Vanilla CSS3, Modern JS (ES6+)| **NO REACT, ANGULAR, VUE, JQUERY**. Clean,       |
|                          | Responsive Grid / Flexbox Layout    | zero-dependency, ultra-fast vanilla JavaScript.   |
| Data Visualization       | Chart.js (v4.x via CDN or local)    | Dynamic timeseries, multi-axis microclimate graphs|
| Application Backend      | Python 3.14 + FastAPI (v0.141+)     | **NO FLASK, NO NODE.JS BACKEND**. Async ASGI,     |
|                          | Uvicorn ASGI Server                 | Pydantic v2 validation, modular routers.          |
| Primary Database         | MySQL Server 8.0 (InnoDB engine)    | **NO SQLITE AS PRIMARY DB**. Connection pooling,  |
|                          | SQLAlchemy 2.0 ORM + PyMySQL Driver | foreign keys, spatial indexing, utf8mb4 charset.  |
| Data Analytics & ETL     | Pandas (v3.0+) & NumPy (v2.4+)      | High-performance vectorized timeseries analytics  |
| Machine Learning Layer   | Scikit-learn (v1.9+)                | Supervised classification, regression, clustering |
| IoT Edge Microcontroller | ESP32 DevKit V1 (Tensilica Xtensa)  | C++ / Arduino HTTP Client, JSON payload over Wi-Fi|
| Weather Intelligence     | Abstracted Weather Service Layer    | **MOCK MODE IN PHASE 1**. Pluggable live provider |
|                          | (Open-Meteo API / OpenWeatherMap)   | for future phases. Lat/Lon microclimate tracking. |
| Configuration & Secrets  | python-dotenv + `.env`              | All secrets in `.env`; commit only `.env.example`. |
+--------------------------+-------------------------------------+---------------------------------------------------+
```

---

## 2. Workspace Directory Organization

The workspace structure is organized into decoupled, modular directories designed to scale cleanly across all project phases without modifying or moving original dataset directories:

```
c:\Users\SOHAM\Desktop\EDI
├── backend/                        # FastAPI Application Core
│   ├── app/
│   │   ├── api/                    # Versioned REST API endpoints (v1)
│   │   │   ├── routers/            # /telemetry, /species, /weather, /dashboard, /alerts
│   │   │   └── deps.py             # Database session and security dependencies
│   │   ├── core/                   # Global configuration, settings, logger
│   │   ├── models/                 # SQLAlchemy ORM declarative database models
│   │   ├── schemas/                # Pydantic request / response schemas
│   │   └── services/               # Business logic, threshold checkers, weather service
│   ├── main.py                     # FastAPI application entrypoint
│   └── requirements.txt            # Python backend dependencies
│
├── frontend/                       # User Interface Layer (Vanilla Stack)
│   ├── index.html                  # Main Multi-Domain Dashboard shell
│   ├── aquaculture.html            # Aquaculture monitoring view
│   ├── poultry.html                # Poultry house environmental monitoring view
│   ├── mushroom.html               # Mushroom grow-room climate view
│   ├── css/
│   │   ├── style.css               # Design system tokens, variables, responsive layout
│   │   └── components.css          # Cards, charts, status badges, alert modals
│   └── js/
│       ├── api.js                  # Fetch wrapper communicating with FastAPI backend
│       ├── charts.js               # Chart.js initialization, live updates, gradient lines
│       └── dashboard.js            # DOM state management, tab routing, notifications
│
├── database/                       # MySQL 8.0 Persistence Layer
│   ├── schema.sql                  # Complete DDL script (tables, indexes, foreign keys)
│   ├── seed_data.sql               # Initial seed data for domains, 12 species & setpoints
│   └── migrations/                 # Alembic database migration scripts
│
├── ai/                             # Machine Learning & Predictive Analytics (Future Phase)
│   ├── pipelines/                  # Feature engineering & data preprocessing pipelines
│   ├── models/                     # Trained serialized model artifacts (.joblib / .onnx)
│   ├── training/                   # Model training scripts for water quality & poultry stress
│   └── inference.py                # Online scoring & anomaly detection inference engine
│
├── simulation/                     # Sensor Telemetry Simulator (Development Tool)
│   ├── telemetry_generator.py      # Generates realistic ESP32 JSON payloads per species
│   └── profiles/                   # Empirical parameter distributions per growth stage
│
├── esp32/                          # Edge Firmware (C++ / Arduino IDE / PlatformIO)
│   ├── firmware.ino                # ESP32 sensor acquisition & Wi-Fi HTTP POST client
│   └── hardware_config.h           # GPIO pinout mapping for DHT11, DS18B20, Soil, MQ-135
│
├── docs/                           # Architectural & Dataset Documentation
│   ├── project_audit.md            # Comprehensive workspace inspection report
│   ├── dataset_inventory.md        # Granular inventory of all 19 workspace datasets
│   ├── dataset_sources.md          # Candidate source verification registry
│   ├── species_catalogue.md        # 12 core species specifications & availability matrix
│   ├── parameter_catalogue.md      # Comprehensive parameter catalogue & sensor mapping
│   └── system_architecture.md      # This document: Architecture & database design
│
├── tests/                          # Automated Testing Suite
│   ├── test_api.py                 # Endpoint unit & integration tests
│   ├── test_schemas.py             # Pydantic validation tests
│   └── test_simulation.py          # Synthetic data distribution tests
│
├── Datasets/                       # PRESERVED ORIGINAL DATASETS (UNCHANGED)
│   ├── Indoor Air Pollution Data.csv
│   ├── archive (1).zip
│   └── Polutry_dataset/
│
├── Mushroom_dataset/               # PRESERVED ORIGINAL DATASETS (UNCHANGED)
│   ├── aqua_dataset/               # (Contains FWI India, WQD, Fishpond, Tilapia datasets)
│   ├── Annotated Oyster Mushroom Images/
│   └── ... (all original spreadsheets and research assets preserved)
│
├── .env.example                    # Environment configuration template
├── .gitignore                      # Git exclusion rules
└── README.md                       # Executive project documentation
```

---

## 3. End-to-End System Data Flow

The platform executes a sequential, resilient data pipeline from edge sensor acquisition to visualization and predictive intelligence:

```mermaid
flowchart TD
    subgraph Ingestion Layer
        HW[ESP32 Hardware Rig\nDHT11, Soil ADC, MQ-135, DS18B20 (Aqua), NPK (Pending)] -->|HTTP POST JSON / Serial\nLocalhost| API[FastAPI Ingestion Endpoint\n/api/v1/telemetry]
        SIM[Python Sensor Simulator\nRealistic Synthetic Profiles] -->|HTTP POST JSON\nLocalhost| API
        OP[Farmer Manual Entry\nHarvests, Feed, Stage] -->|Web UI Form POST| API
    end

    subgraph Backend Validation & Logic
        API --> VAL{Pydantic Schema\nValidation}
        VAL -->|Valid Payload| PROC[Telemetry Processing Service]
        VAL -->|Invalid| ERR[422 Validation Error Log]
        PROC --> DB[(MySQL 8.0 Database\nInnoDB Tables)]
        PROC --> ALRT{Threshold\nEvaluation Engine}
        ALRT -->|Out of Range| EVT[Alert Generation Service]
        EVT --> DB
    end

    subgraph Intelligence & External Services
        WTH[Weather Intelligence Service\nMock Provider / Open-Meteo] -->|Meteorological Metrics| PROC
        DB --> AI_PIPE[AI Feature Pipeline\nScikit-learn Models]
        AI_PIPE --> RISK[Risk Assessment &\nDegradation Forecasting]
        RISK --> DB
    end

    subgraph Presentation Layer
        DB --> REST[/api/v1/dashboard & /api/v1/telemetry]
        REST --> UI[Vanilla JS Frontend Dashboard]
        UI --> CHARTS[Chart.js Real-time\n& Historical Charts]
        UI --> NOTIF[Visual Alert Banners\n& Status Indicators]
    end
```

### Detailed Pipeline Stages:
1. **Payload Generation:** Every $N$ seconds (default 10s), the ESP32 (or simulator) samples sensors, constructs a structured JSON payload identifying `device_id`, `farm_unit_id`, `timestamp`, and raw/converted sensor metrics, and dispatches it via HTTP POST with an API authentication token header (`X-IoT-Key`).
2. **FastAPI Ingestion & Validation:** FastAPI routes validate the payload against strictly typed Pydantic models. Malformed payloads (e.g. non-numeric readings, missing timestamps) are rejected with HTTP 422 before reaching the database.
3. **Persistent Storage:** Validated records are inserted asynchronously into the MySQL `telemetry_readings` table via an SQLAlchemy connection pool.
4. **Automated Alert Evaluation:** The processing engine compares the reading against the active species and growth stage's dynamic thresholds. If dissolved oxygen drops below critical levels or ammonia spikes, an alert record is committed to `alert_notifications`.
5. **Weather Correlation:** The backend cross-references current farm microclimate metrics against the weather service cache (predicting temperature changes or rain events).
6. **Dashboard Polling / Streaming:** The vanilla JavaScript frontend requests recent telemetry and aggregated averages via REST API (`/api/v1/dashboard/summary`) and updates Chart.js canvases smoothly without full page reloads.

---

## 4. MySQL 8.0 Relational Database Schema Design

The relational database architecture is normalized to 3NF, enforcing referential integrity, foreign key constraints, and performance indexes for timeseries queries.

```mermaid
erDiagram
    DOMAINS ||--o{ SPECIES : contains
    SPECIES ||--o{ SPECIES_GROWTH_STAGES : defines
    DOMAINS ||--o{ FARM_UNITS : categorizes
    SPECIES ||--o{ FARM_UNITS : houses
    FARM_UNITS ||--o{ SENSOR_DEVICES : monitors
    FARM_UNITS ||--o{ TELEMETRY_READINGS : records
    SENSOR_DEVICES ||--o{ TELEMETRY_READINGS : produces
    FARM_UNITS ||--o{ WEATHER_LOGS : associates
    FARM_UNITS ||--o{ ALERT_NOTIFICATIONS : triggers
    SPECIES_GROWTH_STAGES ||--o{ ALERT_THRESHOLDS : bounds

    DOMAINS {
        int id PK
        string code UK
        string name
        string description
    }

    SPECIES {
        int id PK
        int domain_id FK
        string common_name
        string scientific_name
        string primary_purpose
        boolean is_core_species
    }

    SPECIES_GROWTH_STAGES {
        int id PK
        int species_id FK
        string stage_name
        int stage_order
        int duration_days
        decimal temp_min
        decimal temp_optimal
        decimal temp_max
        decimal humidity_min
        decimal humidity_optimal
        decimal humidity_max
    }

    FARM_UNITS {
        int id PK
        int domain_id FK
        int current_species_id FK
        int current_stage_id FK
        string name
        string unit_type
        decimal latitude
        decimal longitude
        decimal capacity_volume
        int current_stock_count
        timestamp cycle_start_date
    }

    SENSOR_DEVICES {
        int id PK
        int farm_unit_id FK
        string device_uuid UK
        string hardware_model
        string ip_address
        string mac_address
        timestamp last_seen
        boolean is_active
    }

    TELEMETRY_READINGS {
        bigint id PK
        int farm_unit_id FK
        string species_id FK
        int device_id FK
        timestamp recorded_at
        string parameter_id
        decimal numeric_value
        string unit
        string source_type
        boolean is_simulated
    }

    WEATHER_LOGS {
        bigint id PK
        int farm_unit_id FK
        timestamp recorded_at
        decimal ambient_temp
        decimal relative_humidity
        decimal atmospheric_pressure
        decimal precipitation_mm
        decimal wind_speed_ms
        string weather_condition
        boolean is_mock
    }

    ALERT_NOTIFICATIONS {
        bigint id PK
        int farm_unit_id FK
        timestamp triggered_at
        string severity
        string parameter_name
        decimal observed_value
        decimal threshold_limit
        string message
        boolean is_acknowledged
    }
```

---

## 5. Standard IoT JSON Telemetry Payload Specification

All telemetry data submitted to the backend `/api/v1/telemetry` endpoint follows this unified batch JSON schema (example Mushroom Unit #3 hardware payload):

```json
{
  "farm_unit_id": 3,
  "species_id": "oyster_mushroom",
  "device_uuid": "esp32-node-mushroom-01",
  "source_type": "hardware",
  "is_simulated": false,
  "readings": [
    {"parameter_id": "indoor_temperature", "numeric_value": 24.5, "unit": "°C", "data_quality": "good"},
    {"parameter_id": "relative_humidity", "numeric_value": 86.0, "unit": "%", "data_quality": "good"},
    {"parameter_id": "substrate_moisture_index", "numeric_value": 185.0, "unit": "index", "data_quality": "good"},
    {"parameter_id": "air_quality_index", "numeric_value": 265.0, "unit": "index", "data_quality": "good"},
    {"parameter_id": "nitrogen_mg_kg", "numeric_value": 112.0, "unit": "mg/kg", "data_quality": "good"},
    {"parameter_id": "phosphorus_mg_kg", "numeric_value": 56.0, "unit": "mg/kg", "data_quality": "good"},
    {"parameter_id": "potassium_mg_kg", "numeric_value": 144.0, "unit": "mg/kg", "data_quality": "good"}
  ]
}
```
*(Note: Until the RS485 NPK sensor is wired and configured on ESP32, live hardware payloads omit N, P, K and the dashboard displays them honestly as `Unavailable` or Prototype Simulation.)*

---

## 6. Security, Reliability & Data Integrity Architecture (Phase 7 Audit Baseline)

### 6.1 Telemetry Ingestion Authentication
To defend against unauthorized payload injection into precision farm records:
- **`X-API-Key` Ingestion Header:** `POST /api/v1/telemetry` validates the `X-API-Key` header against `settings.IOT_INGEST_API_KEY`.
- **Configurable Enforcement:** In development mode with simulation payloads, API keys are optional to enable fluid testing. In production (`APP_ENV=production`) or when `REQUIRE_INGEST_AUTH=True`, hardware submissions without a valid key are rejected immediately with `401 Unauthorized`.

### 6.2 OWASP Security Response Headers
Global HTTP middleware intercepts all responses to enforce standard defensive headers:
- `X-Content-Type-Options: nosniff` (prevention of MIME type confusion attacks)
- `X-Frame-Options: SAMEORIGIN` (clickjacking protection for farm dashboards)
- `X-XSS-Protection: 1; mode=block` (legacy reflective cross-site scripting filter)
- `Referrer-Policy: strict-origin-when-cross-origin` (credential leakage protection)

### 6.3 Exception Masking & Information Disclosure Prevention
- **Global Unhandled Exception Handler:** Uncaught exceptions in FastAPI are caught at the root level, logged internally with full tracebacks, and returned to clients as structured JSON (`HTTP 500 Internal Server Error`) without disclosing file paths, environment variables, or database connection strings.
- **Sanitized Endpoint Error Handlers:** Routes caught by database or inference failures return structured problem descriptions (`Telemetry processing failed: <ErrorType>`) rather than raw SQL or Python exceptions.

### 6.4 Sensor Physical Bounds & Biological Validation
Telemetry payloads undergo multi-layered boundary verification in Pydantic:
- **pH Level:** Restricted to $[0.0, 14.0]$.
- **Dissolved Oxygen:** Restricted to non-negative real numbers ($\ge 0.0\text{ mg/L}$).
- **Relative Humidity:** Restricted to $[0.0\%, 100.0\%]$.
- **Ammonia, $CO_2$, Turbidity, TDS, EC:** Enforced non-negative physical values.
- **Finite Number Enforcement:** Explicit rejection of `NaN` and $\pm\infty$.
- **Batch Rate Limiting:** Capped at a maximum of 200 telemetry items per batch payload.
- **Timestamp Plausibility:** Measurement timestamps must fall between the year 2020 and 3 days into the future.

### 6.5 Idempotent Ingestion & Duplicate Suppression
Network retries from IoT nodes or flaky field routers are guarded by idempotency logic in `TelemetryRepository.save_readings()`:
- If a reading matching `(farm_unit_id, parameter_id, recorded_at)` already exists in MySQL (or in the in-memory fallback ring-buffer), the existing record is returned without inserting a duplicate row.

---

## 7. Phased Implementation Roadmap & Boundary

```
+--------------------------------------------------------------------------------------------------------------------+
|                                             PHASED IMPLEMENTATION ROADMAP                                          |
+--------------------------+-------------------------------------+---------------------------------------------------+
| Project Phase            | Core Scope & Objectives             | Boundary Constraints                              |
+--------------------------+-------------------------------------+---------------------------------------------------+
| **PHASE 1 (COMPLETED)**  | • Workspace inspection & audit      | Architectural and documentation foundation        |
| **PHASE 2 (COMPLETED)**  | • MySQL DDL & FastAPI backend       | Schema DDL, seed data, simulator baseline         |
| **PHASE 3 (COMPLETED)**  | • Responsive multi-domain frontend  | HTML5, CSS3, Vanilla JS, Chart.js, simulator UI   |
| **PHASE 4 (COMPLETED)**  | • Scikit-learn AI pipelines         | Scientific dataset audit, reproducible models     |
| **PHASE 4.1 (COMPLETED)**| • ML reliability & leakage audit    | Target leakage resolution, honest boundaries      |
| **PHASE 5 (COMPLETED)**  | • Software completion & DB stab.    | Storage visibility, live Open-Meteo, THI math     |
| **PHASE 6 (COMPLETED)**  | • End-to-end verification & QA      | Comprehensive dashboard QA, asset delivery        |
| **PHASE 6.1 (COMPLETED)**| • MySQL persistence verification    | Provisioning script fix, port 8000 resolution     |
| **PHASE 7 (COMPLETED)**  | • Security, reliability & readiness | Ingestion auth, physical bounds, idempotency,      |
|                          |   audit & regression testing        | OWASP headers, 87 automated tests passing         |
+--------------------------+-------------------------------------+---------------------------------------------------+
| **PHASE 8 (NEXT)**       | • Physical ESP32 firmware           | Flash physical ESP32 rig with DHT11, DS18B20,     |
| Physical IoT Integration | • Sensor calibration & field tuning | soil moisture fork, and MQ-135 sensor.            |
|                          | • End-to-end integration testing    | **REQUIRES EXPLICIT USER APPROVAL TO BEGIN**.     |
+--------------------------+-------------------------------------+---------------------------------------------------+
```

*Phase 7 is complete. Execution stops here at the Phase 7 boundary. No physical hardware has been implemented or modified without approval.*
