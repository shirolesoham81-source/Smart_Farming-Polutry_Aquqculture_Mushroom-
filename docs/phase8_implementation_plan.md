# Phase 8 — Implementation Plan: Advanced Dashboard & Feature Completion

**Project Title:** AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming Using IoT and Weather Intelligence  
**Document Type:** Phase 8 Implementation & Architecture Plan  
**Target:** Advanced Dashboard, Historical Telemetry Trends, Actionable Alerts, Weather Differential, and Species Insights  
**Phase:** Phase 8  
**Date:** 2026-10-14  

---

## 1. Objectives & Scope

The objective of Phase 8 is to complete the multi-domain monitoring dashboard capabilities across Aquaculture, Poultry, and Mushroom farming by providing:
1. **Interactive Historical Trends:** True historical telemetry queries (`GET /api/v1/telemetry/history`) with multi-range selection (`1h`, `24h`, `7d`, `30d`), parameter-specific series, empty/loading/error states, and clear visual differentiation between hardware-recorded and simulated observations.
2. **Actionable Alerts & Explanations:** Clean, deduplicated, and acknowledgeable alerts across all 12 species citing documented reference standards (FAO, ICAR, NRC), explaining *why* the condition matters, and offering practical corrective interventions (aeration, ventilation, misting).
3. **12-Species Dashboard Insights & Methodological Transparency:** Seamless species switching with dynamic updates to parameters, lifecycle stages, thresholds, and honest prediction method labels (`Direct Formula`, `Rule Engine`, `Threshold Demo`, `Model Unavailable`).
4. **Thermodynamic Weather Comparison:** Integration of `GET /api/v1/weather/differential` displaying real-time indoor vs outdoor temperature and humidity gradients, cooling potential, and domain-specific management advice.
5. **Dashboard Usability & Mobile Responsiveness:** Enhanced loading states, graceful error handling, responsive canvas resizing, and accessible UI controls.
6. **Strict Verification & Regression Testing:** Comprehensive automated test coverage validating new endpoints, parameter filtering, alert mechanics, and weather differentials.

### Explicit Phase Boundaries:
- **NO Physical Hardware Integration:** No ESP32 firmware development, pin mapping, or physical wiring.
- **NO User Authentication / RBAC:** Preserving the existing open dashboard and `X-API-Key` machine-to-machine ingestion model.
- **NO Framework Re-writes:** Strictly preserving HTML5, Vanilla CSS3, Vanilla ES6 JavaScript, and Chart.js.

---

## 2. Architectural Design & Component Plan

### 2.1 Backend Architecture Enhancements

#### Telemetry History Endpoint (`GET /api/v1/telemetry/history`)
- The current implementation in `backend/app/api/v1/endpoints/telemetry.py` and `backend/app/repositories/telemetry_repository.py` already supports:
  - `farm_unit_id` (optional int)
  - `species_id` (optional str)
  - `parameter_id` (optional str)
  - `start_time` and `end_time` (ISO-8601 datetimes)
  - `limit` (up to 1000) and `offset`
- **Enhancement Needed:**
  - Verify that when `parameter_id` is omitted, all parameters for the species within the date range are returned in chronological order.
  - In `TelemetryRepository.get_history()`, ensure timestamp filtering works robustly across MySQL and in-memory fallback.
  - Support a convenience endpoint or query mode to fetch recent timeseries grouped by parameter or return recent trend summaries.

#### Poultry THI Calculation & History
- In Poultry, Temperature-Humidity Index (THI) is a derived bioclimatic metric calculated using the NRC / Zulovich & DeShazer equation:
  $$\text{THI} = 0.8 \times T + \left(\frac{RH}{100}\right) \times (T - 14.4) + 46.4$$
- The system will calculate and display THI as a distinct, labeled calculated series, separate from raw sensor metrics, ensuring complete scientific honesty.

#### Weather Differential Integration
- `GET /api/v1/weather/differential`:
  - Already accepts `indoor_temp`, `indoor_rh`, `latitude`, `longitude`.
  - Returns `temperature_differential_c`, `humidity_differential_pct`, `cooling_potential`, `cooling_status`, `ventilation_recommendation`.
  - Frontend will automatically feed the latest indoor/pond temperature and humidity for the active species to this endpoint to render thermodynamic comparisons.

---

### 2.2 Frontend Architecture & UI Plan

#### 1. Time Range Selector & Historical Chart Manager (`frontend/js/charts.js`)
- Add a dedicated `renderHistoricalChart(canvasId, options)` method to `FarmChartsManager`:
  - Accepts historical timeseries data retrieved from `FarmAPI.getTelemetryHistory()`.
  - Groups records by `parameter_id`.
  - Supports domain-specific series:
    - **Aquaculture:** Primary: `water_temperature` (°C); Secondary: `dissolved_oxygen` (mg/L, if present in data).
    - **Poultry:** Primary: `indoor_temperature` (°C); Secondary: `relative_humidity` (%); Derived: `thi_index` (calculated THI).
    - **Mushroom:** Primary: `indoor_temperature` (°C); Secondary: `relative_humidity` (%); Tertiary: `substrate_moisture_index` (0–100 index).
  - Visual distinction: Hardware points render solid lines (`#10b981`); simulated points render dashed lines (`#22d3ee`).
  - Tooltip shows exact timestamp, value, unit, and data source (`[Hardware]` vs `[Simulation]`).
  - Empty state overlay: Shows when `total_count === 0` with a clean prompt.
  - Loading spinner overlay: Shows during asynchronous fetch.
  - Error state overlay: Shows readable error with retry button.

