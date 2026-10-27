/**
 * ==============================================================================
 * Agrisense AI - ESP32 Sensor Node Configuration
 * File: esp32/esp32_firmware/config.h
 * Target: ESP32 Dev Module
 * ==============================================================================
 * IMPORTANT: Replace the placeholders below with your network credentials
 * and server details before uploading to the ESP32.
 * DO NOT commit production passwords or sensitive API keys to source control.
 * ==============================================================================
 */

#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>

// ==============================================================================
// 1. Wi-Fi & Network Configuration (PLACEHOLDERS)
// ==============================================================================
// Replace with your local Wi-Fi SSID and Password
#define WIFI_SSID       "YOUR_WIFI_SSID"
#define WIFI_PASSWORD   "YOUR_WIFI_PASSWORD"

// Backend FastAPI server address (Must be your PC's local LAN IPv4 address, NOT 127.0.0.1)
// Detected host workstation Wi-Fi IPv4: 10.214.198.126 (Verify via: ipconfig)
#define BACKEND_HOST    "10.214.198.126"
#define BACKEND_PORT    8000
#define BACKEND_PATH    "/api/v1/telemetry"

// Ingestion API Key: Must match IOT_INGEST_API_KEY in backend .env if provided.
// In development mode (REQUIRE_INGEST_AUTH=False), this matches the default key.
// If set to empty string (""), the firmware omits the X-API-Key header.
#define IOT_API_KEY     "agro-iot-secret-ingest-key-replace-in-production"

// ==============================================================================
// 2. Hardware Pin Assignments (ESP32 Dev Module)
// ==============================================================================
// DHT11 Air Temperature & Relative Humidity (DATA line)
#define DHT_PIN         4
#define DHT_TYPE        DHT11

// Soil Moisture Sensor Analog Output (AO)
// Connected to GPIO 34 (ESP32 ADC1 Channel 6 - Safe for concurrent Wi-Fi use)
#define SOIL_PIN        34

// MQ-135 Gas Sensor Analog Output (AO) via Voltage Divider
// Connected to GPIO 35 (ESP32 ADC1 Channel 7 - Safe for concurrent Wi-Fi use)
// NOTE: MQ-135 requires a 5V -> 3.3V resistive voltage divider to protect GPIO 35!
#define MQ135_PIN       35

// DS18B20 1-Wire Temperature Sensor (DATA line)
// Currently not detected / unavailable; kept disabled per requirements
#define DS18B20_PIN     18
#define DS18B20_ENABLED false

// ==============================================================================
// 3. Farm Asset & Species Telemetry Association
// ==============================================================================
// Seed farm unit choices provisioned in database/schema.sql:
// Unit 1: Aquaculture Pond (Rohu)  - id: 1, species_id: "rohu", device_uuid: "esp32-node-aqua-01"
// Unit 2: Poultry Shed (Broiler)   - id: 2, species_id: "broiler_chicken", device_uuid: "esp32-node-poultry-01"
// Unit 3: Mushroom Room (Oyster)   - id: 3, species_id: "oyster_mushroom", device_uuid: "esp32-node-mushroom-01"
//
// Default target: Unit 3 (Mushroom) where DHT11, Soil Moisture, and Air Quality are directly applicable.
#define FARM_UNIT_ID    3
#define SPECIES_ID      "oyster_mushroom"
#define DEVICE_UUID     "esp32-node-mushroom-01"

// ==============================================================================
// 4. Timing & Sampling Configuration
// ==============================================================================
#define SERIAL_BAUD_RATE            115200
#define SAMPLING_INTERVAL_MS        10000     // 10 seconds between telemetry posts
#define WIFI_CONNECT_TIMEOUT_MS     20000     // 20 seconds connection timeout
#define HTTP_REQUEST_TIMEOUT_MS     8000      // 8 seconds HTTP timeout
#define ADC_SAMPLES_COUNT           10        // Number of analog samples for noise averaging

// ==============================================================================
// 5. Sensor Normalization & Scientific Guardrails
// ==============================================================================
// Soil Moisture Sensor:
// Raw 12-bit ADC reads 0 to 4095. For capacitive/resistive sensors:
// - Air (Completely Dry): ~3200 ADC counts
// - Water (Fully Saturated): ~1300 ADC counts
// (Adjust these two calibration constants based on your physical sensor readings)
#define SOIL_ADC_AIR_DRY            3200
#define SOIL_ADC_WATER_WET          1300

// Parameter ID and Unit for Soil Moisture:
// Parameter: "substrate_moisture_index"
// Unit: "index" (Honest relative scale 0-100 without claiming calibrated volumetric water %)
// Set SOIL_SEND_PERCENT to true ONLY if you strictly need unit "%" for simulator compatibility.
#define SOIL_PARAM_ID               "substrate_moisture_index"
#define SOIL_UNIT                   "index"
#define SOIL_SEND_PERCENT           false

// MQ-135 Gas Sensor:
// Backend schema strictly forbids uncalibrated MQ-135 submissions with unit "ppm".
// Must be reported as "air_quality_index" with unit "index".
#define MQ135_PARAM_ID              "air_quality_index"
#define MQ135_UNIT                  "index"

#endif // CONFIG_H
