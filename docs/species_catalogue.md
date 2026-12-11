# Farming Domains & Species Catalogue

**Project Title:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming  
**Document Type:** Species Registry Specification & Dataset Availability Matrix  
**Version:** 1.0.0 (Phase 1 Architecture Baseline)  
**Author:** Senior Full-Stack Developer, IoT Systems Architect & AI/ML Engineer  

---

## 1. Architectural Species Registry Design

The system implements a domain-agnostic, polymorphic species registry supporting three primary agricultural domains:
1. **Aquaculture** (Hydro-biological finfish systems)
2. **Poultry** (Avian meat and egg production systems)
3. **Mushroom Farming** (Controlled-environment solid-state fungal cultivation)

The system formally registers **12 core species**, complemented by an extensible **Other / Custom Species** schema to allow farmers and researchers to onboard non-standard species without modifying core database schemas.

```
+--------------------------------------------------------------------------------------------------------------------+
|                                      THE 12 CORE REGISTERED FARMING SPECIES                                        |
+--------------------------+-------------------------------------+---------------------------------------------------+
| Farming Domain           | Species Common Name                 | Binomial Nomenclature (Scientific Name)           |
+--------------------------+-------------------------------------+---------------------------------------------------+
| A. Aquaculture           | 1. Tilapia                          | *Oreochromis niloticus* (Nile Tilapia)            |
|                          | 2. Rohu                             | *Labeo rohita*                                    |
|                          | 3. Catla                            | *Catla catla* (syn. *Gibelion catla*)             |
|                          | 4. Common Carp                      | *Cyprinus carpio*                                 |
+--------------------------+-------------------------------------+---------------------------------------------------+
| B. Poultry               | 5. Broiler Chicken                  | *Gallus gallus domesticus* (Meat Strains)         |
|                          | 6. Layer Chicken                    | *Gallus gallus domesticus* (Egg Strains)          |
|                          | 7. Country Chicken (Desi)           | *Gallus gallus domesticus* (Indigenous / Rural)   |
|                          | 8. Turkey                           | *Meleagris gallopavo*                             |
+--------------------------+-------------------------------------+---------------------------------------------------+
| C. Mushroom Farming      | 9. Oyster Mushroom                  | *Pleurotus ostreatus* (also *P. florida*, *sajor-caju*)|
|                          | 10. Button Mushroom                 | *Agaricus bisporus*                               |
|                          | 11. Milky Mushroom                  | *Calocybe indica*                                 |
|                          | 12. Shiitake                        | *Lentinula edodes*                                |
+--------------------------+-------------------------------------+---------------------------------------------------+
| D. Extensible Registry   | 13. Other / Custom                  | User-defined polymorphic record                   |
+--------------------------+-------------------------------------+---------------------------------------------------+
```

---

## 2. Detailed Species Specifications & Biometric Standards

### Domain A: Aquaculture

#### 1. Tilapia (*Oreochromis niloticus*)
- **Scientific Name:** *Oreochromis niloticus* (Linnaeus, 1758)
- **Breeds / Commercial Strains:** Genetically Improved Farmed Tilapia (GIFT), Chitralada, Red Tilapia hybrids (*Oreochromis mossambicus* x *O. niloticus*).
- **Production Purpose:** High-density commercial freshwater/brackish meat production.
- **Growth Stages:** Hatchling -> Fry (0.02–1 g) -> Fingerling (1–20 g) -> Juvenile (20–100 g) -> Grow-out (100–500+ g) -> Market harvest.
- **Biometric Environmental Standards (FAO & ICAR Standards):**
  - Water Temperature: 26.0°C to 30.0°C (Critical limits: <15°C cessation of feeding, >35°C severe stress).
  - Dissolved Oxygen (DO): Optimal >4.0 mg/L (Tolerates brief drops to 1.0 mg/L; mortality below 0.5 mg/L).
  - pH: 6.5 to 8.5 (Lethal limits: <5.0 and >10.5).
  - Unionized Ammonia (NH3): <0.05 mg/L (toxic at >0.2 mg/L).
  - Stocking Density: Semi-intensive ponds: 3–5 fish/m²; Intensive biofloc/cages: 40–100 fish/m³.

