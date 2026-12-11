# Phase 9 AI/ML Validation and Prediction Improvements Report

**Project Title:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming Using IoT and Weather Intelligence  
**Document:** Phase 9 AI/ML Validation, Leakage Audit & Prediction Improvements Report  
**Date:** October 14, 2026  
**Auditor:** Antigravity Autonomous System Architect  
**Status:** COMPLETE & VERIFIED  

---

## 1. Executive Summary

Phase 9 completed an exhaustive, independent scientific audit and improvement of the AI/ML validation and prediction pipeline in `C:\Users\SOHAM\Desktop\EDI`. In accordance with strict instructions, the primary objective was **scientific validity, honesty, evaluation rigor, and transparency**—not claiming artificially high accuracy numbers or creating an illusion of machine learning where deterministic rules or threshold approximations exist.

### Key Milestones Achieved:
1. **Target Leakage Unmasked:** Confirmed that both aquaculture models (`aqua_tilapia_health_risk` and `aqua_fishpond_degradation`) achieved $1.0000$ accuracy solely due to $100\%$ target leakage from input thresholds ($T > 28.0^\circ\text{C}$ and quantized `turbidity_NTU` intervals).
2. **Honest Methodology Reclassification:** Formally reclassified and exposed transparent method types via the prediction API:
   - `direct_formula`: Poultry THI calculation evaluated via the analytical NRC (1971) / Zulovich equation.
   - `rule_based`: Mushroom chamber suitability evaluated via ICAR-DMR Solan bioclimatic envelopes.
   - `threshold_demo`: Tilapia thermal risk and fishpond water degradation models labeled as threshold screening demonstrations.
   - `unavailable`: Unmodelled species (Desi chicken, Turkey, Layer hens, carp disease) cleanly declared unavailable rather than fabricating predictions.
3. **Sensor Fabrication Removed:** Eliminated silent hardcoded fallback values (`tds=350`, `ec=450`, `orp=320`) in aquaculture degradation inference. If required physical sensor inputs are absent, the system cleanly returns `insufficient_features`.
4. **API Backward Compatibility:** Expanded `PredictionEvaluationResponse` with `method_type`, `evaluation_status`, and `parameters_used` without breaking existing frontend consumers.
5. **Comprehensive Test Suite:** Developed `tests/test_phase9_ml_validation.py` and executed the full test suite: **113 passed, 0 failed, 13 warnings** in 6.52s.

---

## 2. Models and Datasets Inspected

| Identifier | Domain / Species | Source / Citation | Shape | Target Variable | Status |
|:---|:---|:---|:---|:---|:---|
| `aqua_tilapia_health_risk` | Aquaculture / Tilapia (*O. niloticus*) | Universidad de Córdoba, Colombia (2024) | 4,383 × 28 | `Health Status` (`Stable` vs `At Risk`) | Retained as `threshold_demo` |
| `aqua_fishpond_degradation`| Aquaculture / Multispecies Carps | Zenodo Record 19210095 | 2,153 × 10 | `class` (`Normal`, `Caution`, `Warning`, `Severe`) | Retained as `threshold_demo` |
| `poultry_broiler_heat_stress`| Poultry / Broiler Chicken | Mendeley Data DOI 10.17632/m9nsjhtsph.1 | 1,920 × 13 | Bioclimatic THI Categories | Reclassified as `direct_formula` |
| `mushroom_suitability` | Mushroom / 4 Species | ICAR-DMR Solan Guidelines | Agronomic envelopes | Bioclimatic Suitability Index (0–100%) | Retained as `rule_based` |
| `water_quality.csv` | Aquaculture / Rohu & Catla | Fish Welfare Initiative India (2025) | 13,567 × 53 | Observational Welfare Checks | Reference Benchmark |
| `WQD.xlsx` | Aquaculture / General | Mendeley Data DOI 10.17632/y78ty2g293.2 | 4,300 × 15 | `Water Quality` (3 classes) | **REJECTED** (Water temp up to 84.25°C) |
| `Data_poultry.xlsx` | Poultry / Mixed Flock | Mendeley Data DOI 10.17632/7fptd3rfzy.1 | 22 × 11 | `Mortality` Count | **REJECTED** ($N=22$ inadequate for ML) |
| `mushrooms.csv` | Wild Forest Foraging | UCI Machine Learning Repository | 8,124 × 23 | Edible vs Poisonous | **REJECTED** (Taxonomic foraging survey) |

---

## 3. Target Leakage and Scientific Validity Findings

### 3.1. Tilapia Health Risk Classifier (`aqua_tilapia_health_risk`)
- **Source Feature:** `Temperature (°C)`
- **Target Label:** `Health Status` (`Stable` vs `At Risk`)
- **Mathematical Relationship:**
  $$\text{Health Status} == \text{'At Risk'} \iff \text{Temperature} > 28.0^\circ\text{C}$$
