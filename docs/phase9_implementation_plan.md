# Phase 9 Implementation Plan: AI/ML Validation and Prediction Improvements

**Project:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming  
**Document:** Phase 9 Implementation Plan  
**Target Directory:** `C:\Users\SOHAM\Desktop\EDI`  
**Date:** October 14, 2026  
**Status:** DRAFT — PRE-CODING SPECIFICATION  

---

## 1. Objective and Architectural Context

The goal of Phase 9 is to elevate the scientific validity, transparency, evaluation rigor, and honesty of the AI/ML pipeline in the existing system without rebuilding the application, changing the technology stack, or breaking Phase 1–8.1 functionality.

### Core Guiding Principles:
1. **Scientific Honesty Over High Scores:** Do not claim that a model has independent predictive capability when its target is deterministically derived from a threshold.
2. **Transparent Method Typing:** Explicitly classify every predictive engine into one of four distinct categories:
   - `direct_formula`: Analytical equations (e.g. NRC Poultry Temperature-Humidity Index).
   - `rule_based`: Deterministic, expert-reviewed bioclimatic envelopes (e.g. ICAR-DMR Solan mushroom guidelines).
   - `threshold_demo`: Supervised models trained on threshold-labeled datasets, explicitly identified as threshold screening demonstrations.
   - `trained_ml`: Supervised learning models trained on independently observed empirical ground truth.
   - `unavailable`: Transparent status when suitable empirical data or models do not exist.
3. **No Sensor Fabrication:** Never supply silent fallback values for unmeasured parameters (e.g. defaulting TDS to 350 mg/L or EC to 450 µS/cm). If required parameters are missing, return `insufficient_features`.
4. **Preservation of Existing Stack & APIs:** Backward compatibility for FastAPI endpoints, Pydantic response models, MySQL persistence, and the frontend JavaScript controllers.

---

## 2. Work Breakdown Structure

### Phase 9.1: Dataset Audit & Provenance Matrix (`docs/phase9_dataset_audit.md`)
- Complete audit of all tabular datasets used by the project:
  - Colombia Tilapia IoT 2024 (`Data_Model_IoTMLCQ_2024.xlsx`)
  - Zenodo Fishpond Degradation 2153 (`fishpond_dataset_multiclass_2153.csv`)
  - Mendeley Broiler Chicken Monitoring (`Environmental Monitoring Dataset for Broiler Chickens...xlsx`)
  - FWI India Farm Data (`water_quality.csv`)
  - WQD Mendeley dataset (`WQD.xlsx`) — Document physical temperature anomalies and rejection justification.
  - Senegal poultry dataset (`Data_poultry.xlsx`) — Document $N=22$ sample size limitation and rejection for mortality modeling.
  - Mushroom agronomic & scanned datasets — Document laboratory/botanical limitations.

### Phase 9.2: Target Leakage Audit & Pipeline Improvements
- **Tilapia Health Risk Classifier:**
  - Verify that `Health Status` is $100\%$ concordant with `water_temperature > 28.0°C`.
  - Reclassify method as `threshold_demo`.
  - Ensure evaluation report and model registry clearly explain this circularity.
- **Freshwater Fishpond Degradation Classifier:**
  - Verify that `class` is derived from `turbidity_NTU` intervals.
  - Reclassify method as `threshold_demo`.
  - Eliminate silent defaults (`tds_mgL=350.0`, `ec_uScm=450.0`, `orp_mV=320.0`) in `_evaluate_fishpond_model`. Require explicitly provided features or return `insufficient_features`.
- **Broiler Chicken Heat Stress:**
  - Verify that target categories are generated from the NRC THI formula.
  - Reclassify evaluation in `ai/prediction.py` as `direct_formula` (`method_type: "direct_formula"`), directly evaluating the NRC analytical formula.
  - Add explicit non-diagnostic disclaimer: "Bioclimatic heat stress screening indicator only; not a clinical or veterinary disease diagnosis."

### Phase 9.3: Mushroom Suitability Engine Verification
- Verify ICAR-DMR Solan stage-dependent ranges for Oyster, Button, Milky, and Shiitake mushrooms.
- Ensure missing optional features (`substrate_temperature`, `co2_ppm`, `substrate_moisture_index`) are clearly tracked in `missing_features` and `parameters_used`.
- Reaffirm that MQ-135 is treated as an uncalibrated relative air quality index (not verified $\text{CO}_2\text{ ppm}$) and substrate moisture is a relative $0\text{--}100$ index.

### Phase 9.4: Model Registry & Prediction API Schema Expansion
- Update `backend/app/schemas/prediction.py`:
  - Add `method_type: Optional[str]` (`direct_formula`, `rule_based`, `threshold_demo`, `trained_ml`, `unavailable`).
  - Add `evaluation_status: Optional[str]` (`evaluated`, `demonstration_only`, `provisional`, `unavailable`, `insufficient_features`).
  - Add `parameters_used: List[str]`.
  - Maintain 100% backward compatibility with `evaluation_type` and all existing fields.
- Update `ai/models/registry.json`:
  - Update `models` and `rule_engines` with explicit `method_type`, leakage audit findings, evaluation baselines, and parameter requirements.

### Phase 9.5: Automated Testing (`tests/test_phase9_ml_validation.py`)
- Test dataset loading and schema validation.
- Test leakage awareness and transparent method typing.
- Test no-fabrication rule for aquaculture sensor inputs.
- Test direct formula THI calculation and age-dependent brooding thresholds.
- Test mushroom rule engine missing parameter tracking.
- Test API schema backward compatibility and unsupported species responses.
- Rerun full test suite to guarantee 100% passing results without regressing Phases 1–8.1.

### Phase 9.6: Final Validation Report (`docs/phase9_ml_validation_report.md`)
- Comprehensive documentation of all findings, dataset audits, target leakage analyses, baseline comparisons, limitations, and test suite execution counts.

---

## 3. Execution Sequence & Stopping Boundary

1. Write `docs/phase9_dataset_audit.md`.
2. Update `backend/app/schemas/prediction.py` with expanded transparent fields.
3. Update `ai/prediction.py` to enforce honest method types and remove invented aquaculture sensor defaults.
4. Update `ai/models/registry.json` with updated metadata and leakage audit notes.
5. Create `tests/test_phase9_ml_validation.py` and run full pytest suite.
6. Check frontend dashboard rendering to verify method badge compatibility.
7. Generate `docs/phase9_ml_validation_report.md`.
8. STOP at Phase 9 boundary and await user approval before proceeding to Phase 10 or hardware integration.
