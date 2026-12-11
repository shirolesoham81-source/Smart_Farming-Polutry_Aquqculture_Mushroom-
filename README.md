# AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming Using IoT and Weather Intelligence

[![Python 3.14](https://img.shields.io/badge/Python-3.14-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![MySQL 8.0](https://img.shields.io/badge/Database-MySQL%208.0-orange.svg)](https://www.mysql.com/)
[![SQLAlchemy](https://img.shields.io/badge/ORM-SQLAlchemy%202.0-red.svg)](https://www.sqlalchemy.org/)
[![Frontend](https://img.shields.io/badge/Frontend-Monochrome%20Instrument%20v2%20%2F%20HTML5%20%2F%20CSS3%20%2F%20Vanilla%20JS-047857.svg)]()
[![Tests](https://img.shields.io/badge/Tests-192%20Passing-brightgreen.svg)]()

---

## 1. Executive Project Overview

This project implements an enterprise-grade, integrated precision agriculture monitoring and intelligence platform for three disparate yet complementary agro-farming domains:
1. **Aquaculture:** Hydro-biological pond and recirculating aquaculture systems monitoring dissolved oxygen, water temperature, pH, and finfish growth kinetics.
2. **Poultry:** Microclimate and air quality monitoring in broiler, layer, and desi chicken housing tracking heat stress index, ammonia buildup, and mortality risk.
3. **Mushroom Farming:** Controlled-environment solid-state fungal cultivation managing spawn colonization, primordia pinning, fruiting relative humidity, and $CO_2$ ventilation.

The platform bridges physical IoT edge sensing with local meteorological forecasting and empirical machine learning models to prevent crop failure, disease outbreaks, and catastrophic mortality.

---

## 2. Technology Stack Specification

| Layer | Technology | Architectural Role & Rules |
|---|---|---|
| **Frontend** | HTML5, Modern Vanilla CSS3, Modern JavaScript (ES6+) | **Zero external frontend frameworks**. No React, Angular, Vue, or jQuery. Fast, accessible, responsive layout. |
| **Data Visualizations** | Chart.js (v4.x) | Real-time timeseries canvases, multi-axis microclimate monitoring graphs. |
| **Backend API** | Python 3.14 + FastAPI + Uvicorn | High-performance asynchronous REST API with Pydantic v2 validation. **No Flask, no Node.js backend**. |
| **Primary Database** | MySQL Server 8.0 (InnoDB) | Relational persistence with connection pooling, foreign keys, and indexes. **No SQLite primary database**. |
| **Data Processing** | Pandas (v3.0+) & NumPy (v2.4+) | In-memory timeseries aggregation, sensor smoothing, and feature matrix preparation. |
| **Machine Learning** | Scikit-learn (v1.9+) | Supervised water degradation classification, broiler heat stress scoring, egg production drop regression. |
| **IoT Hardware** | ESP32 Microcontroller | C++ Arduino firmware streaming JSON telemetry payloads over Wi-Fi HTTP POST. |
| **Weather Intelligence** | Weather API Service (Mock Mode in Dev) | Pluggable meteorological provider (Open-Meteo) tracking temperature, humidity, rainfall, and barometric pressure. |
| **Configuration** | python-dotenv (`.env`) | Environment variable isolation; template committed as `.env.example`. |

---

## 3. The 12 Core Registered Farming Species

The system implements an extensible species registry supporting **12 core agricultural categories**:

```
+--------------------------------------------------------------------------------------------------------------------+
|                                             12 CORE REGISTERED SPECIES                                             |
+--------------------------+-------------------------------------+---------------------------------------------------+
| Farming Domain           | Species Common Name                 | Binomial Nomenclature (Scientific Name)           |
+--------------------------+-------------------------------------+---------------------------------------------------+
| A. Aquaculture           | 1. Tilapia                          | *Oreochromis niloticus* (Nile Tilapia)            |
|                          | 2. Rohu                             | *Labeo rohita* (Major Indian Carp)                |
|                          | 3. Catla                            | *Catla catla* (Major Indian Carp)                 |
|                          | 4. Common Carp                      | *Cyprinus carpio*                                 |
+--------------------------+-------------------------------------+---------------------------------------------------+
| B. Poultry               | 5. Broiler Chicken                  | *Gallus gallus domesticus* (Cobb 500, Ross 308)   |
|                          | 6. Layer Chicken                    | *Gallus gallus domesticus* (BV-300, Hy-Line)      |
|                          | 7. Country Chicken (Desi)           | *Gallus gallus domesticus* (Aseel, Kadaknath)     |
|                          | 8. Turkey                           | *Meleagris gallopavo* (Broad Breasted White)      |
+--------------------------+-------------------------------------+---------------------------------------------------+
| C. Mushroom Farming      | 9. Oyster Mushroom                  | *Pleurotus ostreatus* (also *P. florida*)         |
|                          | 10. Button Mushroom                 | *Agaricus bisporus*                               |
|                          | 11. Milky Mushroom                  | *Calocybe indica*                                 |
|                          | 12. Shiitake                        | *Lentinula edodes*                                |
+--------------------------+-------------------------------------+---------------------------------------------------+
| D. Extensible Registry   | 13. Other / Custom Species          | Polymorphic custom schema for emergent species    |
+--------------------------+-------------------------------------+---------------------------------------------------+
```

---

## 4. Quickstart: Installation, Database Setup & Running the Application

### 4.1. Prerequisites
- Python 3.10+ (Tested on Python 3.14.0)
- MySQL Server 8.0 Community Edition (Running on port 3306)

### 4.2. Environment Configuration
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```

Install Python dependencies:
```powershell
py -m pip install -r requirements.txt
```

### 4.3. MySQL Database Provisioning
Follow the detailed guide in [docs/database_setup.md](docs/database_setup.md):

**Option A: Automated Administrator Script (Recommended)**
Run the automated PowerShell provisioning script:
```powershell
powershell -ExecutionPolicy Bypass -File database/provision_database.ps1
```
*(Prompts securely for MySQL root password, provisions `smart_farm_user` across `localhost`, `127.0.0.1`, and `%`, initializes all 9 tables and baseline seeds)*

**Option B: Manual MySQL Client Commands**
```powershell
# 1. Provision user & grants:
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database/setup_user.sql

# 2. Execute schema & seed data:
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u smart_farm_user -p smart_farming_db < database/schema.sql
```

### 4.4. Starting the FastAPI Backend
Launch the development server:
```powershell
py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

The API will be available at:
- **Interactive Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **API Status & Storage Mode:** [http://127.0.0.1:8000/api/v1/health](http://127.0.0.1:8000/api/v1/health)
- **Species Registry:** [http://127.0.0.1:8000/api/v1/species](http://127.0.0.1:8000/api/v1/species)
- **Dashboard Summary:** [http://127.0.0.1:8000/api/v1/dashboard/summary](http://127.0.0.1:8000/api/v1/dashboard/summary)
- **Weather Intelligence:** [http://127.0.0.1:8000/api/v1/weather/current](http://127.0.0.1:8000/api/v1/weather/current)
- **Microclimate Differential:** [http://127.0.0.1:8000/api/v1/weather/differential?indoor_temp=28.0&indoor_rh=65.0](http://127.0.0.1:8000/api/v1/weather/differential)

### 4.5. Frontend Startup & Dashboard Navigation

The responsive Vanilla HTML5/CSS3/JS frontend is served directly by FastAPI on port `8000` with zero separate frontend build step:

- **Overview:** `http://127.0.0.1:8000/` (multi-domain farm health summary, domain cards, connectivity status, telemetry trends across 16 domain parameters: 5 Aquaculture, 4 Poultry, 7 Mushroom)
- **Alerts:** `http://127.0.0.1:8000/alerts.html` (Critical/Warning/Info alerts feed, domain/status filters, search, acknowledge/resolve lifecycle)
- **Poultry:** `http://127.0.0.1:8000/poultry.html` (4 species, 4 parameters incl. MQ-135 AQI Prototype, THI heat-stress index, dual-axis trends)
- **Mushroom:** `http://127.0.0.1:8000/mushroom.html` (4 species, 7 parameters: Indoor Temp, RH, Substrate Moisture Index, MQ-135 Air Quality Prototype Index, Nitrogen, Phosphorus, Potassium)
- **Aquaculture:** `http://127.0.0.1:8000/aquaculture.html` (4 species, 5 parameters, Emerson toxic NH3 calculations, parameter availability matrix)

---

### 4.6. ESP32 Hardware Setup, Prototype Mode & Live Operation

#### Connected Hardware Pinout
| Component | ESP32 GPIO | Reported Parameter | Status / Provenance |
|---|---|---|---|
| **DHT11** | `GPIO 4` | `indoor_temperature`, `relative_humidity` | Physically connected (**Hardware Live** in Poultry & Mushroom; **Ambient Temperature Proxy** for Aquaculture) |
| **Soil Moisture Sensor (AO)** | `GPIO 34` | `substrate_moisture_index` (`index`) | Physically connected (**Hardware Live**, uncalibrated `0–100` / ADC relative index) |
| **MQ-135 Gas Sensor (AO)** | `GPIO 35` | `air_quality_index` (`index`) | Physically connected (**Hardware Live** in Poultry & Mushroom; prototype relative indicator, never ppm or official AQI) |
| **Soil/Substrate NPK Sensor** | *Not configured* | `nitrogen_mg_kg`, `phosphorus_mg_kg`, `potassium_mg_kg` (`mg/kg`) | **Hardware Pending / Unavailable** (requires RS485 transceiver wiring, UART pins, baud rate, Modbus registers & calibration before live reads) |
| **DS18B20 Submerged Probe** | `GPIO 18` | `water_temperature` (`°C`, Aquaculture) | **Currently NOT connected / Unavailable** (Aquaculture probe; removed from Mushroom monitoring) |

#### Running the ESP32 Serial Bridge
1. Copy/configure Wi-Fi placeholders in `esp32/esp32_firmware/config.h` and flash `esp32/esp32_firmware/esp32_firmware.ino` to your ESP32 DevKit V1.
2. Start the FastAPI backend (`py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`).
3. Stream USB serial readings into the backend (replace `COM3` with your active serial port):
```powershell
py scripts/esp32_serial_bridge.py --port COM3
```

#### Prototype Mode vs. Hardware-Only Mode
- Toggle via the **Prototype Mode: ON / OFF** button in the top bar (or `POST /api/v1/prototype-mode/toggle`).
- **Prototype Mode ON (Hybrid Demonstration):** Displays `Hardware Live` readings for connected sensors, labels DHT11 water readings `Ambient Temperature Proxy` in Aquaculture, and supplies clearly labeled `Prototype Data (Simulated)` demonstration values for unconnected domain sensors (`Dissolved Oxygen`, `pH Level`, `Turbidity`, `Ammonia`, and `Nitrogen / Phosphorus / Potassium`).
- **Prototype Mode OFF (Strict Hardware-Only):** Reports only physical hardware observations and marks missing sensors (`NPK`, `DS18B20`, electrochemical water/gas probes) cleanly as `Unavailable` without fabrication.

---

## 5. Running the Sensor Telemetry Simulator

The multi-species telemetry simulator generates realistic, physically bounded readings for all 12 species across three reproducible stress scenarios: `normal`, `warning`, and `critical`.

### Basic Generation (Optimal Envelopes):
```powershell
py simulation/telemetry_generator.py --species rohu --scenario normal --count 5
```

### Stress Scenarios (Thermal Shock / Depleted DO / Hypercapnia):
```powershell
py simulation/telemetry_generator.py --species tilapia --scenario critical --count 3
py simulation/telemetry_generator.py --species broiler_chicken --scenario warning --count 5
```

### Simulate All 12 Species:
```powershell
py simulation/telemetry_generator.py --species all --scenario normal --count 1
```

### Stream Live Simulated Telemetry into FastAPI:
Ensure the FastAPI server is running on port 8000, then execute:
```powershell
py simulation/telemetry_generator.py --species rohu --scenario warning --count 10 --interval 2.0 --post-to-api
```

### Export Simulation Data to JSON:
```powershell
py simulation/telemetry_generator.py --species broiler_chicken --scenario critical --count 20 --output-json simulation_sample.json
```

---

## 6. Running Automated Tests

Execute the comprehensive automated test suite:
```powershell
py -m pytest tests -v
```

Tests cover:
- `/api/v1/health` connectivity check
- `/api/v1/domains` list
- `/api/v1/species` listing & domain filtering
- `/api/v1/species/{id}` detail lookup & 404 handling
- `/api/v1/telemetry` single & batch ingestion
- Telemetry validation, simulation flag enforcement, and MQ-135 ppm restrictions
- `/api/v1/telemetry/latest` retrieval
- `/api/v1/weather/current` mock meteorological generation
- `simulation/telemetry_generator.py` all 12 species profiles
- `/` executive overview HTML page serving
- `/overview` and `/index.html` route aliases
- `/aquaculture` and `/aquaculture.html` finfish monitoring
- `/poultry` and `/poultry.html` avian shed microclimate
- `/mushroom` and `/mushroom.html` fungal grow room microenvironment
- `/css/style.css`, `/js/api.js`, `/js/charts.js`, `/js/dashboard.js`, and vendor Chart.js static asset delivery
- `/api` root API discovery endpoint

---

## 7. Project Architecture & Directory Layout

```
EDI/
├── ai/                        # Phase 4 AI/ML Engine & Preprocessing Pipelines
│   ├── preprocessing/         # Data cleaning & feature transformers
│   │   ├── aquaculture_preprocessor.py # Tilapia 2024 & Zenodo pond preprocessors
│   │   ├── poultry_preprocessor.py     # Broiler summer/winter THI builder
│   │   └── mushroom_suitability.py    # ICAR-DMR Solan bioclimatic rule engine
│   ├── training/              # Reproducible scikit-learn training scripts
│   │   ├── train_tilapia_risk.py       # Tilapia health risk classifier (RandomForest)
│   │   ├── train_fishpond_degradation.py # Multiclass pond degradation (RandomForest)
│   │   └── train_broiler_heat_stress.py  # Broiler heat stress (GradientBoosting)
│   ├── models/                # Production model artifacts & registry
│   │   ├── aqua_tilapia_health_risk.joblib
│   │   ├── aqua_fishpond_degradation.joblib
│   │   ├── poultry_broiler_heat_stress.joblib
│   │   └── registry.json      # Metadata, provenance, features & unsupported tasks
│   ├── evaluation/            # Baseline comparisons & evaluation reports
│   │   ├── aqua_tilapia_health_risk_eval.json
│   │   ├── aqua_fishpond_degradation_eval.json
│   │   └── poultry_broiler_heat_stress_eval.json
│   └── prediction.py          # Unified, safe PredictionEngine inference service
│
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/  # health, domains, species, telemetry, weather, dashboard, prediction
│   │   ├── core/              # config.py, database.py
│   │   ├── models/            # SQLAlchemy models (domain, species, farm_unit, device, telemetry, weather, alert)
│   │   ├── repositories/      # domain_repository.py, species_repository.py, telemetry_repository.py
│   │   ├── schemas/           # Pydantic validation schemas (common, telemetry, prediction, etc.)
│   │   └── services/          # telemetry_service.py, weather_service.py
│   └── main.py                # FastAPI entrypoint & frontend static server
│
├── frontend/                  # Phase 3 Responsive Multi-Domain Dashboard
│   ├── index.html             # Executive Overview Dashboard (all sectors, units, stream)
│   ├── aquaculture.html       # Finfish Monitoring + AI Water Quality Insights
│   ├── poultry.html           # Avian Microclimate + AI Heat Stress Assessment
│   ├── mushroom.html          # Fungal Grow Room + Bioclimatic Suitability Engine
│   ├── css/
│   │   └── style.css          # Dark agricultural IoT CSS design system & AI cards
│   └── js/
│       ├── api.js             # Reusable FarmAPI client with history & prediction calls
│       ├── charts.js          # Chart.js timeseries visualizer with streaming buffer
│       ├── dashboard.js       # Main controller, polling loop & AI card renderer
│       └── vendor/
│           └── chart.umd.min.js # Local offline-capable Chart.js (v4.4.7) bundle
│
├── database/
│   ├── schema.sql             # MySQL 8.0 DDL (9 normalized tables + seed data)
│   └── setup_user.sql         # Dedicated smart_farm_user provisioning script
│
├── simulation/
│   └── telemetry_generator.py # Multi-species synthetic telemetry generator
│
├── docs/
│   ├── project_audit.md       # Phase 1 audit report
│   ├── dataset_inventory.md   # Inventory of all 19 workspace datasets
│   ├── dataset_sources.md     # Verified external dataset source registry
│   ├── dataset_suitability_report.md # Phase 4 dataset audit, provenance & task justification
│   ├── species_catalogue.md   # 12 core species specifications & availability matrix
│   ├── parameter_catalogue.md # Parameter catalogue & sensor capability mapping
│   ├── system_architecture.md # Technical system architecture & data flow
│   └── database_setup.md      # Detailed MySQL 8.0 provisioning guide
│
├── tests/                     # 40 automated pytest test cases (100% passing)
├── Datasets/                  # Preserved original workspace datasets (read-only)
├── Mushroom_dataset/          # Preserved original workspace datasets (read-only)
├── .env.example               # Configuration template
├── .gitignore                 # Git ignore rules
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

---

## 8. Phase 4 Historical Telemetry & Prediction Endpoints

### 8.1 Historical Telemetry Retrieval
`GET /api/v1/telemetry/history`
- **Query Parameters:** `farm_unit_id` (optional), `species` (optional), `parameter_id` (optional), `start_time` (ISO 8601), `end_time` (ISO 8601), `limit` (default 100, max 1000), `offset` (default 0).
- **Features:** Validates chronological range (`start_time <= end_time`), supports pagination, reports `is_simulation` flag and telemetry provenance. MySQL query with transparent in-memory ring-buffer fallback.

### 8.2 AI Prediction & Bioclimatic Inference
`POST /api/v1/predictions/evaluate`
- **Request Body:**
  ```json
  {
    "domain": "aquaculture",
    "species_id": "tilapia",
    "farm_unit_id": "aqua_pond_01",
    "features": {
      "water_temperature": 27.5,
      "dissolved_oxygen": 6.2,
      "ph_level": 7.3,
      "turbidity_ntu": 4.1
    },
    "is_demonstration_data": false
  }
  ```
- **Response:**
  - Evaluates against trained scikit-learn pipelines (`aqua_tilapia_health_risk`, `aqua_fishpond_degradation`, `poultry_broiler_heat_stress`) or explainable bioclimatic rule engines (`mushroom_bioclimatic_suitability`).
  - Returns `evaluation_type` (`ml_model`, `rule_engine`, `model_unavailable`, or `insufficient_features`).
  - Generates explainable, actionable warnings citing source literature/experiments with strict non-diagnostic boundaries.
  - Returns explicit `model_unavailable` for tasks with insufficient provenance (e.g. Desi chicken, turkey, mushroom disease).

---

## 9. Phased Implementation Roadmap & Boundary

- [x] **Phase 1 (Completed):** Audit, dataset inventory, source research, species/parameter catalogue, architecture setup.
- [x] **Phase 2 (Completed):** MySQL 8.0 schema DDL, dedicated user setup, FastAPI modular backend, Pydantic validation, telemetry ingestion, latest queries, mock weather service, multi-species simulator, automated test suite.
- [x] **Phase 3 (Completed):** Responsive multi-domain frontend dashboard (Overview, Aquaculture, Poultry, Mushroom), Chart.js microclimate timeseries visualizer, client-side streaming buffer, simulator modal integration.
- [x] **Phase 4 (Completed):** Scientific dataset audit & suitability report, reproducible scikit-learn training pipelines with baseline benchmarking, model registry & inference engine, historical telemetry endpoint, prediction evaluation endpoint.
- [x] **Phase 4.1 (Completed):** Scientific reliability audit, target leakage & circularity discovery, demonstration data isolation, fallback repository resilience.
- [x] **Phase 5 (Completed — Software Completion & Database Stabilization):** Multi-host MySQL user configuration, storage mode visibility, live Open-Meteo weather client, multi-scenario simulation, poultry THI calculations.
- [x] **Phase 6 (Completed — End-to-End Software Verification & Dashboard QA):** Multi-domain UI verification, chart responsiveness, alert rendering, and end-to-end telemetry workflows.
- [x] **Phase 6.1 (Completed — MySQL Persistence & Port Conflict Resolution):** Resolved PowerShell `$User` escape syntax in `database/provision_database.ps1`, validated real MySQL persistence across server restarts, and resolved Windows port 8000 conflicts.
- [x] **Phase 7 (Completed — Security, Reliability & Deployment Readiness Audit):**
  - **Security Audit:** OWASP security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `X-XSS-Protection`, `Referrer-Policy`), unhandled exception masking (no tracebacks or credential exposure), and configurable ingestion authentication (`X-API-Key`).
  - **Data Integrity & Physical Bounds:** Strict physical bounds on sensor metrics (pH 0–14, non-negative DO, RH 0–100%, non-negative ammonia/CO2/turbidity/EC, finite bounds rejection for NaN/inf), batch payload limits (max 200 items), and positive farm unit IDs.
  - **Idempotency & Deduplication:** Prevention of duplicate telemetry inserts on network retry by enforcing unique `(farm_unit_id, parameter_id, recorded_at)` matching.
  - **Weather Reliability:** Cache age (`cache_age_seconds`) and stale indicator (`is_stale`) surfacing in API and dashboard pills.
  - **Automated Regression Suite:** 87 automated tests passing (100% pass rate).
- [x] **Phase 8 (Completed — Advanced Dashboard & Feature Completion):**
  - **Historical Trends:** Interactive time ranges (1h, 24h, 7d, 30d) across Aquaculture, Poultry, and Mushroom dashboards using `GET /api/v1/telemetry/history` and Chart.js; distinct hardware vs simulated lines and provenance badges.
  - **Alerts & Interventions:** Actionable alert cards featuring parameter details, observed readings, threshold envelopes, clear causes, recommended corrective actions, deduplication, and operator acknowledgment.
  - **Species Insights:** All 12 catalogue species supported; transparent methodology badges (`Direct Formula` for poultry THI, `Rule-based Assessment` for mushroom envelopes, `Threshold/Demo Model` for fishponds, and `Model Unavailable` for unsupported species).
  - **Microclimate & Weather Intelligence:** Indoor-outdoor thermodynamic differential analysis ($\Delta T$, $\Delta RH$, cooling potential, ventilation recommendations) with live Open-Meteo, cached, and offline mock indicators.
  - **Regression Test Suite:** 101 automated tests passing (100% pass rate).
- [x] **Phase 9 (Completed — AI/ML Validation and Prediction Improvements):**
  - **Dataset Audit & Target Leakage Detection:** Audited all 10 datasets in `docs/phase9_dataset_audit.md`. Identified 100% concordance leakage ($T > 28^\circ\text{C}$ on Tilapia and interval-bounded turbidity on Fishpond).
  - **Transparent Method Classification:** Expanded prediction schema with transparent `method_type` (`trained_ml`, `direct_formula`, `rule_based`, `threshold_demo`, `unavailable`) and `parameters_used` tracking across `backend/app/schemas/prediction.py`, `ai/prediction.py`, and `ai/models/registry.json`.
  - **Zero Sensor Fabrication:** Guaranteed missing sensor metrics return `insufficient_input` or `model_unavailable` rather than fabricated defaults.
  - **Regression Test Suite:** 113 automated tests passing.
- [x] **Phase 10 (Completed — Complete Software Integration, Final Testing & Navy Blue Theme Redesign):**
  - **Navy Blue Theme Redesign:** Transformed the entire frontend into a state-of-the-art IoT monitoring dashboard using a cohesive navy blue (`#071426`, `#0b1f3a`, `#102744`, `#142f50`) and cool blue (`#3b82f6`, `#60a5fa`, `#a9bcd3`) design system across `frontend/css/style.css`, `frontend/js/charts.js`, and all 4 HTML templates.
  - **Consistent 7-Item Navigation:** Standardized operations and domain views (Dashboard / Overview, Aquaculture, Poultry, Mushroom Farming, Historical Trends, Alerts and Monitoring, Weather Intelligence) with functional anchor jumps across all pages.
  - **Full Software Integration:** Verified end-to-end communication across FastAPI REST endpoints, MySQL 8.0 persistence, telemetry simulator, Open-Meteo weather service with cache fallback, and AI prediction evaluation pipeline.
  - **12-Species Isolation:** Verified parameter envelopes, KPI cards, charts, and alerts across all 12 catalogue species.
  - **Cross-Viewport Browser Automation:** Tested and verified desktop (1280x800) and mobile (390x844) layouts using Chromium browser automation.
  - **Regression Test Suite:** 118 automated tests passing (100% pass rate).
- [x] **Phase 11 (Completed — ESP32 Real-Time Hardware Integration, Alerts Engine & UI Finalization):**
  - **Physical Hardware Streaming:** USB serial bridge (`scripts/esp32_serial_bridge.py`) + ESP32 firmware (`esp32/esp32_firmware/`) integrating live DHT11 (`GPIO 4`), capacitive Soil Moisture (`GPIO 34`, uncalibrated index), and MQ-135 (`GPIO 35`, uncalibrated index), while honestly marking DS18B20 (`GPIO 18`) `Unavailable`.
  - **Hybrid Provenance & Prototype Mode:** Live `Hardware Live`, `Ambient Temperature Proxy`, `Prototype Data (Simulated)`, and `Unavailable` states controllable via Prototype Mode ON/OFF.
  - **Smart Alerts & Domain Standardization:** Standardized species thresholds, Emerson aqueous toxic $NH_3$ equilibrium calculations ($17/14$ molecular-weight conversion), severity sorting, acknowledge/resolve lifecycle, and dedicated `Alerts` page.
  - **UI Navigation & Visualisation Fixes:** Standardized navigation (`Overview` -> `Alerts` -> `Poultry` -> `Mushroom` -> `Aquaculture`), Overview monitoring summary cleanup, UTC Chart.js date parsing, historical alert frequency charts, and cross-viewport responsiveness (`1440px`, `1366px`, `768px`, `390px`).
  - **Automated Regression Suite:** **192 tests passing** (unit, API integration, and Chrome Playwright verification).

---

## 10. Production Deployment Recommendations

For production environments:
1. **ASGI Application Server:** Run behind a production process manager such as Gunicorn with Uvicorn worker classes:
   ```bash
   gunicorn backend.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
   ```
2. **Reverse Proxy & TLS Termination:** Place Nginx or Caddy in front of Uvicorn for SSL/TLS encryption (HTTPS), static asset caching, rate limiting, and HTTP/2 support.
3. **Ingestion Authentication:** Set `REQUIRE_INGEST_AUTH=true` in `.env` and provision a secure high-entropy random key for `IOT_INGEST_API_KEY`. Hardware edge nodes must pass this key via the `X-API-Key` HTTP header.
4. **Database Hardening:** Enforce SSL connection flags (`ssl_ca`), rotate `DB_PASSWORD` periodically, restrict `smart_farm_user` host binding to the app server IP, and implement regular automated mysqldump backups.
5. **CORS Restrictions:** Restrict `CORS_ALLOWED_ORIGINS` to the exact production domain(s) instead of localhost.

*Phase 10 is complete. Execution stops here at the Phase 10 boundary. No physical hardware or authentication/RBAC has been implemented without explicit approval.*