#### 2. Rohu (*Labeo rohita*)
- **Scientific Name:** *Labeo rohita* (Hamilton, 1822)
- **Breeds / Strains:** Jayanti Rohu (CIFA selectively bred strain with 17% higher growth rate per generation), Local wild strains.
- **Production Purpose:** Major Indian freshwater food fish; columnar feeder in polyculture.
- **Growth Stages:** Spawn (3–5 mm) -> Fry (20–25 mm, 15–20 days) -> Fingerling (100–150 mm, 2–3 months) -> Yearling/Grow-out (500–1500 g) -> Table size.
- **Biometric Environmental Standards (ICAR-CIFA & FWI Standards):**
  - Water Temperature: 24.0°C to 31.0°C (Growth significantly suppressed below 20°C).
  - Dissolved Oxygen (DO): Optimal 5.0 to 7.5 mg/L (Distress at <3.0 mg/L; acute surfacing mortality at <1.5 mg/L).
  - pH: 7.0 to 8.2 (Ideal alkaline baseline).
  - Turbidity (Secchi Disk Depth): 25 to 35 cm.
  - Ammonia (NH3): <0.02 mg/L.
  - Alkalinity: 80 to 150 mg/L as CaCO3.

#### 3. Catla (*Catla catla*)
- **Scientific Name:** *Catla catla* (Hamilton, 1822) [Synonym: *Gibelion catla*]
- **Breeds / Strains:** Wild-riverine germplasm, Hatchery selectively propagated strains.
- **Production Purpose:** Fast-growing surface feeder; primary component in composite carp culture.
- **Growth Stages:** Spawn -> Fry -> Fingerling -> Grow-out (attains 1.2–2.0 kg in first year).
- **Biometric Environmental Standards (ICAR-CIFA Standards):**
  - Water Temperature: 25.0°C to 32.0°C.
  - Dissolved Oxygen (DO): 5.0 to 8.0 mg/L (High oxygen demand; sensitive to asphyxiation below 3.5 mg/L).
  - pH: 7.2 to 8.5.
  - Plankton Density: Requires rich zooplankton blooms (2,500 to 5,000 organisms/L).
  - Unionized Ammonia: <0.02 mg/L.

#### 4. Common Carp (*Cyprinus carpio*)
- **Scientific Name:** *Cyprinus carpio* (Linnaeus, 1758)
- **Breeds / Varieties:** Scale Carp (*C. c. communis*), Mirror Carp (*C. c. specularis*), Leather Carp (*C. c. nudus*), Ropsha Carp.
- **Production Purpose:** Benthic bottom feeder; resilient freshwater and cool-water pond production.
- **Growth Stages:** Egg -> Sac fry -> Advanced fry -> Fingerling -> Table fish.
- **Biometric Environmental Standards (FAO Standards):**
  - Water Temperature: 20.0°C to 28.0°C (Wide thermal tolerance: 4°C to 35°C).
  - Dissolved Oxygen (DO): Optimal >5.0 mg/L (Highly tolerant; survives down to 2.0 mg/L).
  - pH: 6.8 to 8.2.
  - Turbidity: Tolerates high inorganic turbidity caused by its bottom-digging foraging habit.
  - Unionized Ammonia: <0.05 mg/L.

---

### Domain B: Poultry

#### 5. Broiler Chicken (*Gallus gallus domesticus* - Meat Strains)
- **Scientific Name:** *Gallus gallus domesticus* (Linnaeus, 1758)
- **Commercial Strains:** Cobb 500, Ross 308, Hubbard Classic, ICAR-DPR synthetic lines (PB-1 x PB-2).
- **Production Purpose:** Rapid meat production (target 2.0–2.4 kg body weight in 35–42 days; FCR 1.45–1.60).
- **Growth Stages:**
  - Brooding: Day 0 to 7 (32–34°C).
  - Growing: Day 8 to 21 (26–30°C).
  - Finishing: Day 22 to 42 (18–22°C).
- **Biometric Environmental Standards (ICAR & Broiler Management Handbooks):**
  - Indoor Temperature: Day 0: 33.0°C; Day 14: 26.0°C; Day 28+: 20.0°C to 22.0°C.
  - Relative Humidity: 55% to 70% RH (Lower than 50% causes dehydration and dust; >75% damp litter and coccidiosis).
  - Ammonia (NH3): <10 ppm ideal; STRICT UPPER LIMIT: 20 ppm (causes corneal burn, airsacculitis, weight stunting).
  - Carbon Dioxide (CO2): <2,500 ppm ideal (lethal threshold >5,000 ppm).
  - Ventilation Airspeed: 0.15 m/s during brooding; 1.5–2.5 m/s tunnel ventilation in heat-stressed finishing flocks.
  - Lighting: Day 0–3: 23h light, 30–40 lux; Day 4+: 20h light, 4h dark, 5–10 lux to prevent cannibalism.

