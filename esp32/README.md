# Agrisense AI — ESP32 Sensor Node Firmware

This directory contains the production-ready Arduino C++ firmware for the **ESP32 Dev Module**, designed to acquire physical sensor telemetry and ingest it into the Agrisense AI FastAPI backend.

---

## 1. Hardware Pinout & Wiring

| Sensor | Sensor Pin | ESP32 Pin | Channel / Type | Operating Voltage | Notes |
|---|---|---|---|---|---|
| **DHT11** | VCC | 3.3V or 5V | Power | 3.3V – 5V | Connect 10kΩ pull-up resistor between VCC and DATA if not using module board |
| **DHT11** | GND | GND | Ground | 0V | Common ground |
| **DHT11** | DATA | **GPIO 4** | Digital I/O | 3.3V logic | Reads air temperature (`indoor_temperature`) & relative humidity (`relative_humidity`) |
| **Soil Moisture** | VCC | 3.3V | Power | 3.3V | Powering with 3.3V keeps analog output within ESP32 ADC range |
| **Soil Moisture** | GND | GND | Ground | 0V | Common ground |
| **Soil Moisture** | AO | **GPIO 34** | ADC1_CH6 | 0 – 3.3V | Safe for concurrent Wi-Fi use |
| **MQ-135** | VCC | 5V (VIN) | Heater Power | 5V | Heating element requires 5V for sensitivity |
| **MQ-135** | GND | GND | Ground | 0V | Common ground |
| **MQ-135** | AO | **GPIO 35** | ADC1_CH7 | 0 – 3.3V | **Requires Voltage Divider!** (See Section 2 below) |
| **DS18B20** | DATA | **GPIO 18** | 1-Wire | 3.3V | **Kept unavailable / omitted** (Sensor not detected) |

---

## 2. MQ-135 Voltage Divider Circuit

The MQ-135 analog output can swing from `0V` up to `5V`. The ESP32 ADC inputs are strictly rated for a maximum of `3.3V`. Feeding 5V into GPIO 35 will damage the ESP32.

A simple 2-resistor voltage divider must be installed between the MQ-135 AO pin and ESP32 GPIO 35:

```
MQ-135 AO (0 - 5V) ───[ R1: 1.0 kΩ ]───┬───> ESP32 GPIO 35 (0 - 3.3V max)
                                       │
                                 [ R2: 2.0 kΩ ]
                                       │
                                      GND
```

### Formula
$$V_{\text{GPIO 35}} = V_{\text{AO}} \times \frac{R_2}{R_1 + R_2} = 5.0\,\text{V} \times \frac{2.0\,\text{k}\Omega}{1.0\,\text{k}\Omega + 2.0\,\text{k}\Omega} \approx 3.33\,\text{V}$$

*(Alternatively, use $R_1 = 10\,\text{k}\Omega$ and $R_2 = 20\,\text{k}\Omega$.)*

---

## 3. Required Arduino Libraries

In the Arduino IDE Library Manager (`Ctrl + Shift + I` or `Sketch -> Include Library -> Manage Libraries...`):

1. **DHT sensor library** by *Adafruit* (Version 1.4.6 or later)
2. **Adafruit Unified Sensor** by *Adafruit* (Dependency for DHT sensor library)

*Note: No external JSON library is needed. The firmware implements standards-compliant, lightweight RFC 8259 JSON serialization natively, ensuring zero dependency conflicts between ArduinoJson v6 and v7.*

---

## 4. Configuration Instructions

Open `esp32/esp32_firmware/config.h` in your editor or Arduino IDE:

1. **Wi-Fi Settings:**
   ```cpp
   #define WIFI_SSID       "YOUR_WIFI_SSID"
   #define WIFI_PASSWORD   "YOUR_WIFI_PASSWORD"
   ```
2. **Backend Server LAN IP:**
   ```cpp
   // Replace with your PC's local LAN IP (e.g., from 'ipconfig' in cmd/powershell)
   #define BACKEND_HOST    "192.168.1.100"
   #define BACKEND_PORT    8000
   ```
3. **Target Farm Asset:**
   ```cpp
   #define FARM_UNIT_ID    3
   #define SPECIES_ID      "oyster_mushroom"
   #define DEVICE_UUID     "esp32-node-mushroom-01"
   ```
4. **Soil Moisture Calibration:**
   Submerge sensor in water and record the ADC count (`SOIL_ADC_WATER_WET`). Dry the sensor in air and record the ADC count (`SOIL_ADC_AIR_DRY`). Update the constants in `config.h`:
   ```cpp
   #define SOIL_ADC_AIR_DRY    3200
   #define SOIL_ADC_WATER_WET  1300
   ```

---

## 5. Arduino IDE Flashing Guide

1. Connect the ESP32 Dev Module to your computer via micro-USB.
2. In Arduino IDE, navigate to `Tools -> Board -> esp32 -> ESP32 Dev Module`.
3. Set `Upload Speed` to `115200` or `921600`.
4. Select the corresponding serial `Port` (e.g. `COM3`, `COM4`).
5. Open `esp32/esp32_firmware/esp32_firmware.ino`.
6. Click **Upload** (`Ctrl + U`). If the upload hangs on `Connecting........_____`, press and hold the **BOOT** button on the ESP32 module until flashing begins.
7. Open Serial Monitor (`Ctrl + Shift + M`), set baud rate to **115200 baud**, and verify logs.

---

## 6. Scientific Guardrails & Contract Nuances

- **MQ-135 Air Quality:** In accordance with `backend/app/schemas/telemetry.py`, uncalibrated analog gas readings are transmitted as parameter `air_quality_index` with unit `index`. Submitting raw gas readings disguised as `ppm` is strictly rejected by the backend with HTTP 422.
- **Substrate Moisture:** Soil moisture is normalized to a 0–100 relative scale (`substrate_moisture_index`) with unit `index`. Raw ADC counts (e.g. 2800) are never represented as calibrated volumetric water content percentages.
- **DS18B20:** Because the probe is unavailable / not detected, it is strictly omitted from the `readings` array. No substitute or zero values are injected.
