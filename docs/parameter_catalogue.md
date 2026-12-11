# Comprehensive Monitoring Parameter Catalogue

**Project Title:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming  
**Document Type:** Parameter Inventory, Hardware Capability Mapping & Sensor Specifications  
**Version:** 1.0.0 (Phase 1 Baseline)  
**Author:** Senior Full-Stack Developer, IoT Systems Architect & AI/ML Engineer  

---

## 1. Executive Summary & Parameter Classification Framework

The system defines an extensive parameter registry covering four operational dimensions: **Aquaculture**, **Poultry**, **Mushroom Farming**, and **Weather Intelligence**.

To maintain engineering integrity, every parameter is evaluated against real physical sensor capabilities and assigned one of **six mandatory classifications**:
1. **[HARDWARE]** Measurable with currently available hardware.
2. **[WEATHER-API]** Obtainable through an external weather API.
3. **[DATASET]** Obtainable from an existing observational dataset.
4. **[ADDITIONAL-HW]** Requiring additional hardware sensors.
5. **[MANUAL-ENTRY]** Requiring manual farm operator entry.
6. **[UNAVAILABLE]** Not currently available.

---

## 2. Hardware Inventory & Real-World Sensor Capabilities

The project development rig comprises the following five hardware components:

```
+--------------------------------------------------------------------------------------------------------------------+
|                                         PHYSICAL HARDWARE INVENTORY & BOUNDARIES                                   |
+---------------------+-------------------+-------------------------------+------------------------------------------+
| Component           | Interface / Type  | Verified Operational Envelope | Technical Constraints & Calibration Rules|
+---------------------+-------------------+-------------------------------+------------------------------------------+
| ESP32 DevKit V1     | Dual-core MCU     | 240 MHz, 520 KB SRAM, Wi-Fi   | ADC non-linearity between 0–0.15V and    |
|                     |                   | 802.11 b/g/n, 12-bit ADC      | 2.6–3.3V; requires lookup calibration.   |
| DHT11               | Single-bus 1-wire | Temp: 0 to 50°C (±2.0°C)      | **INADEQUATE FOR MUSHROOM FRUITING**:    |
|                     | digital sensor    | RH: 20 to 80% (±5.0% RH)      | cannot measure RH >80% accurately.       |
|                     |                   | Response time: 6–10 seconds   | Fails in freezing winter poultry sheds.  |
| DS18B20 Probe       | Dallas 1-Wire     | Temp: -55 to +125°C (±0.5°C)  | Reserved for Aquaculture water temperature;   |
| (GPIO 18)           | Stainless steel   | Resolution: 9 to 12 bits      | not used in Mushroom monitoring.         |
| Substrate Moisture  | Analog 2-prong fork| Raw voltage output (0–3.3V)   | **REQUIRES CALIBRATION**: Output is raw  |
| Probe (GPIO 34)     | Resistive/Capacitive| Output: 0 to 4095 digital count| conductance. Varies with substrate salts.|
| MQ-135 Air Quality  | Metal Oxide Semi- | Analog gas resistance ratio   | **CANNOT OUTPUT TRUE PPM OR OFFICIAL AQI**:|
| Sensor (GPIO 35)    | conductor (SnO2)  | Sensitive to NH3, NOx, VOCs   | Reports prototype relative index only.   |
| Substrate NPK Probe | RS485 / Modbus    | N, P, K (0–1999 mg/kg typical)| **PENDING HARDWARE**: Pinout, baud rate, |
| (Pending)           | (External Bridge) | Extractable nutrient proxy    | slave/register IDs & calibration needed. |
+---------------------+-------------------+-------------------------------+------------------------------------------+
```

---

## 3. Comprehensive Domain Parameter Catalogue

### Domain 1: Aquaculture Parameters

