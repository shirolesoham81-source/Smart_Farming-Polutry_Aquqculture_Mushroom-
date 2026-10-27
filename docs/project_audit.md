# Phase 1 Project Audit Report

**Project Title:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming Using IoT and Weather Intelligence  
**Audit Timestamp:** October 13, 2026  
**Auditor:** Senior Full-Stack Developer, IoT Systems Architect & AI/ML Engineer  
**Workspace Path:** `c:\Users\SOHAM\Desktop\EDI`  

---

## 1. Executive Summary

This audit assesses the state of the workspace for the integrated smart agricultural monitoring system spanning **Aquaculture**, **Poultry**, and **Mushroom Farming**. The inspection was conducted following strict preservation constraints: **no existing files were modified, relocated, or deleted**.

### Key Audit Findings:
1. **Workspace Structure as Found:** The workspace initially contained no web source code, application backend, database schemas, or project configuration files. It consisted solely of two root directories: `Datasets` (containing indoor air pollution and poultry datasets) and `Mushroom_dataset` (containing mushroom cultivation data, laboratory biochemical panels, scanned images, and an embedded `aqua_dataset` subfolder).
2. **Structural Anomalies Discovered:**
   - **Misplaced Aquaculture Folder:** All aquaculture data (including FWI India farm data, continuous monitoring campaigns, fishpond multisensor CSVs, and Tilapia Colombia datasets) is currently located inside `Mushroom_dataset/aqua_dataset`. In accordance with Phase 1 preservation rules, this folder has been left intact and documented.
   - **Corrupted / Incomplete Download:** An incomplete Chrome browser download file named `Unconfirmed 822141.crdownload` (990,855,177 bytes / ~945 MB) was identified in `Mushroom_dataset`. Cross-referencing against `ReadMe.pdf` in the same directory confirms this corresponds to an interrupted download of the 990 MB **Pleurotus Mushroom Dataset (Zenodo record 15467287)**.
   - **Deeply Nested Archive Extractions:** In `Mushroom_dataset/Scanned images of Oyster mushrooms mycelium grown`, folder structures were extracted redundantly with multiple duplicate nested paths (`Scanned images.../Scanned images.../New folder/Processed_Results/`).
3. **Hardware Environment Reality:** The target physical hardware includes an ESP32 microcontroller, DHT11 temp/humidity sensor, soil moisture probe, water temperature sensor, and MQ-135 air quality sensor. Strict boundary analysis indicates that **several critical monitoring variables (such as Dissolved Oxygen, pH, and calibrated Ammonia/CO2) cannot be reliably measured with the current hardware alone** and must be supplemented by external observational datasets, simulated payloads, or manual farmer inputs.
4. **Runtime Capabilities:** The host machine is equipped with Python 3.14.0 (with FastAPI, Pandas, NumPy, Scikit-learn, SQLAlchemy, and Uvicorn pre-installed), MySQL Community Server 8.0.46, and Node.js v24.20.0.

---

## 2. Workspace File System Audit

```
c:\Users\SOHAM\Desktop\EDI
├── Datasets/
│   ├── Indoor Air Pollution Data.csv                                      [13,751,316 bytes]
│   ├── archive (1).zip  (contains iot_telemetry_data.csv)                [7,067,877 bytes]
│   └── Polutry_dataset/
│       ├── 1-s2.0-S0032579124002128-main.pdf                             [1,867,969 bytes]
│       ├── Data_poultry.xlsx                                              [12,429 bytes]
│       ├── Environmental Monitoring Dataset for Broiler Chickens...xlsx   [216,079 bytes]
│       └── archive (2).zip  (contains Egg_Production.csv)                [1,307 bytes]
│
├── Mushroom_dataset/
│   ├── aqua_dataset/                                                      [CRITICAL: Misplaced folder]
│   │   ├── Data IoTMLCQ.xlsx                                              [3,644,463 bytes]
│   │   ├── WQD.xlsx                                                       [925,902 bytes]
│   │   ├── fishpond_dataset_multiclass_2153.csv                           [158,936 bytes]
│   │   ├── Read me.txt                                                    [1,235 bytes]
│   │   ├── archive (1)/ & archive (1).zip (Tilapia Colombia 2024)         [528,326 bytes]
│   │   ├── Data-Campaign-Data-main/ & .zip (FWI Continuous Monitoring)    [2,292,347 bytes]
│   │   └── fwi-farm-data-india-main/ & .zip (FWI Ponds, Stocking, WQ)     [469,875 bytes]
│   ├── Annotated Oyster Mushroom Images/ & .rar                           [498,997,584 bytes]
│   ├── Scanned images of Oyster mushrooms mycelium grown/ & .zip          [18,417,236 bytes]
│   ├── Amino-acid-statistics.xlsx                                         [55,463 bytes]
│   ├── Antioxidant-statistics.xlsx                                        [26,588 bytes]
│   ├── Arginine-statistics.xlsx                                           [54,478 bytes]
│   ├── Beta-glucan-statistics.xlsx                                        [54,329 bytes]
│   ├── Bioefficiency Data.xlsx                                            [12,619 bytes]
│   ├── Cap-and-cluster-data-statistics.xlsx                              [119,587 bytes]
│   ├── Crude-protein-statistics.xlsx                                      [54,416 bytes]
│   ├── Glutamic-acid-statistics.xlsx                                      [54,040 bytes]
│   ├── Histidine-statistics.xlsx                                          [53,388 bytes]
│   ├── experiment1-amino-acid-panel.xlsx                                  [18,599 bytes]
│   ├── experiment2-amino-acid-panel.xlsx                                  [20,025 bytes]
│   ├── experiment3-amino-acid-panel.xls                                   [46,592 bytes]
│   ├── mushroom-data.csv                                                  [4,134 bytes]
│   ├── mushrooms.csv                                                      [374,004 bytes]
│   ├── GJRALS532015.pdf                                                   [268,022 bytes]
│   ├── ReadMe.pdf                                                         [432,759 bytes]
│   └── Unconfirmed 822141.crdownload                                      [990,855,177 bytes - INCOMPLETE]
```