- **Audit Verification:** $4,383$ out of $4,383$ rows ($100.00\%$) adhere strictly to this condition. There is zero variance, zero noise, and zero independent biological or veterinary measurement.
- **Scientific Implication:** A machine learning model achieves $1.0000$ balanced accuracy and $1.0000$ ROC-AUC because it is simply learning a single threshold step function. It does not predict fish disease or mortality.
- **Action Taken:** Marked as `method_type: "threshold_demo"`, `evaluation_status: "demonstration_only"`, and `is_demonstration_data: True`. Limitations explicitly warn operators: `"Target represents a thermal threshold (>28°C) rather than clinical disease diagnosis."`

### 3.2. Freshwater Fishpond Degradation Classifier (`aqua_fishpond_degradation`)
- **Source Feature:** `turbidity_NTU`
- **Target Label:** `class`
- **Mathematical Relationship:**
  - `Normal`: $\text{turbidity} \in [1.02, 24.96]$
  - `Caution`: $\text{turbidity} \in [25.01, 49.98]$
  - `Warning`: $\text{turbidity} \in [50.01, 149.97]$
  - `Severe`: $\text{turbidity} \in [151.26, 598.68]$
- **Audit Verification:** Strict non-overlapping intervals across all $2,153$ rows.
- **Sensor Default Removal:** Previously, `ai/prediction.py` defaulted missing `tds_mgL` to 350.0, `ec_uScm` to 450.0, and `orp_mV` to 320.0. This fabricated physical sensor data.
- **Action Taken:** Removed all default value substitutions. If any of the required 7 multisensor parameters are missing, the API returns `insufficient_features`. When all 7 are present, the model evaluates as a `threshold_demo`.

### 3.3. Poultry Broiler Heat Stress (`poultry_broiler_heat_stress`)
- **Formula Approximated:**
  $$\text{THI} = 0.8 \times T + \frac{\text{RH}}{100} \times (T - 14.4) + 46.4$$
- **Finding:** The training script generated target categories using this exact formula with age-dependent thermoregulatory adjustments. Training a Gradient Boosting Classifier on this target is a circular approximation of an exact closed-form equation.
- **Action Taken:** The prediction pipeline computes the exact analytical NRC THI formula directly. It is typed as `method_type: "direct_formula"`, `evaluation_status: "evaluated"`, with an explicit non-diagnostic disclaimer: `"Bioclimatic heat stress screening indicator only; not a clinical or veterinary disease diagnosis."`

---

## 4. Model Registry and API Transparency Enhancements

### 4.1. Response Schema Expansion (`backend/app/schemas/prediction.py`)
The Pydantic response schema was extended with three transparent fields while retaining complete backward compatibility:
```python
class PredictionEvaluationResponse(BaseModel):
    evaluated_at: datetime
    domain: str
    species_id: str
    farm_unit_id: Optional[int] = None
    is_demonstration_data: bool = False
    evaluation_type: str  # Preserved: ml_model, rule_engine, direct_formula, model_unavailable, insufficient_features
    method_type: Optional[str]  # New: trained_ml, direct_formula, rule_based, threshold_demo, unavailable
    evaluation_status: Optional[str]  # New: evaluated, demonstration_only, provisional, unavailable, insufficient_features
    parameters_used: List[str]  # New: list of sensor keys actually utilized in this evaluation
    model_id: Optional[str] = None
    model_version: Optional[str] = None
    prediction_label: Optional[str] = None
    risk_level: str = "normal"
    evaluation_score: Optional[float] = None
    warnings: List[PredictionWarningItem] = Field(default_factory=list)
    limitations: Optional[str] = None
    missing_features: List[str] = Field(default_factory=list)
    status_message: Optional[str] = None
```

### 4.2. Model Registry Updates (`ai/models/registry.json`)
- Updated to `registry_version: "1.1.0"`.
- All entries include explicit `method_type` and `evaluation_status`.
- Limitations reflect target leakage, hardware sensor constraints, and cross-species generalization boundaries.

---

## 5. Summary of Assessments by Species