#### 6. Layer Chicken (*Gallus gallus domesticus* - Egg Strains)
- **Scientific Name:** *Gallus gallus domesticus* (Linnaeus, 1758)
- **Commercial Strains:** BV-300 (predominant commercial layer in India), Hy-Line Silver/Brown, Lohmann Brown, ICAR-DPR IWN / IWP pure lines.
- **Production Purpose:** Commercial table egg production (target 310–330 eggs per hen-housed in 72-week cycle).
- **Growth Stages:**
  - Pullet Brooding: Week 0 to 8.
  - Pullet Growing / Developer: Week 9 to 17.
  - Pre-lay: Week 18 to 20.
  - Peak Lay Phase 1: Week 21 to 40 (>92% lay rate).
  - Lay Phase 2: Week 41 to 72 (tapering to 75% lay rate).
- **Biometric Environmental Standards (Hy-Line & ICAR Guidelines):**
  - Indoor Temperature: 18.0°C to 24.0°C (Egg weight drops above 27°C; shell thinning above 30°C due to respiratory alkalosis).
  - Relative Humidity: 50% to 65% RH.
  - Ammonia: <15 ppm.
  - Photoperiod: 16 hours constant light per day during laying phase (stimulates hypothalamic gonadotropin release).
  - Light Intensity: 20 to 30 lux at feeder level.

#### 7. Country Chicken / Desi (*Gallus gallus domesticus* - Indigenous)
- **Scientific Name:** *Gallus gallus domesticus* (Linnaeus, 1758)
- **Native Breeds & Improved Rural Varieties:**
  - Indigenous Breeds: Aseel, Kadaknath (Kalamasi - black pigmented), Ghagus, Nicobari, Chittagong.
  - Improved ICAR Rural Varieties: Vanaraja (dual purpose), Gramapriya (backyard egg producer), Srinidhi.
- **Production Purpose:** Premium meat (Kadaknath/Aseel), brown backyard eggs, scavenging resilience.
- **Growth Stages:** Brooding (Week 0–4) -> Free-range growing (Week 5–16) -> Adult lay / harvest (Week 18–72).
- **Biometric Environmental Standards (ICAR-DPR Technical Specifications):**
  - Temperature Tolerance: 15.0°C to 35.0°C (Extremely hardy; superior heat-shock protein expression over industrial broilers).
  - Humidity: 40% to 75% RH.
  - Housing: Open-sided shelter with outdoor night protection; 1.5–2.0 sq.ft floor space inside, unlimited foraging run.
  - Ammonia: Naturally low in open backyard systems (<5 ppm).

#### 8. Turkey (*Meleagris gallopavo*)
- **Scientific Name:** *Meleagris gallopavo* (Linnaeus, 1758)
- **Commercial Strains:** Broad Breasted White, Broad Breasted Bronze, Beltsville Small White, CARI-Virat (ICAR-CARI Izatnagar variety).
- **Production Purpose:** Premium lean poultry meat production (target 8–14 kg at 16–20 weeks).
- **Growth Stages:**
  - Poults (Brooding): Week 0 to 4 (requires higher brooding temperature: 35°C at day 1).
  - Growing: Week 5 to 12.
  - Finishing: Week 13 to 20.
- **Biometric Environmental Standards (ICAR-CARI Technical Bulletins):**
  - Brooding Temperature: 35.0°C at Week 1 (reduced 3°C weekly down to 20.0°C at Week 5).
  - Ambient Temperature: 16.0°C to 22.0°C. Highly susceptible to heat prostration above 30°C due to large body mass.
  - Relative Humidity: 50% to 65% RH.
  - Space Requirement: 3.0 to 4.5 sq.ft per adult bird in deep litter.
  - Ventilation: 4 to 6 CFM per bird in finishing stages; sensitive to respiratory mycoplasmosis if ventilation drops.

---

### Domain C: Mushroom Farming

**Standardized 7 Monitoring Parameters (All 4 Species):**
1. `indoor_temperature` (°C) — DHT11 (`GPIO 4`)
2. `relative_humidity` (%) — DHT11 (`GPIO 4`)
3. `substrate_moisture_index` (Index) — Soil Moisture Sensor (`GPIO 34`)
4. `air_quality_index` (Prototype Index) — MQ-135 (`GPIO 35`)
5. `nitrogen_mg_kg` (mg/kg) — NPK Sensor *(Pending Hardware Integration)*
6. `phosphorus_mg_kg` (mg/kg) — NPK Sensor *(Pending Hardware Integration)*
7. `potassium_mg_kg` (mg/kg) — NPK Sensor *(Pending Hardware Integration)*

*(CO₂ and DS18B20 substrate temperature monitoring have been removed from the Mushroom domain.)*

