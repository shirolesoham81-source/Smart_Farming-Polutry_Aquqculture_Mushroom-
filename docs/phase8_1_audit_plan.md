# Phase 8.1 — Independent Verification and Reliability Audit Plan

**Project Title:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming Using IoT and Weather Intelligence  
**Document Type:** Independent Verification, Reliability Audit & Defect Elimination Plan  
**Phase:** Phase 8.1 Audit & Software Stabilization  
**Date:** 2026-10-14  
**Audit Author:** Independent Senior Verification Engineer & Software Auditor  
**Status:** IN PROGRESS (Planning & Investigation Baseline)  

---

## 1. Audit Context & Objectives

The primary objective of Phase 8.1 is to conduct an exhaustive, independent verification audit of the features implemented in Phase 8:
- Interactive historical timeseries trends with selectable ranges (`1h`, `24h`, `7d`, `30d`).
- Actionable alert notifications, deduplication, and browser-local operator acknowledgments.
- Transparent species insights and assessment methodology labeling across all 12 catalogue species.
- Thermodynamic indoor-outdoor microclimate weather differential analysis.
- MySQL 8.0 persistence, API security posture, and zero-leakage sensor provenance.

**Absolute Audit Principle:** The auditor does not accept prior completion claims at face value merely because 101 automated tests previously passed. Every behavior, contract, edge case, and scientific boundary will be verified against actual code, HTTP responses, database records, and browser rendering.

---

## 2. Strict Rules of Engagement

1. **Software-Only Boundary:** Zero physical hardware integration, ESP32 firmware development, pin mapping, or physical wiring is permitted.
2. **Preserve Existing Architecture:** Do not rebuild the project or replace the fixed stack (Vanilla HTML5/CSS3/JavaScript, Chart.js, FastAPI, MySQL 8.0).
3. **Scientific & Provenance Integrity:** Never fabricate sensor readings, weather data, citations, or machine learning capabilities.
4. **No Destructive Database Changes:** Reverification of MySQL persistence must be strictly non-destructive.
5. **No Test Weakening:** Tests must not be modified or assertions softened merely to obtain green test runs.
6. **Defect-Driven Fixing Policy:** Only confirmed, demonstrably present defects will be corrected using minimal, surgical edits followed by immediate regression re-testing.

---

## 3. Systematic Audit Areas & Inspection Matrix

### Audit A: Historical Charts & Timeseries Integrity
- **Time Boundary Verification:** Verify `computeTimeRangeDates(rangeKey)` produces strictly accurate UTC ISO-8601 timestamps without off-by-one errors or negative intervals.
- **Domain & Species Isolation:** Confirm `GET /api/v1/telemetry/history` queries strictly filter by `species_id` and domain-relevant parameters, ensuring no cross-contamination between species or farm units.
- **Null Value Handling:** Ensure missing sensor timestamps remain `null` or empty rather than being rendered as zero readings.
- **Chart.js Lifecycle & Memory Safety:** Verify `FarmChartsManager.destroy(canvasId)` properly tears down chart instances and disconnects listeners before recreating canvas views.
- **Hardware vs Simulation Provenance:** Confirm visual styling (solid vs dashed lines, tooltip badges) strictly reflects `is_simulated` and `source_type` from database records.

### Audit B: Alert Logic, Deduplication & Local Acknowledgement
- **Input Sanitization:** Confirm alerts are evaluated only from valid, finite, numerical sensor readings. `NaN`, `null`, and out-of-range inputs must not trigger phantom alerts.
- **Clarity & Actionability:** Check that each alert includes triggering parameter, observed value, physical unit, threshold envelope, biological explanation, and actionable corrective steps.
- **Deduplication Verification:** Verify active warnings are deduplicated by `parameter_condition_severity` to avoid interface clutter while preserving genuinely distinct concurrent alerts.
- **Acknowledgement Boundary:** Confirm operator acknowledgment is explicitly scoped as browser-local state (`localStorage`), not misrepresented as a MySQL-persisted state or a biological cure of the underlying environmental hazard.
- **Corrupted Storage Resilience:** Ensure malformed or invalid `localStorage` JSON does not break dashboard initialization.

### Audit C: Scientific Honesty & Physical Sensor Rig Capabilities
- **Physical Hardware Rig Isolation:** The physical development rig consists of:
  - ESP32 MCU
  - DHT11 sensor (air temperature / relative humidity)
  - DS18B20 waterproof probe (water / substrate core temperature)
  - Substrate moisture fork probe (analog resistance count)
  - MQ-135 MOS gas sensor (analog gas resistance ratio)
- **Sensor Labeling Honesty:**
  - Uncalibrated MQ-135 readings must NEVER be presented as true physical $NH_3$ or $CO_2$ in ppm.
  - Substrate moisture must be presented as a relative 0–100 index, never as calibrated volumetric water content (% VWC).
  - pH, dissolved oxygen, and turbidity must never be labeled as live physical hardware measurements unless verified telemetry with authentic hardware provenance exists.
- **Methodology Transparency:**
  - Poultry THI must be labeled as `Direct Formula: THI Index (NRC)` and explicitly defined as an environmental screening tool, not a veterinary diagnosis.
  - Mushroom suitability must be labeled as a `Rule-Based Assessment (ICAR-DMR Bioclimatic Engine)`, never as trained machine learning.
  - Fish models (`aqua_tilapia_health_risk`, `aqua_fishpond_degradation`) must be transparently designated as `Threshold/Demo Model`.
  - Species lacking empirical training datasets must strictly maintain `model_unavailable`.

### Audit D: Species Coverage & Reference Integrity
- Verify all 12 core species across Aquaculture, Poultry, and Mushroom domains.
- Ensure switching species updates profile drawers, biological growth stages, threshold tables, and historical trends without stale leakage.
- Confirm empty states render properly when selecting species with zero telemetry.
- Document any provisional or literature-assumed thresholds.

### Audit E: Weather Intelligence & Thermodynamic Differential
- Verify Open-Meteo live client, caching mechanism (30-min TTL), and offline mock diurnal generator.
- Check stale indicator (`is_stale`) and cache age display (`cache_age_seconds`).
- Validate thermodynamic differential formulas ($\Delta T$, $\Delta RH$, cooling potential, ventilation guidance).
- Verify graceful fallback when indoor telemetry or outdoor weather is partially or wholly missing.

### Audit F: MySQL Persistence & API Security Controls
- Confirm health check accurately reports `persistent_mysql` vs `ephemeral_memory`.
- Perform non-destructive telemetry persistence verification.
- Confirm Phase 7 security headers (`nosniff`, `SAMEORIGIN`, `Referrer-Policy`) and `X-API-Key` ingestion authentication remain fully functional.
- Ensure error responses never expose credentials, SQL internals, or stack traces.

### Audit G: Comprehensive Testing & UI Inspection
- Execute `py -m pytest tests -v` and record exact counts.
- Run `node --check` syntax validation across all frontend scripts.
- Perform live browser inspections on root, aquaculture, poultry, and mushroom dashboards.

---

## 4. Defect Correction Protocol

1. Record reproduction steps and root cause in audit notes.
2. Formulate minimal surgical patch preserving backward compatibility.
3. Add or update focused regression test.
4. Execute focused test to confirm resolution.
5. Execute full test suite to guarantee zero collateral regressions.
6. Compile comprehensive findings in `docs/phase8_1_verification_audit_report.md`.
