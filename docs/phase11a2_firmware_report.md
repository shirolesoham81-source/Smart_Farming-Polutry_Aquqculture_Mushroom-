# Phase 11A.2 — ESP32 Sensor Firmware Implementation Report

**Project Path:** `C:\Users\SOHAM\Desktop\EDI`  
**System:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming  
**Date:** October 27, 2026  
**Status:** Firmware Implemented & Statically Verified (No physical upload performed)

---

## 1. Executive Summary

In Phase 11A.2, the Arduino C++ firmware for the **ESP32 Dev Module** was developed to interface with physical agricultural sensors and transmit structured telemetry to the Agrisense AI FastAPI backend.

### Key Deliverables Implemented
1. **Production Arduino C++ Firmware:** Located at `esp32/esp32_firmware/esp32_firmware.ino`.
2. **Dedicated Configuration Header:** Located at `esp32/esp32_firmware/config.h` with clearly marked placeholders for Wi-Fi credentials, LAN server IP, port, API keys, and calibration constants.
3. **Hardware Wiring & Setup Guide:** Located at `esp32/README.md`, including pinout tables and the MQ-135 voltage divider circuit.
4. **Contract Verification Test Suite:** Located at `tests/test_esp32_firmware_payload.py` with 6 dedicated test cases verifying full/partial batch payloads and rejection edge cases.

---

## 2. Hardware Pinouts & Sensor Configuration

| Sensor / Module | Physical Pin | Pin Role | ESP32 ADC Channel | Target Parameter ID | Unit | Physical Behavior |
|---|---|---|---|---|---|---|
| **DHT11 (Temp)** | GPIO 4 | Digital I/O | N/A | `indoor_temperature` | `°C` | Air temperature in Celsius |
| **DHT11 (RH)** | GPIO 4 | Digital I/O | N/A | `relative_humidity` | `%` | Relative humidity (0% to 100%) |
| **Soil Moisture** | GPIO 34 | Analog Input | **ADC1_CH6** | `substrate_moisture_index` | `index` | Raw ADC count (0–4095) normalized to uncalibrated relative 0–100 index |
| **MQ-135 Gas** | GPIO 35 | Analog Input | **ADC1_CH7** | `air_quality_index` | `index` | Raw ADC count through 5V $\to$ 3.3V resistive voltage divider |
| **DS18B20** | GPIO 18 | Digital 1-Wire | N/A | *(Omitted)* | N/A | **Kept unavailable / not detected; strictly omitted from telemetry** |

### ADC1 Pin Selection Rationale
On the ESP32 microcontroller, **ADC2** channels are shared with the Wi-Fi subsystem and cannot be sampled while Wi-Fi transmission is active. **GPIO 34 and GPIO 35** belong to **ADC1** (`ADC1_CHANNEL_6` and `ADC1_CHANNEL_7`), which operate reliably and concurrently with Wi-Fi operations.

### MQ-135 Voltage Divider Requirement
The MQ-135 gas sensor heater requires 5V power, and its analog output can reach up to 5V. ESP32 GPIO inputs cannot tolerate voltages above 3.3V. The firmware expects a resistive voltage divider between MQ-135 AO and GPIO 35:
- $R_1 = 1.0\,\text{k}\Omega$ (between AO and GPIO 35)
- $R_2 = 2.0\,\text{k}\Omega$ (between GPIO 35 and GND)
- Resulting maximum voltage: $5.0\,\text{V} \times \frac{2}{1+2} = 3.33\,\text{V}$ (within safe ADC tolerance).

---

## 3. In-Depth Contract Analysis & Scientific Guardrails

