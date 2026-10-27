# Phase 11A.4 — Verify MySQL Telemetry Persistence Report

**Project Path:** `C:\Users\SOHAM\Desktop\EDI`  
**System:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming  
**Date:** October 27, 2026  
**Status:** Verification Complete — Durable MySQL 8.0 Persistence Proven

---

## 1. Executive Summary

Phase 11A.4 verified that hardware-style telemetry payloads (`source_type="hardware"`, `is_simulated=false`) submitted via the existing ingestion API are committed durably to the MySQL 8.0 database (`smart_farming_db.telemetry_readings`) and remain recoverable through the API even after the in-memory cache is purged.

### Key Verification Highlights
1. **Actual Database Storage Mode:** Confirmed as **`persistent_mysql`**. The backend successfully connects to local MySQL 8.0 over TCP port 3306 using dedicated credentials (`smart_farm_user`).
2. **Persistence vs In-Memory Fallback Clarification:** The API endpoint `POST /api/v1/telemetry` returns `HTTP 201 Created` in both storage modes. However, `GET /api/v1/health` and `GET /api/v1/telemetry/history` explicitly report `storage_mode="persistent_mysql"`. True MySQL persistence was verified through direct database queries and fresh session retrieval.
3. **Hardware Sensor Ingestion:** Submitted test records with realistic DHT11 values (`indoor_temperature=23.40 °C`, `relative_humidity=86.50%`), uncalibrated relative soil index (`substrate_moisture_index=68.20 index`), and raw MQ-135 reading (`air_quality_index=112.00 index`).
4. **DS18B20 Omission Verified:** Verified that no fabricated zero or synthetic values for `water_temperature` or `substrate_temperature` were written to MySQL.
5. **Persistence Across Simulated Server Restart:** Completely purging `_IN_MEMORY_TELEMETRY` followed by querying via a fresh application client and direct database connection proved that data survives memory clearance and persists on disk in MySQL.
6. **Data Integrity & Zero Data Loss:** Baseline project telemetry (256 rows: 210 hardware, 46 simulation) was strictly preserved. Automated test records were tracked and cleaned up through an isolated test fixture, leaving zero test residue.
7. **Regression Test Suite:** Executed **139 tests** across the entire project with **100% pass rate** in 6.02 seconds.

---

## 2. Actual Database Storage Mode & Connection Verification

### Database Health & Status
Running `check_database_connection()` in `backend/app/core/database.py` and querying `GET /api/v1/health` returned:
- **`status`:** `"healthy"`
- **`storage_mode`:** `"persistent_mysql"`
- **`is_persistent`:** `true`
- **`database.status`:** `"connected"`
- **`database.engine`:** `"mysql-8.0"`
- **`database.database`:** `"smart_farming_db"`

### Transaction & Commit Behavior
Inspecting `TelemetryRepository.save_readings()` in `backend/app/repositories/telemetry_repository.py`:
1. **In-Memory Cache:** The repository always appends an ephemeral copy of the incoming record to `_IN_MEMORY_TELEMETRY` (a deque buffer with max length 2,000).
2. **MySQL Idempotency Check:** If `self.db is not None`, it queries MySQL for an existing record with identical `(farm_unit_id, parameter_id, recorded_at)` before inserting:
   ```python
   existing = self.db.query(TelemetryReading).filter(
       TelemetryReading.farm_unit_id == rec["farm_unit_id"],
       TelemetryReading.parameter_id == rec["parameter_id"],
       TelemetryReading.recorded_at == rec["recorded_at"],
   ).first()
   if existing:
       saved_responses.append(TelemetryRecordResponse.model_validate(existing))
       continue
   ```
3. **Staging & Flushing:** If new, an ORM instance `TelemetryReading` is created, attached to the session (`self.db.add(db_model)`), and flushed (`self.db.flush()`).
4. **Transaction Commit:** At the conclusion of the batch loop, `self.db.commit()` commits the transaction to MySQL storage.
5. **Rollback & Exception Safety:** If a database error occurs during `flush()` or `commit()`, `self.db.rollback()` executes, and the repository safely falls back to returning the record from the in-memory cache.