| Parameter Name | Standard Unit | Measurement Method | Primary Source / Sensor | Classification | Applicability | Limitations & Technical Constraints |
|---|---|---|---|---|---|---|
| **Water Temperature** | °C | Electrical resistance (1-wire) | DS18B20 waterproof probe | **[HARDWARE]** | All 4 Fish Species | Cable length requires pull-up resistor (4.7kΩ); probe must be shielded from algae fouling. |
| **Air Temperature** | °C | Resistive temperature detector | DHT11 / Weather API | **[HARDWARE]** | Ambient Farm Pond | Limited to 0–50°C; ambient microclimate only. |
| **Dissolved Oxygen (DO)**| mg/L | Galvanic / Optical luminescence | Handheld meter / Dataset / Sim | **[DATASET]** | All 4 Fish Species | **No physical DO sensor present in rig**. Sourced from FWI India & Zenodo 2153 datasets. |
| **pH (Potential Hydrogen)**| pH units (0–14)| Glass electrochemical probe | Dataset / Sim / Manual probe | **[DATASET]** | All 4 Fish Species | **No physical pH sensor present in rig**. Sourced from FWI India & WQD datasets. |
| **Turbidity** | NTU / Secchi cm | Optical nephelometry (90° IR) | Dataset / Secchi disk | **[DATASET]** | All 4 Fish Species | Requires additional optical turbidimeter or Secchi disk manual observation. |
| **Electrical Conductivity**| µS/cm | Dual-electrode cell constant | Dataset (Zenodo 2153) | **[DATASET]** | Tilapia, Carp | High conductivity in saline aquaculture; freshwater typically 200–800 µS/cm. |
| **Total Dissolved Solids** | mg/L | Derived from EC ($0.65 \times EC$) | Dataset (Zenodo 2153) | **[DATASET]** | Tilapia, Carp | Empirical mathematical proxy. |
| **Oxidation-Reduction Potential**| mV | Platinum redox electrode | Dataset (Zenodo 2153) | **[DATASET]** | Commercial Ponds | Reflects aerobic/anaerobic pond bottom status (-200 to +400 mV). |
| **Ammonia ($NH_3/NH_4^+$)** | mg/L | Spectrophotometer / Phenate | FWI India Dataset / Manual Kit | **[DATASET]** | All 4 Fish Species | Field chemical titration test kits; unionized toxic fraction depends on pH and temp. |
| **Nitrite ($NO_2^-$)** | mg/L | Colorimetric diazonium salt | FWI India Dataset / Manual Kit | **[DATASET]** | All 4 Fish Species | Periodic chemical kit testing. |
| **Alkalinity / Hardness** | mg/L as $CaCO_3$| Acid titration / EDTA | WQD & FWI India Datasets | **[DATASET]** | Carps, Tilapia | Buffer capacity; manual titration. |
| **Water Level / Pond Depth**| Meters | Hydrostatic pressure / Float | Ultrasonic / Manual staff gauge | **[ADDITIONAL-HW]**| Ponds / Tanks | Requires ultrasonic sensor (JSN-SR04T) or manual depth pole. |
| **Stocking Density** | Fish / acre or / m³| Numeric enumeration | Farmer manual log | **[MANUAL-ENTRY]** | All 4 Fish Species | Ingested via farm onboarding dashboard. |
| **Fish Age / Stage** | Days / Months | Cohort tracking | Farmer manual log | **[MANUAL-ENTRY]** | All 4 Fish Species | Managed via farm lifecycle events. |
| **Daily Feed Consumption** | kg/day | Gravimetric scale | Farmer manual log | **[MANUAL-ENTRY]** | All 4 Fish Species | Critical input for feed conversion ratio (FCR). |
| **Mortality Count** | Heads / day | Visual count & recovery | Farmer manual log | **[MANUAL-ENTRY]** | All 4 Fish Species | Mandatory welfare tracking indicator. |
| **Biochemical Oxygen Demand**| mg/L | 5-day dark incubation ($BOD_5$)| WQD Dataset (`WQD.xlsx`) | **[DATASET]** | Ponds / Discharge | 5-day laboratory procedure; cannot be measured continuously online. |

---

### Domain 2: Poultry Parameters