#### 9. Oyster Mushroom (*Pleurotus ostreatus*)
- **Scientific Name:** *Pleurotus ostreatus* (Jacq. ex Fr.) P. Kumm. (also *P. florida*, *P. sajor-caju*)
- **Strains:** Florida (white), Sajor-caju (grey), Ostreatus (pearl/blue), Djamor (pink).
- **Production Purpose:** Edible basidiomycete sporocarps; cultivated on uncomposted pasteurized straw, sawdust, or cotton waste.
- **Growth Stages:**
  1. Inoculation & Spawn Run (Vegetative colonization): 15 to 20 days.
  2. Pinhead Formation (Primordia induction): 3 to 5 days.
  3. Fruitbody Maturation & Flush Harvest: 4 to 6 days.
  4. Inter-flush Resting: 7 to 10 days (2 to 3 flushes total).
- **Biometric Environmental Standards (ICAR-DMR & Smart Cultivation Systems):**
  - Vegetative Spawn Run: Temperature 24.0°C to 28.0°C; Substrate Moisture 65% to 70%; Dark conditions (0 lux); High CO2 tolerated (>2,500 ppm).
  - Fruiting Phase: Temperature 18.0°C to 22.0°C (for *P. ostreatus*) or 22.0°C to 28.0°C (for *P. sajor-caju*); Relative Humidity **85% to 95% RH**; CO2 **<800 ppm** (elevated CO2 causes long stipes and tiny aborted caps); Light **800 to 1,200 lux** diffused photoperiod (12h/day).

#### 10. Button Mushroom (*Agaricus bisporus*)
- **Scientific Name:** *Agaricus bisporus* (J.E. Lange) Imbach
- **Strains:** White Button (U1, S-11, Horst U3), Brown Button (Portobello / Cremini).
- **Production Purpose:** Premium commercial fresh and canned mushroom production on composted wheat/paddy straw and horse manure.
- **Growth Stages:**
  1. Composting & Spawning: Day 0 to 14.
  2. Spawn Run: 12 to 14 days.
  3. Casing (Peat/spent compost application): 7 to 10 days.
  4. Pinhead Induction (Cold shock & fresh air venting): 3 to 5 days.
  5. Cropping / Flushing: 3 to 4 flushes across 4 to 6 weeks.
- **Biometric Environmental Standards (ICAR-DMR Guidelines):**
  - Spawn Run: Compost Temperature 23.0°C to 25.0°C; Compost Moisture 65% to 68%; Air Temp 22.0°C; CO2 5,000 to 10,000 ppm.
  - Casing & Pinning: Air Temp dropped to 14.0°C to 17.0°C; Relative Humidity 88% to 92% RH; CO2 lowered to 800–1,200 ppm via intense fresh air intake.
  - Cropping: Air Temp 15.0°C to 18.0°C; RH 85% to 90% RH; Light: completely dark (heterotrophic; no light required).

#### 11. Milky Mushroom (*Calocybe indica*)
- **Scientific Name:** *Calocybe indica* P&C (Purkayastha and Chandra)
- **Strains:** APK-2, CI-3, CI-4 (ICAR-DMR high-yielding white tropical strains).
- **Production Purpose:** Heat-tolerant tropical edible mushroom with long shelf life (3–5 days without refrigeration).
- **Growth Stages:** Spawn Run (15–20 days) -> Casing with soil (10–12 days) -> Pinning -> Harvest.
- **Biometric Environmental Standards (TNAU & ICAR-DMR Standards):**
  - Spawn Run: Temperature 28.0°C to 35.0°C; Substrate Moisture 60% to 65%; Dark.
  - Fruiting Phase: Temperature 30.0°C to 35.0°C (requires warm tropical conditions; fails below 25°C); Relative Humidity 80% to 85% RH; Light 400 to 600 lux diffused light for 8–10 hours; Moderate ventilation (CO2 1,000 to 1,500 ppm).

#### 12. Shiitake (*Lentinula edodes*)
- **Scientific Name:** *Lentinula edodes* (Berk.) Singer
- **Strains:** Warm-weather strains (L-26, CW), Cold-weather strains (L-12, Le-01).
- **Production Purpose:** High-value gourmet and medicinal mushroom grown on enriched hardwood sawdust blocks or natural oak logs.
- **Growth Stages:**
  1. Colonization & Spawn Run: 60 to 90 days.
  2. Block Browning / Coat Maturation: 20 to 30 days.
  3. Cold Soaking Shock: 12 to 24 hours at 10–14°C.
  4. Fruiting / Cropping: 7 to 10 days per flush.