### Critical Distinction: HTTP 201 vs Storage Mode
Because the backend implements graceful degradation:
- `POST /api/v1/telemetry` returns `HTTP 201 Created` with `success: true` whether MySQL is connected or running in memory-fallback mode.
- A client cannot determine if MySQL persistence occurred from the POST response alone.
- To confirm durable persistence:
  - Query `GET /api/v1/health` and verify `"is_persistent": true` and `"storage_mode": "persistent_mysql"`.
  - Query `GET /api/v1/telemetry/history` and verify `"storage_mode": "persistent_mysql"`.
  - Query MySQL directly across a new database session after purging memory buffers.

---

## 3. Integration Tests Executed & Exact Results

A dedicated test suite was created in `tests/test_phase11a4_mysql_persistence.py` containing 5 focused tests:

| Test Name | Verified Contract / Requirement | Result |
|---|---|---|
| `test_actual_database_storage_mode` | Confirms `/api/v1/health` reports `status="healthy"`, `storage_mode="persistent_mysql"`, and `is_persistent=True` without credential leakage. | **PASSED** |
| `test_hardware_telemetry_mysql_ingestion_and_persistence` | Ingests a hardware batch payload (`farm_unit_id=3`, `species_id="oyster_mushroom"`, `is_simulated=false`) with realistic DHT11, soil, and MQ-135 readings. Queries MySQL directly to prove on-disk storage. Verifies DS18B20 omission. | **PASSED** |
| `test_hardware_telemetry_api_retrieval` | Ingests hardware telemetry and retrieves it via `GET /api/v1/telemetry/latest` and `GET /api/v1/telemetry/history`. Verifies `storage_mode="persistent_mysql"` in history response. | **PASSED** |
| `test_persistence_across_simulated_restart_and_fresh_session` | Ingests a hardware record, clears `_IN_MEMORY_TELEMETRY.clear()`, and proves that a fresh application client and direct SQLAlchemy DB session retrieve the record from MySQL. | **PASSED** |
| `test_mysql_idempotency_prevents_duplicate_rows` | Submits the exact same payload twice (simulating Wi-Fi retry) and proves MySQL does not insert a duplicate row. | **PASSED** |

### Focused Test Run Output
```powershell
py -3.14 -m pytest tests/test_phase11a4_mysql_persistence.py
```
```
collected 5 items
tests\test_phase11a4_mysql_persistence.py ..... [100%]
======================== 5 passed, 1 warning in 1.80s =========================
```

### Full Project Regression Suite
```powershell
py -3.14 -m pytest
```
```
collected 139 items
tests/test_ai_pipeline.py .......                                        [  5%]
tests/test_audit_reliability.py .......                                  [ 10%]
tests/test_dashboard.py .                                                [ 10%]
tests/test_domains.py .                                                  [ 11%]
tests/test_esp32_firmware_payload.py ................                    [ 23%]
tests/test_frontend.py .......                                           [ 28%]
tests/test_health.py .                                                   [ 28%]
tests/test_mysql_persistence_regression.py .....                         [ 32%]
tests/test_phase10_integration_theme.py .....                            [ 35%]
tests/test_phase11a4_mysql_persistence.py .....                          [ 39%]
tests/test_phase5_software_stabilization.py .......................      [ 56%]
tests/test_phase7_security_reliability.py ............                   [ 64%]
tests/test_phase8_dashboard_completion.py ...............                [ 75%]
tests/test_phase9_ml_validation.py ...........                           [ 83%]
tests/test_prediction_api.py ......                                      [ 87%]
tests/test_simulator.py ..                                               [ 89%]
tests/test_species.py ....                                               [ 92%]
tests/test_telemetry.py .....                                            [ 95%]
tests/test_telemetry_history.py .....                                    [ 99%]
tests/test_weather.py .                                                  [100%]
====================== 139 passed, 17 warnings in 6.22s =======================
```

---

## 4. Verification of Persistence Across Sessions

Persistence was verified through two independent mechanisms in `test_persistence_across_simulated_restart_and_fresh_session`:

1. **In-Memory Cache Elimination:**
   - `_IN_MEMORY_TELEMETRY.clear()` emptied the ring-buffer completely (`len(_IN_MEMORY_TELEMETRY) == 0`).
2. **Fresh Database Session Query:**
   - A new SQLAlchemy session was created via `get_session_factory()()`.
   - `TelemetryRepository(db=db_session).get_latest(farm_unit_id=3, species_id="oyster_mushroom")` retrieved the committed hardware record with exact value (`25.60 °C`) and verified flags (`source_type="hardware"`, `is_simulated=False`).
