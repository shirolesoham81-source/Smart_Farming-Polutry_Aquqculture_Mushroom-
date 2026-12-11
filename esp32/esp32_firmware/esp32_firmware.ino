/**
 * ==============================================================================
 * Agrisense AI - ESP32 Sensor Telemetry Node Firmware
 * File: esp32/esp32_firmware/esp32_firmware.ino
 * Target Hardware: ESP32 Dev Module (DOIT ESP32 DEVKIT V1 or equivalent)
 * ==============================================================================
 * Physical Sensors & Pins:
 * - DHT11 Data:                GPIO 4  (Air Temperature & Relative Humidity)
 * - Soil Moisture AO:          GPIO 34 (ADC1 Channel 6, Analog Raw ADC)
 * - MQ-135 AO (via Divider):   GPIO 35 (ADC1 Channel 7, Analog Raw ADC)
 * - DS18B20 1-Wire:            GPIO 18 (Kept unavailable / omitted)
 *
 * Backend Target:
 * - FastAPI Endpoint:          POST /api/v1/telemetry
 * - Payload Format:            Batch Telemetry JSON (RFC 8259 compliant)
 * ==============================================================================
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>
#include "config.h"

// Initialize DHT11 sensor object
DHT dht(DHT_PIN, DHT_TYPE);

// Execution timing & sequence tracking
unsigned long lastTelemetryTime = 0;
uint32_t telemetrySequence = 0;

/**
 * Connect to Wi-Fi with timeout and status feedback.
 */
void connectWiFi() {
    Serial.println();
    Serial.print(F("[WIFI] Connecting to SSID: "));
    Serial.println(WIFI_SSID);

    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

    unsigned long startAttemptTime = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - startAttemptTime < WIFI_CONNECT_TIMEOUT_MS) {
        delay(500);
        Serial.print(F("."));
    }
    Serial.println();

    if (WiFi.status() == WL_CONNECTED) {
        Serial.println(F("[WIFI] Successfully connected!"));
        Serial.print(F("[WIFI] ESP32 Local IP: "));
        Serial.println(WiFi.localIP());
        Serial.print(F("[WIFI] Signal Strength (RSSI): "));
        Serial.print(WiFi.RSSI());
        Serial.println(F(" dBm"));
    } else {
        Serial.println(F("[WIFI] Connection timed out. Will retry on next sampling cycle."));
    }
}

/**
 * Sample analog ADC with oversampling and noise averaging.
 * Uses ADC1 pins (GPIO 34, 35) which operate safely while Wi-Fi is transmitting.
 */
int readAveragedADC(uint8_t pin, int samples) {
    long sum = 0;
    for (int i = 0; i < samples; i++) {
        sum += analogRead(pin);
        delay(5);
    }
    return (int)(sum / samples);
}

void setup() {
    // 1. Initialize Serial Monitor
    Serial.begin(SERIAL_BAUD_RATE);
    delay(1000);

    Serial.println(F("=========================================================="));
    Serial.println(F(" Agrisense AI - ESP32 Multi-Domain Telemetry Node"));
    Serial.println(F(" Target: ESP32 Dev Module | Baud: 115200"));
    Serial.println(F("=========================================================="));

    // 2. Configure ADC parameters for 0 - 3.3V range
    // 11dB attenuation provides ~0 - 3.1V measurable range for 12-bit ADC (0-4095)
    analogSetAttenuation(ADC_11db);
    analogReadResolution(12);

    // 3. Initialize DHT11 Sensor
    Serial.print(F("[INIT] Initializing DHT11 on GPIO "));
    Serial.println(DHT_PIN);
    dht.begin();

    // 4. Document Analog Sensor Pins
    Serial.print(F("[INIT] Soil Moisture AO configured on GPIO "));
    Serial.println(SOIL_PIN);
    Serial.print(F("[INIT] MQ-135 Gas AO configured on GPIO "));
    Serial.println(MQ135_PIN);

    // 5. Document DS18B20 State (Kept unavailable)
    Serial.print(F("[INIT] DS18B20 configured on GPIO "));
    Serial.print(DS18B20_PIN);
    Serial.println(F(" (STATUS: UNAVAILABLE / NOT DETECTED - strictly omitted from telemetry)"));

    // 6. Connect to local Wi-Fi
    connectWiFi();

    Serial.println(F("[INIT] Setup complete. Entering main acquisition loop."));
    Serial.println(F("=========================================================="));
}