- **Biometric Environmental Standards (ICAR-DMR & Commercial Cultivation Manuals):**
  - Spawn Run: Temperature 22.0°C to 25.0°C; Substrate Moisture 55% to 60%; Dark.
  - Fruiting: Temperature 16.0°C to 20.0°C; Relative Humidity 85% to 90% RH (tapered to 70% before harvest to prevent cap water-logging); CO2 <1,000 ppm; Light 500 to 1,000 lux (12h/day).

---

## 3. Extensible "Other / Custom Species" Schema

To ensure architectural modularity, the system design accommodates custom or emerging farm species (such as Pangasius, Quail, or Lion's Mane mushroom) without database refactoring. The polymorphic schema requires:

```json
{
  "species_id": "custom-uuid-v4",
  "domain": "aquaculture | poultry | mushroom",
  "common_name": "Farmer Defined Name",
  "scientific_name": "Taxonomic Binomial if verified, or null",
  "is_core_species": false,
  "growth_stages": [
    {
      "stage_name": "Brooding / Spawn Run / Nursery",
      "duration_days": 14,
      "temp_min_c": 24.0,
      "temp_optimal_c": 28.0,
      "temp_max_c": 32.0,
      "humidity_min_pct": 60.0,
      "humidity_optimal_pct": 70.0,
      "humidity_max_pct": 80.0,
      "primary_metric_name": "do_mgL | ammonia_ppm | co2_ppm",
      "primary_metric_min": 4.0,
      "primary_metric_optimal": 6.5,
      "primary_metric_max": 9.0
    }
  ],
  "notes": "Custom reference setpoints defined by farm operator"
}
```

---

## 4. Species-Wise Dataset Availability Matrix

The following matrix documents the empirical data status for all 12 target species based on verified workspace holdings and research findings.

```
+--------------------------------------------------------------------------------------------------------------------+
|                                    SPECIES DATASET AVAILABILITY MATRIX                                             |
+----+----------------------+--------------------+---------------------+---------------------------------------------+
| #  | Species Common Name  | Scientific Name    | Data Category       | Verified Asset / Evidence Location          |
+----+----------------------+--------------------+---------------------+---------------------------------------------+
| 1  | Tilapia              | *O. niloticus*     | Genuine Species Obs | `Data_Model_IoTMLCQ_2024.xlsx` (Colombia)   |
| 2  | Rohu                 | *Labeo rohita*     | Genuine Species Obs | `fwi-farm-data-india` (13,567 pond records) |
| 3  | Catla                | *Catla catla*      | Genuine Species Obs | `fwi-farm-data-india` (joint with Rohu)     |
| 4  | Common Carp          | *Cyprinus carpio*  | Broader Fish Class  | `fishpond_...2153.csv` & `WQD.xlsx` (FAO)   |
| 5  | Broiler Chicken      | *G. domesticus*    | Genuine Species Obs | `Environmental Monitoring...xlsx` (1,920 h) |
| 6  | Layer Chicken        | *G. domesticus*    | Genuine Species Obs | `Egg_Production.csv` (481 flock records)    |
| 7  | Country Chicken/Desi | *G. domesticus*    | Reference Norms Only| ICAR-DPR Breed Standards (pdonpoultry.org)  |
| 8  | Turkey               | *M. gallopavo*     | Reference Norms Only| ICAR-CARI Research Bulletins                |
| 9  | Oyster Mushroom      | *P. ostreatus*     | Genuine Species Obs | `Annotated Images` & `Sensor Data.rar`      |
| 10 | Button Mushroom      | *Agaricus bisporus*| Reference Norms Only| ICAR-DMR Standards (Compost/Casing limits)  |
| 11 | Milky Mushroom       | *Calocybe indica*  | Reference Norms Only| ICAR-DMR / TNAU Package of Practices        |
| 12 | Shiitake             | *Lentinula edodes* | Reference Norms Only| ICAR-DMR / Hardwood block guidelines        |
+----+----------------------+--------------------+---------------------+---------------------------------------------+
```

### Dataset Integrity Boundaries:
1. **Explicit Identification of Gaps:** Where genuine observational timeseries data is currently absent (Country Chicken, Turkey, Button Mushroom, Milky Mushroom, Shiitake), **no placeholder or borrowed data has been falsely relabelled**. Their operational thresholds are established strictly from published scientific reference standards.
2. **Simulation Boundary:** In Phase 2, any synthetic sensor data generated for demonstration will be explicitly designated with a flag (`is_simulated = true`) and kept completely separate from empirical machine learning training sets.
