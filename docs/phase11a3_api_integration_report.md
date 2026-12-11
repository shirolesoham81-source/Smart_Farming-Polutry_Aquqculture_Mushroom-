# Phase 11A.3 — Wi-Fi and Backend API Integration Report

**Project Path:** `C:\Users\SOHAM\Desktop\EDI`  
**System:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming  
**Date:** October 27, 2026  
**Status:** Verification & Integration Complete (No USB required / Static & Automated Contract Testing)

---

## 1. Executive Summary

Phase 11A.3 verifies and completes the software-side integration contract between the ESP32 sensor firmware and the existing FastAPI telemetry ingestion service. Without requiring physical USB flashing, all network endpoints, HTTP headers, authentication pathways, Pydantic data models, database constraints, and error recovery behaviors were verified and tested against the live backend code.

### Key Verification Highlights
1. **Endpoint & Method:** The firmware correctly targets `POST /api/v1/telemetry`.
2. **Authentication Flow:** Ingestion authentication via `X-API-Key` was thoroughly validated. In development mode (`REQUIRE_INGEST_AUTH=False`), the header is optional; if provided, it is strictly validated against `IOT_INGEST_API_KEY`. In production mode, it is mandatory.
3. **Database Constraints & Seed Alignment:** Firmware constants align with `database/schema.sql` (Farm Unit 3: Oyster Mushroom, Farm Unit 2: Broiler Chicken).
4. **Sensor Scientific Guardrails:**
   - DHT11 `NaN` readings are safely omitted, allowing partial batches to ingest without device or server crashes.
   - DS18B20 remains disabled and omitted; no fabricated zeros or placeholder temperatures are transmitted.
   - Soil moisture is transmitted as an uncalibrated relative `substrate_moisture_index` (`0–100`) with unit `index`, preventing raw ADC counts from being falsely labeled as volumetric percentages.
   - MQ-135 is transmitted as `air_quality_index` with unit `index`. Submissions claiming `ppm` without calibration are strictly rejected with HTTP 422.
5. **Host Binding & LAN IP:** Verified backend binds to `0.0.0.0:8000`. The host PC's Wi-Fi IPv4 address (`10.214.198.126`) was identified and configured in `config.h`. Windows Firewall inbound rule requirements are documented.
6. **Automated Test Suite:** 16 automated integration tests were executed in `tests/test_esp32_firmware_payload.py`. Full project regression testing passed with **134 passing tests**.

---

## 2. API Contract & Header Verification

### Ingestion Route Specification
- **HTTP Method:** `POST`
- **Route:** `/api/v1/telemetry`
- **Full URL on LAN:** `http://10.214.198.126:8000/api/v1/telemetry`
- **Content-Type:** `application/json`

### Authentication (`X-API-Key`) Logic
In `backend/app/api/v1/endpoints/telemetry.py` (lines 35–47):
```python
if x_api_key is not None:
    if x_api_key.strip() != settings.IOT_INGEST_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: Invalid IoT Ingestion API Key."
        )
elif settings.REQUIRE_INGEST_AUTH or (settings.APP_ENV == "production" and not payload.is_simulated):
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unauthorized: Missing X-API-Key header for telemetry ingestion."
    )
```

#### Contract Rules:
1. **When `X-API-Key` is Present:** The server strictly validates it against `IOT_INGEST_API_KEY` configured in `.env`. An invalid key returns `HTTP 401 Unauthorized`.
2. **When `X-API-Key` is Absent (`None`):**
   - If `REQUIRE_INGEST_AUTH=False` and `APP_ENV=development` (default local dev settings), the request succeeds.
   - If `REQUIRE_INGEST_AUTH=True` or `APP_ENV=production` (for non-simulated hardware), omitting the header returns `HTTP 401 Unauthorized`.
3. **Firmware Implementation:**
   - In `esp32/esp32_firmware/config.h`: `#define IOT_API_KEY "agro-iot-secret-ingest-key-replace-in-production"` matches the backend default key.
   - In `esp32_firmware.ino`: `if (strlen(IOT_API_KEY) > 0) http.addHeader("X-API-Key", IOT_API_KEY);` ensures the header is attached when configured, or omitted if the operator clears it to `""` in local development.