### File Statistics Breakdown:
- **Total Tabular Datasets:** 31 `.csv` files, 19 `.xlsx` workbooks, 1 `.xls` workbook.
- **Image Artifacts:** 120 `.png` scans of mycelium cultures + ~8,000 annotated mushroom JPEG images inside archive.
- **Documentation & Research Papers:** 3 scientific `.pdf` files, 4 `.md` files (from FWI sub-repositories), 1 `.txt` readme.
- **Compressed Archives:** 6 `.zip` files, 5 `.rar` files.
- **Incomplete Browser Artifacts:** 1 `.crdownload` file (945 MB).

---

## 3. Preservation & Integrity Verification

To adhere strictly to instructions:
1. **Preserved Existing Data:** Not a single file from `Datasets` or `Mushroom_dataset` was renamed, deleted, moved, or overwritten.
2. **Extracted Archive Policy:** Read operations were conducted either on already extracted directory structures or through in-memory Python decompression (`zipfile`) without altering original archive files.
3. **Data Segregation:** The misplaced `Mushroom_dataset/aqua_dataset` has not been altered or moved to avoid breaking existing relative paths in any user scripts; instead, the system architecture documents its exact location and provides an abstracted data ingestion layer.

---

## 4. Host Environment & Runtime Status

| Component | Detected Version | Status / Notes |
|---|---|---|
| **Operating System** | Windows 11 (build x64) | Active local development environment |
| **Python** | 3.14.0 (WindowsApps/py.exe) | Fully functional; core AI/ML stack installed |
| **FastAPI** | 0.141.1 | Installed; ready for REST API service |
| **Uvicorn** | 0.52.4 | Installed; ASGI development server ready |
| **SQLAlchemy** | 2.0.52 | Installed; ORM & connection pool ready |
| **Pandas** | 3.0.5 | Installed; high-performance data manipulation |
| **NumPy** | 2.4.1 | Installed; numerical vector operations |
| **Scikit-learn** | 1.9.0 | Installed; ready for regression, classification & clustering |
| **Openpyxl** | 3.1.5 | Installed; reads modern `.xlsx` workbooks |
| **PyPDF** | 6.20.1 | Installed during audit for PDF metadata extraction |
| **MySQL Server** | 8.0.46 Community (Win64) | Installed locally (`C:\Program Files\MySQL\MySQL Server 8.0`) |
| **Node.js** | v24.20.0 | Installed (PowerShell script execution policy restricts npm.ps1) |

---

## 5. Hardware Capabilities & Reality Check

The hardware specification provided for the project comprises:
1. **ESP32 Microcontroller** (Dual-core Tensilica Xtensa 32-bit, Wi-Fi 802.11 b/g/n, Bluetooth, 12-bit ADC).
2. **DHT11 Sensor** (Digital relative humidity and temperature).
3. **Growing-Medium / Soil Moisture Sensor** (Resistive / capacitive fork).
4. **Water Temperature Sensor** (DS18B20 1-wire digital probe).
5. **MQ-135 Gas Sensor** (Metal Oxide Semiconductor air quality / ammonia / CO2).