| Parameter Name | Standard Unit | Measurement Method | Primary Source / Sensor | Classification | Applicability | Limitations & Technical Constraints |
|---|---|---|---|---|---|---|
| **Indoor Temperature** | °C | Bandgap thermistor | DHT11 / DS18B20 | **[HARDWARE]** | Broiler, Layer, Desi, Turkey | Place at bird height. DHT11 inaccurate below 0°C or above 50°C. |
| **Indoor Relative Humidity**| % RH | Capacitive polymer grid | DHT11 | **[HARDWARE]** | Broiler, Layer, Desi, Turkey | Inaccurate above 80% RH. SHT31 or DHT22 recommended for commercial upgrade. |
| **Outdoor Temperature** | °C | Thermistor / Meteorological | Weather API / Dataset | **[WEATHER-API]** | All Poultry | Sourced from weather intelligence layer. |
| **Outdoor Humidity** | % RH | Capacitive / Meteorological | Weather API / Dataset | **[WEATHER-API]** | All Poultry | Sourced from weather intelligence layer. |
| **Ammonia ($NH_3$)** | ppm | MOS gas sensor (raw Rs/Ro) | MQ-135 / Mendeley m9nsjhtsph | **[HARDWARE]** *(Index)* / **[DATASET]** *(ppm)*| All Poultry | MQ-135 gives uncalibrated air quality index. True ppm sourced from broiler dataset. |
| **Carbon Dioxide ($CO_2$)** | ppm | NDIR infrared absorption | Mendeley m9nsjhtsph / Thiam | **[DATASET]** | Broiler, Layer | MQ-135 has weak cross-sensitivity. True NDIR hardware sensor (MH-Z19B) required for true ppm. |
| **Ventilation Airspeed** | m/s | Hot-wire / Anemometer | Dataset (`Data_poultry.xlsx`) | **[DATASET]** | Broilers, Turkeys | Requires dedicated thermal airflow sensor or cup anemometer. |
| **Light Intensity** | Lux | Photodiode / Lux meter | Dataset (`Egg_Production.csv`)| **[DATASET]** | Broiler, Layer | Requires BH1750 or LDR sensor for hardware measurement. |
| **Photoperiod Duration** | Hours/day | Timer schedule / RTC clock | Firmware logic / Dataset | **[HARDWARE]** | Broiler, Layer | Controlled via ESP32 software timer. |
| **Flock Age** | Days / Weeks | Calendar schedule | Farmer manual log | **[MANUAL-ENTRY]** | All Poultry | Controls automated dynamic temperature setpoint curve. |
| **Daily Egg Production** | Eggs/day | Count / Automated counter | `Egg_Production.csv` / Log | **[DATASET]** / **[MANUAL-ENTRY]**| Layer Chickens | Core performance metric for layers. |
| **Feed Intake** | kg / flock / day | Feed hopper load cell / Scale | `Egg_Production.csv` / Log | **[DATASET]** / **[MANUAL-ENTRY]**| All Poultry | Monitors appetite loss during heat stress. |
| **Water Consumption** | Litres / day | Pulse flow meter / Manual | Manual meter log | **[MANUAL-ENTRY]** | All Poultry | Early indicator of flock illness or extreme heat stress. |
| **Flock Mortality** | Count / day | Visual collection | Farmer manual log / Dataset | **[DATASET]** / **[MANUAL-ENTRY]**| All Poultry | Primary alert trigger for disease outbreak. |

---

### Domain 3: Mushroom Farming Parameters (7 Standardized Monitoring Parameters)

| Parameter Name | Standard Unit | Measurement Method | Primary Source / Sensor | Classification | Applicability | Limitations & Technical Constraints |
|---|---|---|---|---|---|---|
| **Indoor Temperature** (`indoor_temperature`) | °C | Digital temperature sensor | DHT11 (`GPIO 4`) | **[HARDWARE]** | All 4 Mushroom Species | Ambient cropping room air temperature (±2.0°C accuracy). |
| **Relative Humidity** (`relative_humidity`) | % | Capacitive polymer | DHT11 (`GPIO 4`) | **[HARDWARE]** *(Limited)* | All 4 Mushroom Species | DHT11 accuracy degrades above 80% RH; DHT22/SHT31 recommended for fruiting rooms. |
| **Substrate Moisture Index** (`substrate_moisture_index`) | Index (`index`) | Soil moisture analog ADC | Capacitive Soil Moisture Probe (`GPIO 34`) | **[HARDWARE]** *(Uncalibrated Index)* | All 4 Mushroom Species | Raw ADC / uncalibrated relative wetness index; not volumetric water %. |
| **Air Quality Index** (`air_quality_index`) | Prototype Index (`idx`) | Metal-oxide gas resistance | MQ-135 (`GPIO 35`) | **[HARDWARE]** *(Prototype Index)* | All 4 Mushroom Species | Relative prototype air-quality index + raw ADC; **not official AQI or CO₂ ppm**. |
| **Nitrogen (N)** (`nitrogen_mg_kg`) | mg/kg | Electrochemical / RS485 probe | NPK Sensor *(Pending Hardware)* | **[PENDING / PROTOTYPE]** | All 4 Mushroom Species | Shows `Unavailable` in hardware-only mode until RS485 sensor is wired & calibrated. |
| **Phosphorus (P)** (`phosphorus_mg_kg`) | mg/kg | Electrochemical / RS485 probe | NPK Sensor *(Pending Hardware)* | **[PENDING / PROTOTYPE]** | All 4 Mushroom Species | Shows `Unavailable` in hardware-only mode until RS485 sensor is wired & calibrated. |
| **Potassium (K)** (`potassium_mg_kg`) | mg/kg | Electrochemical / RS485 probe | NPK Sensor *(Pending Hardware)* | **[PENDING / PROTOTYPE]** | All 4 Mushroom Species | Shows `Unavailable` in hardware-only mode until RS485 sensor is wired & calibrated. |

