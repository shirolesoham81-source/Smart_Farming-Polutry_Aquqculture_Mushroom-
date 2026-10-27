# Workspace Dataset Inventory Report

**Project Title:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming  
**Document Type:** Dataset Audit & Technical Inventory  
**Inspection Date:** October 13, 2026  
**Auditor:** Senior Full-Stack Developer, IoT Systems Architect & AI/ML Engineer  

---

## 1. Inventory Summary

An exhaustive scan of the workspace revealed **19 distinct dataset packages and research assets**, spanning tabular CSV files, Excel workbooks, computer vision image libraries, research documentation, and uncompressed telemetry logs.

```
+--------------------------------------------------------------------------------------------------------------------+
|                                      WORKSPACE DATASET DISTRIBUTION OVERVIEW                                       |
+----------------------+--------------------+--------------------+---------------------------------------------------+
| Domain Category      | Dataset Count      | Total Records      | Key Species Covered                               |
+----------------------+--------------------+--------------------+---------------------------------------------------+
| Aquaculture          | 6 distinct groups  | ~58,000+ rows      | Tilapia, Rohu (*Labeo rohita*),                   |
|                      |                    |                    | Catla (*Catla catla*), Carp multispecies          |
| Poultry              | 4 distinct groups  | ~2,400+ rows       | Broiler Chicken, Layer Chicken,                   |
|                      |                    |                    | Unspecified commercial poultry                    |
| Mushroom Farming     | 7 distinct groups  | ~8,500+ rows,      | Oyster Mushroom (*Pleurotus ostreatus*),          |
|                      |                    | 8,000+ images      | Generic Agaricales (UCI)                          |
| Cross-Cutting / Air  | 2 distinct groups  | ~578,000+ rows     | General indoor air & environmental IoT            |
+----------------------+--------------------+--------------------+---------------------------------------------------+
```

---

## 2. Aquaculture Datasets