---

## 3. Database Constraints & Seed Integrity

The firmware payloads were verified against the foreign key constraints in `database/schema.sql` and `backend/app/repositories/species_repository.py`:

| Telemetry Attribute | Firmware Value (Unit 3) | Backend Constraint | Validation Status |
|---|---|---|---|
| `farm_unit_id` | `3` | Foreign Key $\to$ `farm_units.id` (`Solan Climate Grow Room 1`) | **Verified** |
| `species_id` | `"oyster_mushroom"` | Foreign Key $\to$ `species.id` (Mushroom domain) | **Verified** |
| `device_uuid` | `"esp32-node-mushroom-01"` | Matches `sensor_devices.device_uuid` | **Verified** |
| `source_type` | `"hardware"` | Must be one of `['hardware', 'simulation', 'dataset_import', 'manual']` | **Verified** |
| `is_simulated` | `false` | Boolean flag (triggers green `[Hardware]` badge) | **Verified** |
| `indoor_temperature` | Float, unit `"°C"` | Supported in `oyster_mushroom` parameter list | **Verified** |
| `relative_humidity` | Float, unit `"%"` | Supported; bounded between $0.0\%$ and $100.0\%$ | **Verified** |
| `substrate_moisture_index` | Float, unit `"index"` | Supported in mushroom catalogue and charts | **Verified** |
| `air_quality_index` | Float, unit `"index"` | Supported in mushroom catalogue and charts | **Verified** |

---

## 4. Sensor Ingestion & Scientific Guardrails

### 1. DHT11 Failure Handling (NaN Check)
- When a DHT11 read fails due to timing or wiring disconnects, `dht.readTemperature()` or `dht.readHumidity()` returns `NaN`.
- In `esp32_firmware.ino`, `isnan()` is evaluated before appending to the JSON payload.
- Failed parameters are skipped while valid parameters continue to transmit.
- In `backend/app/schemas/telemetry.py`, `SingleParameterReading` rejects `NaN` with HTTP 422 (`"numeric_value must be a finite number"`). Omission at the firmware level prevents validation crashes.

### 2. DS18B20 Omission
- The DS18B20 probe is currently unavailable / not detected on GPIO 18.
- The firmware sets `#define DS18B20_ENABLED false` and strictly omits any temperature reading for this sensor.
- The backend and frontend handle missing parameters cleanly, displaying `"AWAITING"` on the dashboard rather than misleading zeros.

### 3. Soil Moisture Mapping (`substrate_moisture_index`)
- ESP32 ADC reads raw counts ($0–4095$) on GPIO 34 (ADC1_CH6).
- The firmware computes an uncalibrated relative index:
  $$\text{Index} = \text{constrain}\left(\frac{\text{RawADC} - \text{DryADC}}{\text{WetADC} - \text{DryADC}} \times 100.0,\, 0.0,\, 100.0\right)$$
- Parameter ID: `substrate_moisture_index`
- Unit: `index` (never falsely labeled as volumetric moisture percentage)
- Matches `frontend/js/charts.js` Line 580 (`Substrate Moisture [Relative Index 0-100]`).

### 4. MQ-135 Gas Sensor (`air_quality_index`)
- ESP32 ADC reads analog voltage on GPIO 35 (ADC1_CH7) through the voltage divider.
- Parameter ID: `air_quality_index`
- Unit: `index`
- Any submission using parameter `mq135` and unit `ppm` is rejected with `HTTP 422 Unprocessable Entity` per backend schema rules.

---

## 5. Network Interface & Windows Firewall Considerations

### Host Interface Binding
In `backend/app/core/config.py` and `backend/main.py`:
- `API_HOST="0.0.0.0"`
- `API_PORT=8000`
- Binding to `0.0.0.0` ensures the server listens on all network interfaces, including loopback (`127.0.0.1`) and local LAN (`10.214.198.126`).