3. **Fresh Application Client Retrieval:**
   - A new `TestClient(app)` instance queried `/api/v1/telemetry/history`.
   - The record was returned with `storage_mode="persistent_mysql"`.

---

## 5. Sensor Ingestion & Scientific Integrity Verification

1. **Realistic Values Ingested:**
   - `indoor_temperature`: `23.40 °C`
   - `relative_humidity`: `86.50 %`
   - `substrate_moisture_index`: `68.20 index`
   - `air_quality_index`: `112.00 index`
2. **Physical Unit Compliance:**
   - Substrate moisture is recorded with unit `index`, correctly representing an uncalibrated relative reading rather than claiming calibrated volumetric moisture percentage.
   - MQ-135 is recorded with unit `index`, avoiding rejected `ppm` units.
3. **DS18B20 Omission Confirmed:**
   - Neither `water_temperature` nor `substrate_temperature` was present in the inserted hardware batch or in the database rows.
4. **Isolated Test Cleanup:**
   - The test fixture recorded the auto-increment primary keys created during the test run (`hardware_telemetry_fixture`).
   - During teardown, only those specific primary keys were deleted:
     `DELETE FROM telemetry_readings WHERE id IN :ids`
   - Pre-test and post-test row counts in `telemetry_readings` were verified at **256 rows**, ensuring zero project data loss and zero test residue.

---

## 6. Fixes Made and Files Changed

1. **Created [tests/test_phase11a4_mysql_persistence.py](file:///c:/Users/SOHAM/Desktop/EDI/tests/test_phase11a4_mysql_persistence.py):**
   - Implemented 5 automated integration tests validating live MySQL persistence, API retrieval, restart survival, and idempotency.
   - Encoded query parameters cleanly with `params={...}` in `TestClient` to prevent URL space-encoding issues on ISO timestamps.
   - Configured `limit=100` on history queries to account for chronological ascending ordering in `TelemetryRepository.get_history()`.
2. **Created [docs/phase11a4_mysql_persistence_report.md](file:///c:/Users/SOHAM/Desktop/EDI/docs/phase11a4_mysql_persistence_report.md):**
   - This comprehensive technical report.

---

## 7. Remaining Blockers & Local Verification Commands

### Current Status: ZERO Software Blockers
- The MySQL database is fully operational, seeded, and actively persisting hardware telemetry.
- The FastAPI backend correctly accepts hardware batches and serves them via history and latest endpoints.

### Commands for Manual Verification Without USB

1. **Start the FastAPI Backend:**
   ```powershell
   py -3.14 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```

2. **Verify Health & Storage Mode (PowerShell or Browser):**
   ```powershell
   Invoke-RestMethod -Uri "http://localhost:8000/api/v1/health" | Select-Object status, storage_mode, is_persistent
   ```
   *Expected Output: `status=healthy`, `storage_mode=persistent_mysql`, `is_persistent=True`.*

3. **Submit a Hardware Telemetry Batch via PowerShell:**
   ```powershell
   $payload = @{
       farm_unit_id = 3
       species_id = "oyster_mushroom"
       device_uuid = "esp32-node-mushroom-01"
       source_type = "hardware"
       is_simulated = $false
       readings = @(
           @{ parameter_id = "indoor_temperature"; numeric_value = 23.4; unit = "°C"; data_quality = "good" },
           @{ parameter_id = "relative_humidity"; numeric_value = 86.8; unit = "%"; data_quality = "good" },
           @{ parameter_id = "substrate_moisture_index"; numeric_value = 68.5; unit = "index"; data_quality = "good" },
           @{ parameter_id = "air_quality_index"; numeric_value = 115.0; unit = "index"; data_quality = "good" }
       )
   } | ConvertTo-Json -Depth 5

   Invoke-RestMethod -Uri "http://localhost:8000/api/v1/telemetry" -Method Post -Body $payload -ContentType "application/json"
   ```

4. **Verify Live Ingestion on Web Dashboard:**
   Open `http://localhost:8000/mushroom` in any browser:
   - Verify green `[Hardware]` badges on KPI cards.
   - Verify time-series chart plots solid hardware data points.
   - Verify storage badge displays `💾 MySQL History` / `💾 Persistent MySQL`.

*Phase 11A.4 completed successfully.*