*(Removed from Mushroom monitoring: CO₂ Concentration (`co2_ppm`) and DS18B20 Substrate Temperature (`substrate_temperature`). Historical DB records are preserved cleanly without deletion.)*

---

### Domain 4: Weather Intelligence Parameters

| Parameter Name | Standard Unit | Primary Ingestion Source | Classification | Role in Agricultural Intelligence |
|---|---|---|---|---|
| **Ambient Outdoor Temperature** | °C | Weather API (Mock / Open-Meteo) | **[WEATHER-API]** | Predicts pond surface cooling, poultry ventilation demand, mushroom cooling load. |
| **Outdoor Relative Humidity** | % RH | Weather API (Mock / Open-Meteo) | **[WEATHER-API]** | Computes poultry Temperature-Humidity Index (THI); calculates evaporative cooling potential. |
| **Atmospheric Pressure** | hPa / mbar | Weather API / Air dataset | **[WEATHER-API]** | Barometric pressure drops precede thunderstorms and severe pond dissolved oxygen crashes. |
| **Precipitation / Rainfall Rate**| mm / hour | Weather API (Mock / Open-Meteo) | **[WEATHER-API]** | Heavy rainfall causes pond water stratification, sudden pH drops, and flash runoff. |
| **Wind Speed & Direction** | m/s, Cardinal | Weather API (Mock / Open-Meteo) | **[WEATHER-API]** | Wind induces natural wave aeration in large ponds; affects poultry curtain management. |
| **Solar Radiation / UV Index** | W/m² / Index | Weather API / Dataset | **[WEATHER-API]** | Drives daytime pond algal photosynthesis (oxygen production) and poultry roof heat gain. |
| **Short-Term Weather Forecast** | 24–48h JSON | Weather API (Mock / Open-Meteo) | **[WEATHER-API]** | Preemptive AI warning for impending heatwaves, cloud cover (reduced DO), or storms. |

---

## 4. Hardware Calibration, Compensation & Conversion Protocols

### 4.1. MQ-135 Gas Sensor Compensation Formula
The MQ-135 sensor changes its sensing resistance ($R_s$) according to gas concentration, but is highly sensitive to ambient temperature and relative humidity:

$$R_s = \left(\frac{V_{in} - V_{out}}{V_{out}}\right) \times R_L$$

To isolate gas trends from climate fluctuations, the raw ratio $\frac{R_s}{R_0}$ must be compensated using the contemporaneous DHT11 ambient readings $(T, RH)$:

$$\left(\frac{R_s}{R_0}\right)_{compensated} = \left(\frac{R_s}{R_0}\right)_{measured} \times \left(a \cdot T^2 + b \cdot T + c \cdot RH + d\right)$$

*Phase 1 Rule:* The system will report this parameter as **"Air Quality Index (AQI/MOS Ratio)"** during initial prototyping and reserve conversion to true calibrated ppm for Phase 4 after laboratory two-point calibration.

### 4.2. Growing-Medium Moisture Sensor Normalization
The analog moisture probe outputs a 12-bit ADC value ($0$ to $4095$ on ESP32):
- Air / Bone Dry: $ADC \approx 3800 - 4095$ (High resistance)
- Submerged in Water: $ADC \approx 1100 - 1400$ (Low resistance)

Normalized Moisture Index formula:

$$Moisture\_Index = \text{clamp}\left(100 - \left(\frac{ADC_{measured} - ADC_{wet}}{ADC_{dry} - ADC_{wet}}\right) \times 100, 0, 100\right)$$

*Phase 1 Rule:* This normalized metric will be labeled **"Substrate Moisture Index (%)"** and explicitly distinguished from volumetric gravimetric moisture content.