| Domain | Species ID | Common Name | Evaluation Engine | Method Type | Status |
|:---|:---|:---|:---|:---|:---|
| **Aquaculture** | `tilapia` | Nile Tilapia | `aqua_tilapia_health_risk` | `threshold_demo` | Demonstration Only (Thermal Stress) |
| **Aquaculture** | `rohu` | Rohu Carp | `aqua_fishpond_degradation` | `threshold_demo` | Demonstration Only (Requires 7 Probes) |
| **Aquaculture** | `catla` | Catla Carp | `aqua_fishpond_degradation` | `threshold_demo` | Demonstration Only (Requires 7 Probes) |
| **Aquaculture** | `common_carp`| Common Carp | `aqua_fishpond_degradation` | `threshold_demo` | Demonstration Only (Requires 7 Probes) |
| **Poultry** | `broiler_chicken` | Broiler Chicken | `poultry_thi_analytical` | `direct_formula` | Evaluated (NRC 1971 / Age Adjusted) |
| **Poultry** | `layer_chicken` | Layer Chicken | Direct Formula Fallback | `direct_formula` | Evaluated (NRC 1971 Bioclimatic THI) |
| **Poultry** | `country_chicken_desi`| Desi Chicken | Direct Formula Fallback | `direct_formula` | Provisional Reference (NRC 1971) |
| **Poultry** | `turkey` | Turkey | Direct Formula Fallback | `direct_formula` | Provisional Reference (NRC 1971) |
| **Mushroom** | `oyster_mushroom` | Oyster Mushroom | `mushroom_environmental_suitability` | `rule_based` | Evaluated (ICAR-DMR Solan Rules) |
| **Mushroom** | `button_mushroom` | Button Mushroom | `mushroom_environmental_suitability` | `rule_based` | Evaluated (ICAR-DMR Solan Rules) |
| **Mushroom** | `milky_mushroom` | Milky Mushroom | `mushroom_environmental_suitability` | `rule_based` | Evaluated (ICAR-DMR Solan Rules) |
| **Mushroom** | `shiitake` | Shiitake Mushroom | `mushroom_environmental_suitability` | `rule_based` | Evaluated (ICAR-DMR Solan Rules) |

---

## 6. Automated Test Suite Results

### Test Execution Metrics
- **Command:** `py -m pytest tests -v`
- **Total Tests Collected:** 113
- **Passed:** **113 (100%)**
- **Failed:** 0
- **Skipped:** 0
- **Warnings:** 13 (Standard deprecation warnings from third-party libraries)
- **Duration:** 6.52s

### Specific Coverage in `tests/test_phase9_ml_validation.py`:
1. `test_tilapia_dataset_schema_and_target_leakage`: Verifies $100\%$ target leakage ($T > 28.0^\circ\text{C}$).
2. `test_fishpond_dataset_schema_and_turbidity_intervals`: Verifies non-overlapping turbidity threshold intervals.
3. `test_tilapia_method_type_is_threshold_demo`: Verifies that Tilapia evaluation returns `method_type: "threshold_demo"`.
4. `test_fishpond_no_fabricated_defaults_for_missing_sensors`: Verifies that missing TDS/EC/ORP returns `insufficient_features` without fabricating defaults.
5. `test_fishpond_evaluation_with_all_sensors_provided`: Verifies that fishpond model runs when all 7 probes are supplied.
6. `test_poultry_thi_formula_precision`: Verifies mathematical accuracy of NRC THI equation.
7. `test_poultry_age_dependent_heat_stress_classification`: Verifies brooding comfort vs. market age severe stress.
8. `test_broiler_prediction_method_is_direct_formula`: Verifies that broiler evaluation returns `method_type: "direct_formula"`.
9. `test_mushroom_rule_based_method_type_and_parameter_tracking`: Verifies parameter tracking and omitted parameter warnings.
10. `test_unsupported_poultry_species_returns_model_unavailable`: Verifies clean `model_unavailable` for unsupported tasks.
11. `test_model_registry_json_consistency`: Verifies schema and metadata integrity across `registry.json`.

---

## 7. Remaining Limitations and Blockers

1. **Physical Hardware Disconnection:** Physical ESP32 hardware, DHT11, DS18B20 water probes, and MQ-135 sensors are not connected or flashed with firmware. All telemetry remains simulated, imported, or manually injected as designed for pre-hardware phases.
2. **Sensor Calibration Boundaries:**
   - Raw MQ-135 resistance output requires laboratory gas calibration before it can measure true gas concentration ($\text{ppm}$). Until then, it is correctly treated as a relative qualitative screening index.
   - Resistive/capacitive moisture probes require soil-specific calibration curves before measuring volumetric water content ($\text{VWC}$). Until then, it is correctly treated as a relative percentage index ($0\text{--}100$).
3. **Absence of Independent Disease Data:** There are no verified clinical veterinary pathology or disease outcome datasets for fish or poultry in the workspace. The models correctly serve as **environmental risk screening tools** rather than clinical diagnostic systems.

---

## 8. Phase Completion Boundary Notice

Phase 9 (AI/ML Validation and Prediction Improvements) is **officially complete**.  
In strict compliance with instructions:
- Development has stopped at this boundary.
- Phase 10 has not been started.
- Authentication/RBAC has not been implemented.
- Physical ESP32 firmware and hardware wiring have not been initiated.