void loop() {
    unsigned long currentMillis = millis();

    // Trigger telemetry sampling every SAMPLING_INTERVAL_MS (approx 10 seconds)
    if (currentMillis - lastTelemetryTime >= SAMPLING_INTERVAL_MS || lastTelemetryTime == 0) {
        lastTelemetryTime = currentMillis;
        telemetrySequence++;

        Serial.println();
        Serial.print(F("--- [CYCLE #"));
        Serial.print(telemetrySequence);
        Serial.println(F("] Acquiring Physical Sensor Readings ---"));

        // ======================================================================
        // 1. Read DHT11 (Air Temperature & Relative Humidity)
        // ======================================================================
        float temperature = dht.readTemperature(); // Celsius
        float humidity = dht.readHumidity();       // Percentage

        bool hasTemp = !isnan(temperature);
        bool hasHumidity = !isnan(humidity);

        if (hasTemp) {
            Serial.print(F("  [DHT11] Air Temperature : "));
            Serial.print(temperature, 1);
            Serial.println(F(" °C"));
        } else {
            Serial.println(F("  [DHT11] Air Temperature : READ ERROR (NaN) - Skipping parameter"));
        }

        if (hasHumidity) {
            Serial.print(F("  [DHT11] Relative Humidity: "));
            Serial.print(humidity, 1);
            Serial.println(F(" %"));
        } else {
            Serial.println(F("  [DHT11] Relative Humidity: READ ERROR (NaN) - Skipping parameter"));
        }

        // ======================================================================
        // 2. Read Soil Moisture Sensor (Analog AO on GPIO 34)
        // ======================================================================
        int soilRawADC = readAveragedADC(SOIL_PIN, ADC_SAMPLES_COUNT);

        // Normalize raw ADC counts (0-4095) to an uncalibrated relative wetness index (0.0 to 100.0)
        // based on calibration constants in config.h (Dry Air vs Saturated Water)
        float rawSpan = (float)(SOIL_ADC_WATER_WET - SOIL_ADC_AIR_DRY);
        float soilMoistureIndex = 0.0f;
        if (abs(rawSpan) > 10.0f) {
            soilMoistureIndex = ((float)soilRawADC - (float)SOIL_ADC_AIR_DRY) / rawSpan * 100.0f;
        } else {
            // Fallback normalized 0-100 scale from 12-bit ADC
            soilMoistureIndex = (1.0f - ((float)soilRawADC / 4095.0f)) * 100.0f;
        }
        soilMoistureIndex = constrain(soilMoistureIndex, 0.0f, 100.0f);

        Serial.print(F("  [SOIL]  Raw ADC Count   : "));
        Serial.print(soilRawADC);
        Serial.print(F(" (12-bit 0-4095) -> Relative Moisture Index: "));
        Serial.print(soilMoistureIndex, 1);
        Serial.println(F(" [0-100 index]"));

        // ======================================================================
        // 3. Read MQ-135 Gas Sensor (Analog AO on GPIO 35 via Voltage Divider)
        // ======================================================================
        int mq135RawADC = readAveragedADC(MQ135_PIN, ADC_SAMPLES_COUNT);

        // Calculate approximate voltage seen at GPIO 35 (0 - 3.3V)
        float pinVoltage = (float)mq135RawADC * (3.3f / 4095.0f);

        // Scientific Guard: MQ-135 cannot claim ppm without laboratory gas chamber calibration.
        // Transmitted as "air_quality_index" with unit "index".
        float airQualityIndex = (float)mq135RawADC;

        Serial.print(F("  [MQ135] Raw ADC Count   : "));
        Serial.print(mq135RawADC);
        Serial.print(F(" | ADC Voltage: "));
        Serial.print(pinVoltage, 2);
        Serial.print(F(" V -> Air Quality Index: "));
        Serial.print(airQualityIndex, 1);
        Serial.println(F(" index"));

        // ======================================================================
        // 4. DS18B20 Status
        // ======================================================================
        // Strictly omitted while sensor is unavailable; never invent or inject 0.0 °C.
        Serial.println(F("  [DS18B] Status          : UNAVAILABLE / NOT DETECTED (Omitted from payload)"));

        // ======================================================================
        // 5. Build RFC 8259 Compliant Telemetry JSON Payload
        // ======================================================================
        String payloadJson = "{";
        payloadJson += "\"farm_unit_id\":" + String(FARM_UNIT_ID) + ",";
        payloadJson += "\"species_id\":\"" + String(SPECIES_ID) + "\",";
        payloadJson += "\"device_uuid\":\"" + String(DEVICE_UUID) + "\",";
        payloadJson += "\"source_type\":\"hardware\",";
        payloadJson += "\"is_simulated\":false,";
        payloadJson += "\"readings\":[";

        int readingsCount = 0;

        // Add DHT11 Temperature reading if valid
        if (hasTemp) {
            if (readingsCount > 0) payloadJson += ",";
            payloadJson += "{\"parameter_id\":\"indoor_temperature\",";
            payloadJson += "\"numeric_value\":" + String(temperature, 2) + ",";
            payloadJson += "\"unit\":\"°C\",";
            payloadJson += "\"data_quality\":\"good\"}";
            readingsCount++;
        }

        // Add DHT11 Humidity reading if valid
        if (hasHumidity) {
            if (readingsCount > 0) payloadJson += ",";
            payloadJson += "{\"parameter_id\":\"relative_humidity\",";
            payloadJson += "\"numeric_value\":" + String(humidity, 2) + ",";
            payloadJson += "\"unit\":\"%\",";
            payloadJson += "\"data_quality\":\"good\"}";
            readingsCount++;
        }

        // Add Soil Moisture reading (honestly labeled as substrate_moisture_index)
        {
            if (readingsCount > 0) payloadJson += ",";
            payloadJson += "{\"parameter_id\":\"" + String(SOIL_PARAM_ID) + "\",";
            payloadJson += "\"numeric_value\":" + String(soilMoistureIndex, 2) + ",";
            payloadJson += "\"unit\":\"" + String(SOIL_SEND_PERCENT ? "%" : SOIL_UNIT) + "\",";
            payloadJson += "\"data_quality\":\"good\"}";
            readingsCount++;
        }

        // Add MQ-135 Air Quality reading (strictly labeled as index, never ppm)
        {
            if (readingsCount > 0) payloadJson += ",";
            payloadJson += "{\"parameter_id\":\"" + String(MQ135_PARAM_ID) + "\",";
            payloadJson += "\"numeric_value\":" + String(airQualityIndex, 2) + ",";
            payloadJson += "\"unit\":\"" + String(MQ135_UNIT) + "\",";
            payloadJson += "\"data_quality\":\"good\"}";
            readingsCount++;
        }

        payloadJson += "]}";

        // If all sensors experienced errors, skip sending empty batch
        if (readingsCount == 0) {
            Serial.println(F("[WARN] All sensors reported errors; skipping transmission."));
            return;
        }

        // ======================================================================
        // 6. Transmit Telemetry Payload to FastAPI Backend
        // ======================================================================
        if (WiFi.status() != WL_CONNECTED) {
            Serial.println(F("[WIFI] Wi-Fi disconnected. Attempting reconnection..."));
            connectWiFi();
        }

        if (WiFi.status() == WL_CONNECTED) {
            HTTPClient http;
            String serverUrl = "http://" + String(BACKEND_HOST) + ":" + String(BACKEND_PORT) + String(BACKEND_PATH);

            Serial.print(F("[HTTP] Target URL: "));
            Serial.println(serverUrl);

            http.begin(serverUrl);
            http.setTimeout(HTTP_REQUEST_TIMEOUT_MS);
            http.addHeader("Content-Type", "application/json");

            // Attach optional Ingestion API Key header
            if (strlen(IOT_API_KEY) > 0) {
                http.addHeader("X-API-Key", IOT_API_KEY);
            }

            Serial.print(F("[HTTP] Transmitting "));
            Serial.print(readingsCount);
            Serial.println(F(" sensor parameters..."));

            int httpResponseCode = http.POST(payloadJson);

            if (httpResponseCode > 0) {
                Serial.print(F("[HTTP] Response Status Code: "));
                Serial.println(httpResponseCode);

                String responseBody = http.getString();
                if (httpResponseCode == 201) {
                    Serial.println(F("[HTTP] Telemetry successfully ingested into backend database!"));
                } else if (httpResponseCode == 401) {
                    Serial.println(F("[HTTP ERROR] 401 Unauthorized: Invalid or missing X-API-Key."));
                } else if (httpResponseCode == 422) {
                    Serial.print(F("[HTTP ERROR] 422 Unprocessable Entity: Payload failed Pydantic validation: "));
                    Serial.println(responseBody);
                } else {
                    Serial.print(F("[HTTP WARNING] Unexpected response: "));
                    Serial.println(responseBody);
                }
            } else {
                Serial.print(F("[HTTP ERROR] POST failed, error code: "));
                Serial.print(httpResponseCode);
                Serial.print(F(" ("));
                Serial.print(http.errorToString(httpResponseCode));
                Serial.println(F(")"));
                Serial.println(F("[HTTP NOTE] Verify server IP, port, and that Windows Firewall permits TCP 8000."));
            }

            http.end();
        } else {
            Serial.println(F("[WIFI ERROR] Cannot transmit telemetry: Wi-Fi not connected."));
        }
    }

    // Small yield to allow background ESP32 Wi-Fi stack tasks to run smoothly
    delay(20);
}