### A. Soil Moisture Sensor Contract Analysis
- **Contract Inspection:**
  - In `backend/app/schemas/telemetry.py`, `SingleParameterReading` requires `parameter_id: str`, `numeric_value: float`, and `unit: str`. The Pydantic validator allows any non-empty unit string.
  - In `backend/app/repositories/species_repository.py` and `simulation/telemetry_generator.py`, substrate moisture is defined as:
    `"substrate_moisture_index": {"base": 68.0, "unit": "%", "min": 55.0, "max": 75.0}`
  - In `frontend/mushroom.html` (Line 193):
    `"Substrate moisture is recorded explicitly as a relative substrate_moisture_index (0–100). Uncalibrated analog sensors are never represented as absolute volumetric water percentages."`
  - In `frontend/js/charts.js` (Line 580):
    `label: "Substrate Moisture [Relative Index 0-100]"` plotted on secondary Y-axis alongside 0–100% RH.
- **Contract Mismatch Identified:**
  - Raw 12-bit ADC readings range from 0 to 4095 counts.
  - Sending raw ADC counts (e.g. 2800) with `unit="%"` would be scientifically dishonest (soil cannot have 2800% water content) and would distort the frontend Chart.js secondary axis (stretching the scale to 3000 and compressing the 0–100% humidity curve).
- **Firmware Solution:**
  1. The firmware samples GPIO 34 across 10 readings (`readAveragedADC`) for noise mitigation.
  2. It maps the reading between configurable calibration bounds (`SOIL_ADC_AIR_DRY = 3200` and `SOIL_ADC_WATER_WET = 1300`) to an uncalibrated relative wetness scale constrained between `0.0` and `100.0`.
  3. By default, it assigns `parameter_id="substrate_moisture_index"` and `unit="index"`, providing an honest, transparent representation that conforms cleanly to both the Pydantic schema and frontend chart axes.
  4. A boolean toggle (`SOIL_SEND_PERCENT` in `config.h`) is provided should the operator strictly require unit `"%"` for legacy alignment.

### B. MQ-135 Gas Sensor Contract Rule
- In `backend/app/schemas/telemetry.py` (Lines 157–175) and `backend/app/services/telemetry_service.py` (Line 51), the backend explicitly rejects any submission where parameter ID contains `"mq135"` and unit contains `"ppm"`:
  ```python
  if ("mq135" in pid or "mq-135" in pid) and "ppm" in u:
      raise ValueError(
          "Uncalibrated MQ-135 raw readings cannot be submitted as ppm. "
          "Report as parameter_id='air_quality_index' or 'mq135_raw' with unit='index' or 'raw'."
      )
  ```
- **Firmware Solution:**
  - Parameter ID: `"air_quality_index"`
  - Unit: `"index"`
  - Numeric Value: Raw ADC counts (0–4095), cleanly avoiding rejection while preserving raw signal fidelity for subsequent calibration.

### C. Unavailable DS18B20 Sensor Handling
- The DS18B20 probe is currently not detected on GPIO 18.
- To prevent data corruption:
  - The firmware defines `#define DS18B20_ENABLED false`.
  - When disabled, **no reading** for DS18B20 is appended to the `readings` array.
  - No substitute values (such as `0.0 °C`) are ever injected.
  - The FastAPI backend accepts partial batch payloads cleanly, and the frontend dashboard displays `"AWAITING"` without error.

---

## 4. Telemetry JSON Payload Format

### HTTP Target
- **Method:** `POST`
- **URL:** `http://<BACKEND_HOST>:8000/api/v1/telemetry`
- **Headers:**
  ```http
  Content-Type: application/json
  X-API-Key: <IOT_API_KEY>
  ```

### Full Batch Telemetry Payload (Example Output)
```json
{
  "farm_unit_id": 3,
  "species_id": "oyster_mushroom",
  "device_uuid": "esp32-node-mushroom-01",
  "source_type": "hardware",
  "is_simulated": false,
  "readings": [
    {
      "parameter_id": "indoor_temperature",
      "numeric_value": 23.40,
      "unit": "°C",
      "data_quality": "good"
    },
    {
      "parameter_id": "relative_humidity",
      "numeric_value": 87.20,
      "unit": "%",
      "data_quality": "good"
    },
    {
      "parameter_id": "substrate_moisture_index",
      "numeric_value": 68.50,
      "unit": "index",
      "data_quality": "good"
    },
    {
      "parameter_id": "air_quality_index",
      "numeric_value": 115.00,
      "unit": "index",
      "data_quality": "good"
    }
  ]
}
```