### Detected Host LAN IP
Running `ipconfig` confirms the active workstation Wi-Fi IPv4 address:
```
Wireless LAN adapter Wi-Fi:
   IPv4 Address. . . . . . . . . . . : 10.214.198.126
   Subnet Mask . . . . . . . . . . . : 255.255.255.0
   Default Gateway . . . . . . . . . : 10.214.198.27
```
`esp32/esp32_firmware/config.h` was updated to reflect `10.214.198.126`.

### Windows Firewall Configuration (Do Not Disable Firewall)
Windows Defender Firewall blocks incoming TCP traffic on port 8000 by default. To permit the ESP32 to communicate with the PC without disabling the firewall, execute the following command in PowerShell as Administrator:

```powershell
New-NetFirewallRule -DisplayName "FastAPI Agrisense IoT (Port 8000)" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow
```

To remove the rule after testing:
```powershell
Remove-NetFirewallRule -DisplayName "FastAPI Agrisense IoT (Port 8000)"
```

---

## 6. Automated Integration Tests & Test Results

The test suite in `tests/test_esp32_firmware_payload.py` was expanded to 16 automated tests covering:
- Full batch telemetry ingestion (Mushroom Unit 3)
- Poultry shed telemetry ingestion (Broiler Unit 2)
- Single parameter telemetry ingestion
- Partial batch on DHT11 NaN failures
- DS18B20 omission verification
- Soil moisture unit compatibility (`index` and `%`)
- MQ-135 `ppm` rejection (HTTP 422)
- Relative humidity physical boundary enforcement (HTTP 422 on $<0\%$ or $>100\%$)
- Empty unit and empty batch rejection (HTTP 422)
- Valid `X-API-Key` ingestion
- Invalid `X-API-Key` rejection (HTTP 401)
- Missing `X-API-Key` rejection when `REQUIRE_INGEST_AUTH=True` (HTTP 401)
- Database disconnection resilience (graceful in-memory ring-buffer fallback)
- Database operational exception recovery (automatic rollback and response delivery)

### Test Execution Commands
```powershell
# Run the ESP32 integration test suite
py -3.14 -m pytest tests/test_esp32_firmware_payload.py

# Run the full project test suite
py -3.14 -m pytest
```

### Actual Test Results
```
tests/test_esp32_firmware_payload.py ................ [100%]
16 passed in 1.87s

====================== 134 passed, 17 warnings in 5.90s =======================
```
All **134 automated tests** passed with zero regressions.

---

## 7. Next Steps: Local End-to-End Testing (Without USB)

To verify the backend and frontend data flow locally before hardware is connected via USB:

### Step 1: Start the Backend Server
```powershell
py -3.14 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 2: Verify Network Health
In a web browser, navigate to:
- `http://localhost:8000/api/v1/health`
- Or from a phone/laptop on the same Wi-Fi: `http://10.214.198.126:8000/api/v1/health`

### Step 3: Simulate ESP32 Telemetry Ingestion (PowerShell)
Simulate the exact payload transmitted by the ESP32 firmware:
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

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/telemetry" -Method Post -Body $payload -ContentType "application/json" -Headers @{"X-API-Key" = "agro-iot-secret-ingest-key-replace-in-production"}
```

### Step 4: Verify Dashboard Presentation
Open `http://localhost:8000/mushroom` in your browser:
- KPI cards for Air Temperature, Humidity, Substrate Moisture, and Air Quality will show live numbers with green `[Hardware]` badges.
- Freshness timestamp updates to `"Latest: Just now"`.
- Time-series chart displays the newly ingested points with solid lines indicating authentic hardware telemetry.

---

## 8. Remaining Limitations

1. **Hardware Calibration:** The soil moisture index formula in `config.h` uses default ADC dry/wet thresholds (`3200` / `1300`). Physical calibration in air and water must be performed once the device is flashed.
2. **Dynamic IP Changes:** If the workstation router reassigns the PC's Wi-Fi IP address via DHCP, `BACKEND_HOST` in `config.h` must be updated to match the new `ipconfig` output, or a DHCP static lease should be configured.
3. **Physical Hardware Flashing:** Requires physical USB connection to the ESP32 module to upload `esp32/esp32_firmware/esp32_firmware.ino` using the Arduino IDE.

*Phase 11A.3 completed. The backend and firmware contract is verified, tested, and ready for deployment.*