### Critical Sensor Limitations & Architectural Boundary:

```
+----------------------------------------------------------------------------------------------------+
|                                    HARDWARE REALITY MATRIX                                         |
+---------------------+-------------------------------+----------------------------------------------+
| Sensor Component    | Verified Physical Capacity    | Known Limitations & Operational Constraints  |
+---------------------+-------------------------------+----------------------------------------------+
| ESP32 MCU           | Wi-Fi, HTTP/JSON client, ADC  | Non-linear ADC (0.1V - 2.6V); requires       |
|                     |                               | calibration lookup for analog sensors.       |
| DHT11               | Temp: 0 to 50°C (±2°C)        | Severe limitation: Cannot measure RH >80%    |
|                     | RH: 20 to 80% (±5%)           | accurately. Mushroom fruiting requires       |
|                     |                               | 85-95% RH! Winter poultry drops below 0°C.   |
| DS18B20 Probe       | Temp: -55 to +125°C (±0.5°C)  | Reliable for aquaculture water and mushroom   |
|                     | Waterproof 1-wire protocol    | substrate temperature monitoring.            |
| Soil Moisture Fork  | Raw analog voltage output     | Does NOT output true substrate moisture %    |
|                     |                               | without volumetric water content (VWC)       |
|                     |                               | calibration curve for straw/sawdust/compost. |
| MQ-135 Gas Sensor   | Resistance ratio (Rs/Ro)      | High cross-sensitivity to humidity and temp. |
|                     |                               | Cannot output true NH3/CO2 ppm without       |
|                     |                               | 24h burn-in, known clean-air Ro calibration, |
|                     |                               | and temperature/RH compensation polynomial.  |
| Dissolved Oxygen    | NOT PRESENT ON HARDWARE       | CANNOT BE MEASURED BY PHYSICAL RIG.          |
| pH Sensor           | NOT PRESENT ON HARDWARE       | CANNOT BE MEASURED BY PHYSICAL RIG.          |
| NDIR CO2 Sensor     | NOT PRESENT ON HARDWARE       | CANNOT BE MEASURED BY PHYSICAL RIG.          |
+---------------------+-------------------------------+----------------------------------------------+
```

### Architectural Mitigation:
1. **Dissolved Oxygen & pH:** Must be ingested from observational datasets (such as FWI India and fishpond multisensor data), simulated during development, or recorded via farmer manual entry.
2. **Substrate Moisture:** Must be labeled as "Raw Analog Soil Resistance/Conductance Index (0–4095)" until laboratory gravimetric calibration is established.
3. **MQ-135 Gas Index:** Must be reported as an "Air Quality Sensor Index (AQI/MOS ratio)" rather than scientific ppm of ammonia unless compensated using the DHT11 temperature/humidity curve.

---

## 6. Phase 1 Deliverables Summary

The following files have been prepared for Phase 1:
- [x] `.gitignore`: Ignoring virtual environments, cache, OS files, and temporary downloads.
- [x] `.env.example`: Complete environment template covering MySQL, FastAPI, IoT, Weather, and AI configs.
- [x] `docs/project_audit.md`: This comprehensive audit report.
- [x] `docs/dataset_inventory.md`: Systematic inventory of all 19 workspace datasets.
- [x] `docs/dataset_sources.md`: Verified registry of external candidate dataset sources.
- [x] `docs/species_catalogue.md`: Registry of the 12 target species + custom extensibility.
- [x] `docs/parameter_catalogue.md`: Parameter catalogue, units, measurement methods, and hardware classifications.
- [x] `docs/system_architecture.md`: Modular system architecture, data flow, and database schema blueprint.
- [x] `README.md`: High-level project documentation, architecture overview, and setup instructions.

---

## 7. Recommended Scope for Phase 2 (Awaiting Approval)

1. **Database Setup:** Initialize MySQL schema tables for species registry, farm units, telemetry readings, weather intelligence logs, and alert thresholds.
2. **FastAPI Backend Core:** Implement modular REST endpoints (`/api/v1/telemetry`, `/api/v1/species`, `/api/v1/weather`, `/api/v1/dashboard`).
3. **Sensor Simulator:** Build a realistic Python telemetry generator simulating ESP32 JSON payloads for all 12 species based on empirical dataset distributions.
4. **Weather Intelligence Provider:** Create the mock weather service with realistic weather conditions and forecasting hooks.
5. **Frontend Baseline:** Create responsive dashboard shell using semantic HTML5, CSS3, vanilla JS, and Chart.js.