### Partial Batch Payload (When DHT11 Returns `NaN`)
If the DHT11 sensor experiences intermittent communication or is unplugged, `isnan()` detection triggers and DHT readings are skipped:
```json
{
  "farm_unit_id": 3,
  "species_id": "oyster_mushroom",
  "device_uuid": "esp32-node-mushroom-01",
  "source_type": "hardware",
  "is_simulated": false,
  "readings": [
    {
      "parameter_id": "substrate_moisture_index",
      "numeric_value": 68.50,
      "unit": "index",
      "data_quality": "good"
    },
    {
      "parameter_id": "air_quality_index",
      "numeric_value": 115.00,
      "unit": "index",
      "data_quality": "good"
    }
  ]
}
```

---

## 5. Firmware Architecture & Fault Tolerance

1. **Non-Blocking Execution:** Uses `millis()` comparison against `SAMPLING_INTERVAL_MS` (10,000 ms) rather than `delay()`, allowing continuous Wi-Fi stack servicing.
2. **Wi-Fi Auto-Recovery:** In `loop()`, before attempting HTTP transmission, `WiFi.status()` is evaluated; if dropped, `connectWiFi()` attempts re-association automatically.
3. **HTTP Resource Deallocation:** `http.end()` is guaranteed to execute in every transmission cycle, preventing memory leaks and socket starvation in the ESP32 LWIP stack.
4. **Native JSON Serialization:** Implemented without external dynamic memory allocators (such as ArduinoJson heap allocation), ensuring zero dependency conflicts and predictable stack usage.
5. **Serial Telemetry Monitoring:** Configured at 115,200 baud with human-readable cycle numbers, raw ADC readings, voltage equivalents, and HTTP status codes.

---

## 6. Required Arduino Libraries

The firmware relies on standard ESP32 core libraries and one widely used sensor library:
1. **WiFi** (Built into ESP32 Arduino Core)
2. **HTTPClient** (Built into ESP32 Arduino Core)
3. **DHT sensor library** by *Adafruit* (Version $\ge$ 1.4.6)
4. **Adafruit Unified Sensor** by *Adafruit* (Underlying dependency for DHT)

---

## 7. Verification & Testing Results

A dedicated test suite was executed to validate the payload schema:
```powershell
py -3.14 -m pytest tests/test_esp32_firmware_payload.py
```
- `test_esp32_firmware_full_batch_payload`: **PASSED** (HTTP 201, 4 parameters ingested)
- `test_esp32_firmware_partial_batch_on_dht11_failure`: **PASSED** (HTTP 201, 2 parameters ingested)
- `test_esp32_firmware_poultry_shed_payload`: **PASSED** (HTTP 201, Poultry Unit #2 ingested)
- `test_esp32_firmware_soil_moisture_unit_compatibility`: **PASSED** (Both `index` and `%` validated)
- `test_esp32_firmware_mq135_ppm_rejection`: **PASSED** (HTTP 422 rejected on disallowed `ppm`)
- `test_esp32_firmware_omits_ds18b20_without_error`: **PASSED** (DS18B20 omission validated)

---

## 8. Exact Files Created

| File Path | Description |
|---|---|
| `esp32/esp32_firmware/config.h` | Configuration header containing placeholders for network credentials, pinouts, and calibration constants. |
| `esp32/esp32_firmware/esp32_firmware.ino` | Main Arduino C++ firmware sketch for ESP32 sensor acquisition, JSON serialization, and HTTP ingestion. |
| `esp32/README.md` | Hardware wiring diagram, pinout table, voltage divider schematic, and Arduino IDE flashing guide. |
| `tests/test_esp32_firmware_payload.py` | Pytest test suite validating ESP32 batch payload compatibility with the FastAPI backend. |
| `docs/phase11a2_firmware_report.md` | This technical implementation report. |

*Phase 11A.2 completed. Firmware is ready for manual flashing via Arduino IDE.*