#### 2. Domain Dashboard HTML Updates (`aquaculture.html`, `poultry.html`, `mushroom.html`)
- **Chart Card Header:**
  - Add range filter button group: `[1 Hour]`, `[24 Hours]`, `[7 Days]`, `[30 Days]`.
  - Add indicator pill: `Showing: Historical Timeseries (Persistent MySQL)`.
- **Weather Widget:**
  - Add "Thermodynamic Indoor-Outdoor Differential" panel displaying:
    - $\Delta T$ (Indoor vs Outdoor Temp) and $\Delta RH$ (Indoor vs Outdoor Humidity).
    - Cooling potential & domain-specific ventilation advice.
    - Weather source pill (`Live Open-Meteo`, `Cached Open-Meteo [Xs old]`, or `Offline Mock`).
- **Alerts & Recommendations Panel:**
  - Enhance `aiInsightsBody` to present:
    - Method badge (`Direct Formula`, `Rule Engine`, `Threshold Demo`, or `Model Unavailable`).
    - Active alerts list with severity tags (`NORMAL`, `WARNING`, `CRITICAL`), parameter value, reference threshold, impact explanation, actionable remediation, and an "Acknowledge" button.
    - Deduplication: continuously active alerts will not generate repeated UI rows.

#### 3. Controller Updates (`frontend/js/dashboard.js`)
- `initDomainPage()`:
  - Wire time-range selector button events (`1h`, `24h`, `7d`, `30d`).
  - Update `loadHistoricalTrends(speciesId, range)` fetching from `FarmAPI.getTelemetryHistory()`.
  - Update `refreshWeatherWidget()` to call `FarmAPI.getWeatherDifferential()` using latest indoor metrics.
  - Implement alert acknowledgment tracking in session state.

---

## 3. Implementation Steps

1. **Backend Verification & Validation:**
   - Verify `GET /api/v1/telemetry/history` with time range filters and ensure deterministic pagination and ordering.
   - Add test cases in `tests/test_phase8_dashboard_completion.py`.
2. **Frontend Charting Enhancements (`frontend/js/charts.js`):**
   - Implement historical timeseries ingestion and rendering.
   - Add support for calculated THI in poultry and moisture index in mushroom.
   - Add loading, empty, and error state transitions.
3. **Frontend API Client Enhancements (`frontend/js/api.js`):**
   - Add `getWeatherDifferential(indoorTemp, indoorRh, lat, lon)`.
   - Add helper for computing time range ISO strings (`1h`, `24h`, `7d`, `30d`).
4. **Dashboard Controller Logic (`frontend/js/dashboard.js`):**
   - Implement `selectedTimeRange` state (defaulting to `24h`).
   - Implement `refreshHistoricalTrends()` triggered on species change and range button click.
   - Implement indoor-outdoor differential rendering in weather widget.
   - Implement deduplicated, explainable alert rendering with acknowledgment.
5. **Dashboard Markup Updates (`aquaculture.html`, `poultry.html`, `mushroom.html`):**
   - Insert range selector pills on chart card headers.
   - Add thermodynamic differential container into weather widgets.
   - Style alert cards with distinct critical warning banners.
6. **Automated Testing Suite:**
   - Create `tests/test_phase8_dashboard_completion.py` testing historical range queries, empty states, poultry THI calculations, alert structures, and weather differential endpoints.
   - Run complete suite (`py -m pytest tests -v`) verifying 100% pass rate.
7. **Documentation & Reporting:**
   - Generate `docs/phase8_dashboard_completion_report.md`.
   - Update `README.md` test metrics and status.

---

## 4. Verification Checklist & Success Criteria

- [ ] All 3 domain dashboards query and render real stored records from `GET /api/v1/telemetry/history`.
- [ ] Time range buttons (`1h`, `24h`, `7d`, `30d`) function seamlessly without page reload.
- [ ] Empty state renders when no data exists for a given species and time range.
- [ ] Loading state renders smoothly during API fetch.
- [ ] Poultry dashboard displays calculated THI distinct from raw sensor temperature.
- [ ] Mushroom dashboard displays Substrate Moisture Index as an uncalibrated relative metric (0–100).
- [ ] Alerts include severity, parameter, observed value, threshold, impact, and action.
- [ ] Critical alerts are visually distinguished.
- [ ] Weather differential displays $\Delta T$ and $\Delta RH$ with domain-specific ventilation recommendations.
- [ ] Zero unhandled JavaScript errors in browser console.
- [ ] 100% automated test pass rate across the entire repository.
- [ ] MySQL persistence survives restart and reports `persistent_mysql`.
- [ ] No physical hardware or ESP32 integration initiated.