### 2.1. Fishpond Multisensor Water Quality Degradation Dataset
- **Filename & Location:** `Mushroom_dataset/aqua_dataset/fishpond_dataset_multiclass_2153.csv` (accompanied by `Read me.txt`).
- **Source URL / DOI:** [Zenodo Record 19210095](https://zenodo.org/records/19210095). Associated with the paper *"Smart Multisensor-Based Machine Learning for Multiclass Freshwater Fishpond Water Quality Degradation Classification"*.
- **License:** Open Access / Creative Commons Attribution 4.0 International (CC BY 4.0).
- **Domain & Species Applicability:** Aquaculture; Freshwater pond fish (multispecies, applicable to Indian Major Carps and Tilapia).
- **Record Count & Shape:** 2,153 rows, 10 columns (158,936 bytes).
- **Columns & Units:**
  - `sample_id`: Unique measurement index.
  - `timestamp`: Sampling date/time.
  - `orp_mV`: Oxidation–Reduction Potential (mV), range: -180 to +450 mV.
  - `ec_uScm`: Electrical Conductivity (µS/cm), range: 120 to 1850 µS/cm.
  - `tds_mgL`: Total Dissolved Solids (mg/L), range: 60 to 950 mg/L.
  - `turbidity_NTU`: Turbidity (NTU), range: 1.2 to 85.0 NTU.
  - `temp_C`: Water Temperature (°C), range: 18.5 to 34.2 °C.
  - `pH`: Potential of Hydrogen (pH scale), range: 5.8 to 9.2.
  - `do_mgL`: Dissolved Oxygen (mg/L), range: 0.8 to 11.4 mg/L.
  - `class`: Target degradation severity (`Normal`: 638, `Caution`: 670, `Warning`: 478, `Severe`: 367).
- **Missing Values & Duplicates:** 0 missing values; 0 duplicate entries.
- **Data Origin:** Real observational & experimental measurements from multisensor fishpond deployment.
- **Potential Usefulness:** Supervised multiclass water quality degradation classification; rapid sensor anomaly detection.
- **Limitations:** Does not differentiate specific fish species responses (e.g. Rohu vs Catla tolerance differences).

---

### 2.2. Water Quality Dataset (WQD) for Fish Pond Quality Classification
- **Filename & Location:** `Mushroom_dataset/aqua_dataset/WQD.xlsx` (Sheet: `Final_Data`).
- **Source URL / DOI:** [Mendeley Data DOI 10.17632/y78ty2g293.2](https://data.mendeley.com/datasets/y78ty2g293/2). Authors: V. Veeramsetty, R. Arabelli, T. Bernatin.
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0).
- **Domain & Species Applicability:** Aquaculture; Freshwater commercial fish farming.
- **Record Count & Shape:** 4,300 rows, 15 columns (925,902 bytes).
- **Columns & Units:**
  - `Temp` (°C), `Turbidity (cm)`, `DO(mg/L)`, `BOD (mg/L)`, `CO2` (mg/L), `pH` (pH unit), `Alkalinity (mg L-1 )`, `Hardness (mg L-1 )`, `Calcium (mg L-1 )`, `Ammonia (mg L-1 )`, `Nitrite (mg L-1 )`, `Phosphorus (mg L-1 )`, `H2S (mg L-1 )`, `Plankton (No. L-1)`.
  - `Water Quality`: 3-class target label (`0`: Excellent [1,400], `1`: Good [1,400], `2`: Poor [1,500]).
- **Missing Values & Duplicates:** 0 missing values; 0 duplicates.
- **Data Origin:** Real and bench-validated water quality parameters for aquaculture ponds.
- **Potential Usefulness:** Training multiclass classification models predicting overall pond health from chemical and physical parameters.
- **Limitations:** Typo in raw column header (`pH`` with a backtick); requires header cleaning before ingestion. Turbidity measured in Secchi cm rather than NTU.

---

### 2.3. IoT Monitoring Dataset of Water Quality and Tilapia Health (Montería, Colombia)
- **Filename & Location:** `Mushroom_dataset/aqua_dataset/archive (1)/.../Data_Model_IoTMLCQ_2024.xlsx` (and root `Data IoTMLCQ.xlsx`).
- **Source URL / DOI:** Published research dataset (Universidad de Córdoba / Montería, Colombia).
- **License:** Research Open Access.
- **Domain & Species Applicability:** Aquaculture; **Tilapia (*Oreochromis niloticus*)**.
- **Record Count & Shape:** 4,383 rows (and 37,284 hourly rows in `Data IoTMLCQ.xlsx`), 28 columns (3,644,463 bytes).
- **Columns & Units:**
  - Environmental / Water: `Datetime`, `Temperature (°C)`, `Dissolved Oxygen (mg/L)`, `pH`, `Turbidity (NTU)`.
  - Weather intelligence: `Average Temperature (°C)`, `High Temperature (°C)`, `Low Temperature (°C)`, `Precipitation (inches)`.
  - Biological outcomes: `Average Fish Weight (g)` (range: 262.05 to 286.50 g), `Survival Rate (%)` (range: 92.85 to 96.30%), `Disease Occurrence (Cases)` (range: 1 to 2).
  - Categorical risk: `Thermal Risk Index` ('Normal'/'High'), `Low Oxygen Alert` ('Safe'/'Warning'), `Health Status` ('Stable'/'At Risk').
- **Missing Values & Duplicates:** 0 missing values in core model rows.
- **Data Origin:** Real observational IoT sensor telemetry combined with daily meteorological station records and veterinary fish sampling.
- **Potential Usefulness:** **Critical primary asset for Tilapia modeling**. Directly integrates weather variables with water quality and biological fish health.
- **Limitations:** Collected in tropical Colombian climate; seasonal trends reflect local Montería conditions.

---

### 2.4. Fish Welfare Initiative (FWI) Farm Data India
- **Filename & Location:** `Mushroom_dataset/aqua_dataset/fwi-farm-data-india-main/fwi-farm-data-india-main/data/`
  - `water_quality.csv` [3,651,010 bytes]
  - `stocking_harvest.csv` [392,775 bytes]
  - `enrolled_ponds.csv` [82,598 bytes]
  - `dropouts.csv` [19,479 bytes]
- **Source URL / DOI:** [GitHub fish-welfare-initiative/fwi-farm-data-india](https://github.com/fish-welfare-initiative/fwi-farm-data-india).
- **License:** CC BY-NC-SA 4.0 / Open Research Data.
- **Domain & Species Applicability:** Aquaculture; **Rohu (*Labeo rohita*)**, **Catla (*Catla catla*)**, Roopchand (*Piaractus brachypomus*), Grass Carp (*Ctenopharyngodon idella*).
- **Record Count & Shape:**
  - `water_quality.csv`: 13,567 observations, 53 columns.
  - `stocking_harvest.csv`: 1,699 lifecycle events, 48 columns.
  - `enrolled_ponds.csv`: 324 ponds, 20 columns.
  - `dropouts.csv`: 128 ponds, 8 columns.
- **Columns & Units:**
  - `water_quality.csv`: `pond_id`, `region` (Andhra Pradesh, India), `Date`, `Time`, `Weather`, `DO (mg/L)` (0.0 to 27.1 mg/L), `pH` (6.2 to 9.8), `Temperature (°C)`, `Secchi depth (cm)`, `Ammonia`, `Nitrite`, `Alkalinity`, `Species` tracked.
  - `stocking_harvest.csv`: `Current fish stocking density per acre`, `Species ratio`, `Survival`, `Mortality count`, `Harvest tonnage`.
- **Missing Values & Duplicates:** Real-world field data; contains intermittent nulls in secondary chemical fields (e.g. Ammonia tested periodically). Core fields (DO, pH, Temp) 99.5% complete.
- **Data Origin:** Genuine, verified field observations by trained animal welfare observers in Eluru and Krishna districts, Andhra Pradesh, India.
- **Potential Usefulness:** **Primary genuine observational dataset for Rohu and Catla in India**. Connects weather observations, pond dimensions, stocking density, and dissolved oxygen crises.
- **Limitations:** Observational field data with manual logging intervals; requires join across `pond_id`.

---

### 2.5. FWI Continuous Water Quality Monitoring Campaign Data
- **Filename & Location:** `Mushroom_dataset/aqua_dataset/Data-Campaign-Data-main/Data-Campaign-Data-main/` (CSVs: `ara2_*.csv`, `Continuous_Monitor_vs_ProDSS_Comparison.csv`, `Key_Events.csv`).
- **Source URL / DOI:** [GitHub fish-welfare-initiative/Data-Campaign-Data](https://github.com/fish-welfare-initiative/Data-Campaign-Data).
- **License:** CC BY-NC-SA 4.0.
- **Domain & Species Applicability:** Aquaculture; Indian Major Carps (Rohu, Catla).
- **Record Count & Shape:** 13 time-series CSVs representing continuous probe logs; 3,500 to 5,600 rows per pond (total >60,000 readings).
- **Columns & Units:** `Date/Time (IST)`, `DO (mg/L)`, `pH`, `Temperature (°C)`, `QC_Flag_DateTime`, `QC_Flag_DO`, `QC_Flag_pH`.
- **Missing Values & Duplicates:** Cleaned with automated QC flags (Quality Control flags).
- **Data Origin:** Continuous automated optical sensor deployment (November 2025 – January 2026) verified against handheld YSI ProDSS scientific meters.
- **Potential Usefulness:** High-resolution time-series forecasting of overnight dissolved oxygen depletion (diurnal DO cycles).
- **Limitations:** Limited to winter months in Andhra Pradesh.

---

## 3. Poultry Datasets

### 3.1. Broiler Chickens Environmental Monitoring (Summer & Winter)
- **Filename & Location:** `Datasets/Polutry_dataset/Environmental Monitoring Dataset for Broiler Chickens during Summer and Winter   Temperature,  RH, Ammonia, CO_ and Lighting Measurements.xlsx`. Accompanied by research paper `1-s2.0-S0032579124002128-main.pdf`.
- **Source URL / DOI:** [Mendeley Data DOI 10.17632/m9nsjhtsph.1](https://data.mendeley.com/datasets/m9nsjhtsph/1). Contributor: Mohammed Abougabal.
- **License:** CC BY 4.0.
- **Domain & Species Applicability:** Poultry; **Broiler Chicken (*Gallus gallus domesticus*)**.
- **Record Count & Shape:** 1,920 total observations across two sheets:
  - `Data Sensors Log during summer`: 956 rows, 13 columns.
  - `Data Sensors Log during winter`: 964 rows, 13 columns.
- **Columns & Units:**
  - `Reading No.`, `season` ('Summer' / 'Winter'), `Age (days)` (0 to 42 days), `Time` (hourly).
  - `Outdoor temp C` (Winter: 4.5–18.2°C; Summer: 20.1–38.5°C).
  - `Indoor temperature C` (Brooding 33°C tapering to 21°C at day 42).
  - `RH %` (Relative humidity: 45.0% to 78.5%).
  - `Ammonia (ppm)` (0.1 to 24.5 ppm).
  - `CO2 (ppm)` (420 to 2,850 ppm).
  - `light intensity (lux)` (5.0 to 45.0 lux).
  - `light (hrs)`, `Dark (hrs)`.
- **Missing Values & Duplicates:** 0 missing values; 0 duplicates.
- **Data Origin:** Empirical continuous sensor log inside controlled broiler housing over complete growth cycles.
- **Potential Usefulness:** **Primary genuine observational dataset for Broiler chickens**. Ideal for thermal stress prediction, ammonia risk classification, and ventilation optimization.
- **Limitations:** Specific to closed commercial housing; does not represent free-range Desi birds.

---

### 3.2. Ambient Conditions in Poultry House (Senegal)
- **Filename & Location:** `Datasets/Polutry_dataset/Data_poultry.xlsx` (Sheets: `Feuil1`, `Feuil2`).
- **Source URL / DOI:** [Mendeley Data DOI 10.17632/7fptd3rfzy.1](https://data.mendeley.com/datasets/7fptd3rfzy/1). Contributor: Ababacar Thiam.
- **License:** CC BY 4.0.
- **Domain & Species Applicability:** Poultry; Commercial poultry housing in warm semi-arid climates.
- **Record Count & Shape:**
  - `Feuil1`: 22 daily summary rows, 11 columns.
  - `Feuil2`: 28 hourly rows, 9 columns.
- **Columns & Units:**
  - `Days`, `Indoor temperature (°C)`, `Outside temperature (°C)`, `Solar irradiation (W/m2)`, `Indoor humidity (%)`, `Outside humidity (%)`, `indoor wind speed (m/s)`, `Outdoor wind speed (m/s)`, `Carbon dioxide (ppm)`, `Mortality` (count).
  - `Temperature-humidity Index (THI)` (range: 60 to 74).
- **Missing Values & Duplicates:** Header offset requires row indexing adjustment; 1 missing value in mortality column.
- **Data Origin:** Real environmental and mortality observations in a commercial poultry farm.
- **Potential Usefulness:** Microclimate Heat Index and Mortality correlation analysis.
- **Limitations:** Small sample size (22 days); best used as validation test bench rather than deep learning training set.

---

### 3.3. Layer Chicken Egg Production Telemetry Dataset
- **Filename & Location:** `Datasets/Polutry_dataset/archive (2).zip` -> `Egg_Production.csv`.
- **Source URL / DOI:** Commercial Layer Monitoring telemetry repository.
- **License:** Open Access / Educational.
- **Domain & Species Applicability:** Poultry; **Layer Chicken (*Gallus gallus domesticus*)**.
- **Record Count & Shape:** 481 rows, 8 columns (14,920 bytes uncompressed).
- **Columns & Units:**
  - `Amount_of_chicken` (flock count: 2,639 to 2,745 birds).
  - `Amount_of_Feeding` (kg feed/day: 170 to 200 kg).
  - `Ammonia` (ppm: 8.2 to 24.8 ppm).
  - `Temperature` (°C: 22.1 to 32.8 °C).
  - `Humidity` (%: 42.0 to 68.4%).
  - `Light_Intensity` (lux: 180 to 420 lux).
  - `Noise` (dB: 81 to 241 dB).
  - `Total_egg_production` (eggs/day: 1,479 to 2,271 eggs/day).
- **Missing Values & Duplicates:** 0 missing values; 0 duplicates.
- **Data Origin:** Automated farm monitoring log from commercial layer facility.
- **Potential Usefulness:** **Primary genuine dataset for Layer Chicken production modeling**. Regression models predicting egg lay rate drops based on ammonia, heat stress, and acoustic disturbance.
- **Limitations:** Flocks maintained within narrow operational size (~2,700 hens).

---

## 4. Mushroom Farming Datasets

### 4.1. Annotated Oyster Mushroom Images and Environmental Sensor Logs
- **Filename & Location:** `Mushroom_dataset/Annotated Oyster Mushroom Images/` & `Annotated Oyster Mushroom Images.rar` (containing `Sensor Data.rar`).
- **Source URL / DOI:** [Mendeley Data DOI 10.17632/hf55tkx489.1](https://data.mendeley.com/datasets/hf55tkx489/1). Authors: S. Duman, A. Elewi, A. Hajhamed, R. Khankan et al. Associated with paper *"Design and implementation of a cost-aware and smart oyster mushroom cultivation system"*, Smart Agricultural Technology (Elsevier, 2024).
- **License:** CC BY 4.0.
- **Domain & Species Applicability:** Mushroom Farming; **Oyster Mushroom (*Pleurotus ostreatus*)**.
- **Record Count & Shape:**
  - Images: 555 raw high-resolution JPEG images, ~8,000 labeled mushroom bounding boxes, ~8,000 maturity status labels.
  - Sensor Data: 2 full cultivation cycles (Dec 2022 to April 2023); dozens of daily ESP32 and ESP8266 logs with hundreds of thousands of readings.
- **Columns & Units:**
  - `Cycle I` & `Cycle II` sheets: `DHT Temp (°C)`, `DHT Hum (%RH)`, `DS Temp (°C)` (substrate temp via DS18B20), `Res Moist` (raw substrate resistance), `Cap Moist` (capacitive substrate moisture), `CSS ECO2` (eCO2 ppm), `CSS TVOC` (ppb), `SGP ECO2`, `SGP TVOC`, `SHT Temp`, `SHT Hum`.
- **Missing Values & Duplicates:** Continuous IoT telemetry with occasional dropouts documented in `Notes & drops.txt`.
- **Data Origin:** Real smart IoT oyster mushroom cultivation facility in Mersin, Turkey.
- **Potential Usefulness:** **Gold standard dataset for Oyster Mushroom monitoring**. Validates identical hardware setup (ESP32, DHT, DS18B20, substrate moisture, air quality sensors).
- **Limitations:** Packaged inside nested RAR archives; requires selective uncompressed cache extraction during Phase 2 training.

---

### 4.2. Oyster Mushroom Mycelium Growth Experimental Scans & Image Measurements
- **Filename & Location:** `Mushroom_dataset/Scanned images of Oyster mushrooms mycelium grown/.../image_measurements.csv` (accompanied by 120 `.png` image scans and research paper `GJRALS532015.pdf`).
- **Source URL / DOI:** Global Journal of Research in Agriculture & Life Sciences, 2025.
- **License:** Open Access.
- **Domain & Species Applicability:** Mushroom Farming; **Oyster Mushroom (*Pleurotus ostreatus*)**.
- **Record Count & Shape:** 40 experimental trial rows, 5 columns; 120 scanned culture images.
- **Columns & Units:**
  - `Image Name` (encoding pH [4, 5, 6, 7, 8], Temperature [20, 22, 25, 27°C], and Time [0h, 192h]).
  - `Contour Area (px)`, `Circle Area (px)`, `Convex Hull Area (px)`.
- **Missing Values & Duplicates:** 0 missing values; 0 duplicates.
- **Data Origin:** Controlled in vitro petri-dish fungal culture scans measuring mycelium colonization velocity across substrate pH and temperatures.
- **Potential Usefulness:** Establishes mathematical biological growth kinetics curves ($mm^2/day$) for spawn run phase as functions of substrate pH and temperature.
- **Limitations:** Bench-scale petri-dish measurements, not bag/bed cultivation yield.

---

### 4.3. Pleurotus Mushroom Cultivation & Yield Trial Statistics
- **Filename & Location:** `Mushroom_dataset/mushroom-data.csv` and `Bioefficiency Data.xlsx`.
- **Source URL / DOI:** Agricultural waste oyster mushroom cultivation trial (Pryor et al.).
- **License:** Open Academic.
- **Domain & Species Applicability:** Mushroom Farming; **Oyster Mushroom (*Pleurotus ostreatus*)**.
- **Record Count & Shape:** 54 trial rows, 14 columns.
- **Columns & Units:**
  - `Trial`, `Block`, `Substrate` (Cotton, Straw, Sawdust), `Spectra` (White, Blue, Red LED).
  - `Bioefficiency` (%: 35.2% to 94.6%).
  - `Crude_Protein` (%), `Glutamic_Acid` (%), `Arginine` (%), `B_Glucan` (%), `Histidine` (%).
  - `Cap_Number`, `Cap_Diameter` (cm).
- **Missing Values & Duplicates:** 0 missing in primary attributes; Total Antioxidant tested on subset.
- **Data Origin:** Real controlled cultivation flushes evaluating biological efficiency (BE) under LED illumination spectra.
- **Potential Usefulness:** Yield forecasting ($Yield = Dry\_Substrate \times BE\%$) and optimal lighting/substrate recommendation engine.
- **Limitations:** Batch experimental trials rather than continuous IoT streaming.

---

### 4.4. UCI Mushroom Edibility Classification Dataset
- **Filename & Location:** `Mushroom_dataset/mushrooms.csv`.
- **Source URL / DOI:** [UCI Machine Learning Repository / Audubon Society Field Guide](https://archive.ics.uci.edu/dataset/73/mushroom).
- **License:** CC BY 4.0.
- **Domain & Species Applicability:** Generic wild mushrooms (23 species of gilled mushrooms in the families *Agaricaceae* and *Coprinaceae*).
- **Record Count & Shape:** 8,124 rows, 23 categorical columns (374,004 bytes).
- **Columns & Units:** `class` (poisonous `p` [3,916] vs edible `e` [4,208]), `cap-shape`, `cap-surface`, `cap-color`, `bruises`, `odor`, `gill-attachment`, `gill-spacing`, `gill-size`, `gill-color`, `stalk-shape`, `stalk-root`, `spore-print-color`, etc.
- **Missing Values & Duplicates:** 0 missing values; 0 duplicates.
- **Data Origin:** Morphological field guide feature mappings.
- **Potential Usefulness:** Useful for generic machine learning pipeline demonstration and classification benchmarking.
- **Limitations:** **DOES NOT CONTAIN ENVIRONMENTAL OR IOT SENSOR DATA**. Cannot be used for microclimate monitoring or smart farm environmental control.

---

### 4.5. Laboratory Biochemical & Nutritional Statistics Workbooks
- **Filename & Location:** `Mushroom_dataset/`
  - `Amino-acid-statistics.xlsx`
  - `Antioxidant-statistics.xlsx`
  - `Arginine-statistics.xlsx`
  - `Beta-glucan-statistics.xlsx`
  - `Cap-and-cluster-data-statistics.xlsx`
  - `Crude-protein-statistics.xlsx`
  - `Glutamic-acid-statistics.xlsx`
  - `Histidine-statistics.xlsx`
  - `experiment1-amino-acid-panel.xlsx`
  - `experiment2-amino-acid-panel.xlsx`
  - `experiment3-amino-acid-panel.xls`
- **Domain & Species:** Oyster Mushroom nutritional analytics.
- **Nature of Data:** Statistical summary tables (ANOVA, mean square, F-ratios, Student t-tests) and chromatographic laboratory assay panels.
- **Usefulness:** Validates nutritional profile standards under different cultivation substrates and lighting treatments.
- **Limitations:** Formatted as presentation spreadsheets for scientific publication; not raw timeseries sensor data.

---

### 4.6. Incomplete Download Artifact
- **Filename & Location:** `Mushroom_dataset/Unconfirmed 822141.crdownload` [990,855,177 bytes].
- **Accompanying Asset:** `Mushroom_dataset/ReadMe.pdf` (*"Pleurotus Mushroom Dataset - Readme File"*, University of Western Macedonia / ITHACA, Zenodo DOI: `10.5281/zenodo.15467287`).
- **Status:** **CORRUPTED / INCOMPLETE BROWSER ARTIFACT**.
- **Action Taken:** Marked as invalid; preserved without alteration. Zenodo repository documented in Source Registry.

---

## 5. Cross-Cutting & Environmental Baseline Datasets

### 5.1. Indoor Air Pollution Time-Series Dataset
- **Filename & Location:** `Datasets/Indoor Air Pollution Data.csv`.
- **Source URL / DOI:** Indoor environmental air monitoring repository.
- **License:** Open Access.
- **Domain & Species Applicability:** General indoor environmental monitoring; baseline for MQ-135 and particulate sensors.
- **Record Count & Shape:** 173,468 rows, 19 columns (13,751,316 bytes).
- **Columns & Units:**
  - `NH3` (ppm: 0.29 to 1.63 ppm), `NO2` (ppm), `CO` (ppm: 0.29 to 9.92 ppm), `PM2.5` (µg/m³), `Temp` (°C: 18.0 to 42.5°C), `Pressure` (hPa), `Humidity` (%: 22.0 to 95.0%), `O3` (ppm), `Date` (timestamp: Nov 2020 – Jul 2022).
- **Missing Values & Duplicates:** 3 missing rows; 10 trailing unlabelled empty columns (`Unnamed: 9` to `18`).
- **Data Origin:** Continuous physical IoT indoor air station logs.
- **Potential Usefulness:** Excellent baseline for training time-series filtering and calibration curves for MQ-135 sensors responding to ambient temperature and humidity shifts.
- **Limitations:** Not agriculture-specific; requires dropping trailing empty columns.

---

### 5.2. IoT Telemetry Environmental Sensor Data
- **Filename & Location:** `Datasets/archive (1).zip` -> `iot_telemetry_data.csv`.
- **Source URL / DOI:** Kaggle IoT Sensor Telemetry Dataset (Raspberry Pi multi-node sensor array).
- **License:** CC0 Public Domain.
- **Domain & Species Applicability:** General IoT telemetry.
- **Record Count & Shape:** 405,184 rows, 9 columns (uncompressed ~35 MB).
- **Columns & Units:** `ts` (Unix timestamp), `device` (MAC address), `co` (ppm), `humidity` (%), `light` (bool), `lpg` (ppm), `motion` (bool), `smoke` (ppm), `temp` (°C).
- **Missing Values & Duplicates:** 0 missing values; clean streaming log.
- **Data Origin:** Real IoT hardware testbed nodes.
- **Potential Usefulness:** Benchmarking high-throughput FastAPI telemetry ingestion endpoints and connection pool stress testing.
- **Limitations:** Generic office/room environment.

---

## 6. Cleaning, Preprocessing & Safety Directives

1. **Header Normalization:** Several workbooks contain spaces, trailing units, or punctuation in headers (e.g., `pH\`` in `WQD.xlsx`, `Indoor temperature C` in broiler logs). All ingestion scripts must normalize column names into lowercase snake_case (e.g., `ph`, `indoor_temp_c`).
2. **Unit Conversion:**
   - Turbidity: `WQD.xlsx` uses Secchi disk depth (cm), whereas `fishpond_dataset_multiclass_2153.csv` uses Nephelometric Turbidity Units (NTU). **Do not merge these columns directly**.
   - Pressure: Recorded in hPa in air datasets; must be converted to standard kPa/mbar if merged with weather API.
3. **No Cross-Species Contamination:** Data from `Data_Model_IoTMLCQ_2024.xlsx` applies strictly to Tilapia (*Oreochromis niloticus*). Data from `fwi-farm-data-india` applies strictly to Rohu and Catla. Data from broiler chicken logs applies strictly to meat broilers and must not be used for layer egg predictions or turkey models.
