/**
 * ==============================================================================
 * FarmAPI Client - Reusable REST API Client for Agriculture Monitoring System
 * ==============================================================================
 * Connects directly to FastAPI backend v1 endpoints:
 * - /api/v1/health
 * - /api/v1/domains
 * - /api/v1/species
 * - /api/v1/species/{species_id}
 * - /api/v1/telemetry/latest
 * - /api/v1/telemetry (POST)
 * - /api/v1/weather/current
 * - /api/v1/dashboard/summary
 */

class FarmAPIClient {
  constructor(baseUrl = "/api/v1", timeoutMs = 8000) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.timeoutMs = timeoutMs;
    this.isOnline = null;
    this.listeners = {
      statusChange: [],
    };
  }

  /**
   * Register event listener (e.g. 'statusChange')
   */
  on(event, callback) {
    if (this.listeners[event]) {
      this.listeners[event].push(callback);
    }
  }

  /**
   * Internal status change dispatcher
   */
  _setStatus(online, details = null) {
    if (this.isOnline !== online) {
      this.isOnline = online;
      this.listeners.statusChange.forEach((cb) => cb(online, details));
    }
  }

  /**
   * Core fetch wrapper with timeout, JSON parsing, and unified error handling
   */
  async _request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), this.timeoutMs);

    const config = {
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...options.headers,
      },
      signal: controller.signal,
      ...options,
    };

    try {
      const response = await fetch(url, config);
      clearTimeout(timeoutId);

      const contentType = response.headers.get("content-type") || "";
      let data = null;
      if (contentType.includes("application/json")) {
        data = await response.json();
      } else {
        const text = await response.text();
        data = { raw: text };
      }

      if (!response.ok) {
        const errorMsg = data?.detail || data?.error || `HTTP ${response.status}: ${response.statusText}`;
        const err = new Error(errorMsg);
        err.status = response.status;
        err.data = data;
        throw err;
      }

      this._setStatus(true, { endpoint, status: response.status });
      return data;
    } catch (err) {
      clearTimeout(timeoutId);

      if (err.name === "AbortError") {
        this._setStatus(false, { error: "Request timed out", endpoint });
        const timeoutErr = new Error(`Request timed out after ${this.timeoutMs}ms: ${endpoint}`);
        timeoutErr.isTimeout = true;
        throw timeoutErr;
      }

      // If it's a network/fetch failure
      if (!err.status) {
        this._setStatus(false, { error: err.message, endpoint });
      }

      throw err;
    }
  }

  /**
   * Check system health and database connectivity
   * GET /api/v1/health
   */
  async getHealth() {
    return this._request("/health");
  }

  /**
   * List all registered farming domains
   * GET /api/v1/domains
   */
  async getDomains() {
    const res = await this._request("/domains");
    return res.data || [];
  }

  /**
   * List species, optionally filtered by domain
   * GET /api/v1/species?domain={domainCode}
   */
  async getSpecies(domainCode = null) {
    let endpoint = "/species";
    if (domainCode) {
      endpoint += `?domain=${encodeURIComponent(domainCode)}`;
    }
    const res = await this._request(endpoint);
    return res.data || [];
  }

  /**
   * Get detailed species biology, lifecycle stages, and threshold provenance
   * GET /api/v1/species/{species_id}
   */
  async getSpeciesDetail(speciesId) {
    if (!speciesId) throw new Error("speciesId is required");
    const res = await this._request(`/species/${encodeURIComponent(speciesId)}`);
    return res.data;
  }

  /**
   * Retrieve latest recorded telemetry readings
   * GET /api/v1/telemetry/latest?farm_unit_id={id}&species_id={slug}
   */
  async getLatestTelemetry(farmUnitId = null, speciesId = null) {
    const params = new URLSearchParams();
    if (farmUnitId !== null && farmUnitId !== undefined) {
      params.append("farm_unit_id", farmUnitId);
    }
    if (speciesId) {
      params.append("species_id", speciesId);
    }
    const qs = params.toString();
    const endpoint = `/telemetry/latest${qs ? `?${qs}` : ""}`;
    const res = await this._request(endpoint);
    return res.data || { readings: [], total_parameters: 0 };
  }

  /**
   * Ingest sensor readings payload
   * POST /api/v1/telemetry
   */
  async ingestTelemetry(payload, apiKey = null) {
    const headers = {};
    if (apiKey) {
      headers["X-API-Key"] = apiKey;
    }
    return this._request("/telemetry", {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
    });
  }

  /**
   * Retrieve outdoor weather conditions
   * GET /api/v1/weather/current?latitude={lat}&longitude={lon}&farm_unit_id={id}
   */
  async getCurrentWeather(latitude = 16.7107, longitude = 81.0952, farmUnitId = null) {
    const params = new URLSearchParams({
      latitude: latitude.toString(),
      longitude: longitude.toString(),
    });
    if (farmUnitId !== null && farmUnitId !== undefined) {
      params.append("farm_unit_id", farmUnitId);
    }
    const res = await this._request(`/weather/current?${params.toString()}`);
    return res.data;
  }

  /**
   * Retrieve thermodynamic microclimate gradient between indoor farm and outdoor ambient weather
   * GET /api/v1/weather/differential
   */
  async getWeatherDifferential(indoorTemp = null, indoorRh = null, latitude = 16.7107, longitude = 81.0952) {
    const params = new URLSearchParams({
      latitude: latitude.toString(),
      longitude: longitude.toString(),
    });
    if (indoorTemp !== null && indoorTemp !== undefined && !isNaN(Number(indoorTemp))) {
      params.append("indoor_temp", Number(indoorTemp).toString());
    }
    if (indoorRh !== null && indoorRh !== undefined && !isNaN(Number(indoorRh))) {
      params.append("indoor_rh", Number(indoorRh).toString());
    }
    const res = await this._request(`/weather/differential?${params.toString()}`);
    return res.data;
  }

  /**
   * Utility to compute start and end timestamps for a selected time range key
   * Supported keys: '1h', '24h', '7d', '30d'
   */
  computeTimeRangeDates(rangeKey = "24h") {
    const now = new Date();
    const start = new Date(now.getTime());
    switch (rangeKey) {
      case "1h":
        start.setHours(start.getHours() - 1);
        break;
      case "24h":
        start.setHours(start.getHours() - 24);
        break;
      case "7d":
        start.setDate(start.getDate() - 7);
        break;
      case "30d":
        start.setDate(start.getDate() - 30);
        break;
      default:
        start.setHours(start.getHours() - 24);
        break;
    }
    return { startTime: start, endTime: now };
  }

  /**
   * Retrieve historical timeseries telemetry readings
   * GET /api/v1/telemetry/history
   */
  async getTelemetryHistory(options = {}) {
    const { farmUnitId, speciesId, parameterId, startTime, endTime, limit = 100, offset = 0 } = options;
    const params = new URLSearchParams();
    if (farmUnitId !== null && farmUnitId !== undefined) params.append("farm_unit_id", farmUnitId);
    if (speciesId) params.append("species_id", speciesId);
    if (parameterId) params.append("parameter_id", parameterId);
    if (startTime) params.append("start_time", startTime instanceof Date ? startTime.toISOString() : startTime);
    if (endTime) params.append("end_time", endTime instanceof Date ? endTime.toISOString() : endTime);
    params.append("limit", limit.toString());
    params.append("offset", offset.toString());

    const qs = params.toString();
    const endpoint = `/telemetry/history${qs ? `?${qs}` : ""}`;
    const res = await this._request(endpoint);
    return res.data || { readings: [], total_count: 0 };
  }

  /**
   * Evaluate telemetry features against domain ML models or bioclimatic rule engines
   * POST /api/v1/predictions/evaluate
   */
  async evaluatePrediction(payload) {
    const res = await this._request("/predictions/evaluate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return res.data;
  }

  /**
   * Retrieve executive overview counts, farm units, and recent telemetry
   * GET /api/v1/dashboard/summary
   */
  async getDashboardSummary() {
    const res = await this._request("/dashboard/summary");
    return res.data;
  }

  /**
   * Retrieve recent system monitoring activity timeline events
   * GET /api/v1/dashboard/activity
   */
  async getDashboardActivity(limit = 10) {
    const res = await this._request(`/dashboard/activity?limit=${encodeURIComponent(limit)}`);
    return res.data || { events: [], total: 0 };
  }

  /**
   * Retrieve real-time physical ESP32 hardware bridge connectivity status
   * GET /api/v1/telemetry/hardware-status
   */
  async getHardwareStatus() {
    const res = await this._request("/telemetry/hardware-status");
    return res.data;
  }

  // ============================================================================
  // Smart Alerts & Intelligence Endpoints
  // ============================================================================

  /**
   * Retrieve filtered alerts list
   * GET /api/v1/alerts
   */
  async getAlerts(options = {}) {
    const params = new URLSearchParams();
    if (options.domain) params.append("domain", options.domain);
    if (options.speciesId) params.append("species_id", options.speciesId);
    if (options.severity) params.append("severity", options.severity);
    if (options.status) params.append("status", options.status);
    if (options.isSimulated !== undefined && options.isSimulated !== null) {
      params.append("is_simulated", options.isSimulated.toString());
    }
    if (options.search) params.append("search", options.search);
    if (options.limit) params.append("limit", options.limit.toString());
    if (options.offset) params.append("offset", options.offset.toString());
    const qs = params.toString();
    const res = await this._request(`/alerts${qs ? `?${qs}` : ""}`);
    return res.data || { total: 0, alerts: [], summary: {} };
  }

  /**
   * Retrieve real-time summary counts across all alerts
   * GET /api/v1/alerts/summary
   */
  async getAlertsSummary() {
    const res = await this._request("/alerts/summary");
    return res.data || {};
  }

  /**
   * Retrieve details for a single alert
   * GET /api/v1/alerts/{id}
   */
  async getAlertById(alertId) {
    const res = await this._request(`/alerts/${alertId}`);
    return res.data;
  }

  /**
   * Acknowledge an active alert
   * POST /api/v1/alerts/{id}/acknowledge
   */
  async acknowledgeAlert(alertId, actor = "Farm Operator") {
    const res = await this._request(`/alerts/${alertId}/acknowledge`, {
      method: "POST",
      body: JSON.stringify({ actor }),
    });
    return res.data;
  }

  /**
   * Resolve an alert
   * POST /api/v1/alerts/{id}/resolve
   */
  async resolveAlert(alertId, actor = "Farm Operator") {
    const res = await this._request(`/alerts/${alertId}/resolve`, {
      method: "POST",
      body: JSON.stringify({ actor }),
    });
    return res.data;
  }

  /**
   * Seed demonstration alerts for presentation
   * POST /api/v1/alerts/seed-demo
   */
  async seedDemoAlerts() {
    const res = await this._request("/alerts/seed-demo", {
      method: "POST",
    });
    return res.data;
  }

  // ============================================================================
  // Prototype Demonstration Mode Endpoints
  // ============================================================================

  /**
   * Get current prototype demonstration mode state
   * GET /api/v1/prototype-mode
   */
  async getPrototypeMode() {
    const res = await this._request("/prototype-mode");
    return res.data || { enabled: true };
  }

  /**
   * Set prototype demonstration mode state
   * POST /api/v1/prototype-mode/toggle
   */
  async togglePrototypeMode(enabled) {
    const res = await this._request("/prototype-mode/toggle", {
      method: "POST",
      body: JSON.stringify({ enabled: Boolean(enabled) }),
    });
    return res.data;
  }

  // ============================================================================
  // Formatting and UI Utilities
  // ============================================================================

  /**
   * Parse ISO timestamps safely as UTC when timezone suffix is omitted by MySQL serialization.
   */
  parseUtcDate(isoTimestamp) {
    if (!isoTimestamp) return null;
    if (isoTimestamp instanceof Date) return isoTimestamp;
    let s = String(isoTimestamp).trim();
    if (s.includes(" ") && !s.includes("T")) s = s.replace(" ", "T");
    if (s.includes("T") && !/(Z|[+-]\d{2}:\d{2}|[+-]\d{4})$/i.test(s)) {
      s += "Z";
    }
    const d = new Date(s);
    return isNaN(d.getTime()) ? null : d;
  }

  /**
   * Format human-readable relative time (e.g. 'Just now', '12s ago', '5m ago')
   */
  formatRelativeTime(isoTimestamp) {
    if (!isoTimestamp) return "No data";
    const then = this.parseUtcDate(isoTimestamp);
    if (!then) return "Invalid date";
    const now = new Date();
    const diffSec = Math.max(0, Math.floor((now.getTime() - then.getTime()) / 1000));

    if (diffSec < 5) return "Just now";
    if (diffSec < 60) return `${diffSec}s ago`;
    const diffMin = Math.floor(diffSec / 60);
    if (diffMin < 60) return `${diffMin}m ago`;
    const diffHr = Math.floor(diffMin / 60);
    if (diffHr < 24) return `${diffHr}h ago`;
    return then.toLocaleDateString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  }

  /**
   * Format numeric sensor readout with sensible decimal precision
   */
  formatNumber(val, decimals = 1) {
    if (val === null || val === undefined || isNaN(val)) return "—";
    const num = Number(val);
    if (Math.abs(num) >= 100) return num.toFixed(0);
    if (Math.abs(num) < 0.1 && num !== 0) return num.toFixed(3);
    return num.toFixed(decimals);
  }

  /**
   * Return CSS class name for data source badges
   */
  getSourceBadgeClass(sourceTypeOrItem) {
    if (typeof sourceTypeOrItem === "object" && sourceTypeOrItem !== null) {
      if (sourceTypeOrItem.is_unavailable) return "badge-unavailable";
      if (sourceTypeOrItem.is_proxy || (sourceTypeOrItem.source_type || "").toLowerCase() === "ambient_proxy") return "badge-proxy";
      if (sourceTypeOrItem.is_simulated) return "badge-simulation";
      sourceTypeOrItem = sourceTypeOrItem.source_type;
    }
    switch ((sourceTypeOrItem || "").toLowerCase()) {
      case "hardware":
        return "badge-hardware";
      case "ambient_proxy":
        return "badge-proxy";
      case "simulation":
        return "badge-simulation";
      case "dataset_import":
        return "badge-dataset_import";
      case "manual":
        return "badge-manual";
      default:
        return "badge-unavailable";
    }
  }

  /**
   * Return verified, honest display label for telemetry provenance.
   * Strictly avoids claiming 'Hardware' unless verified by source_type === 'hardware' AND !is_simulated.
   */
  getSourceLabel(itemOrSource) {
    if (!itemOrSource) return "Recorded";
    if (typeof itemOrSource === "object" && itemOrSource !== null) {
      if (itemOrSource.is_unavailable) {
        return itemOrSource.connection_status === "NOT CONNECTED" ? "NOT CONNECTED" : "Unavailable";
      }
      if (itemOrSource.is_proxy || (itemOrSource.source_type || "").toLowerCase() === "ambient_proxy") {
        return itemOrSource.proxy_label || "Ambient Temperature Proxy";
      }
      if (itemOrSource.is_simulated) {
        return "Prototype Data (Simulated)";
      }
      const src = (itemOrSource.source_type || "").toLowerCase().trim();
      if (src === "hardware") return itemOrSource.is_stale ? "Stale Hardware" : "Hardware Live";
      if (src === "simulation") return "Prototype Data (Simulated)";
      if (src === "dataset_import") return "Dataset Import";
      if (src === "manual") return "Manual Entry";
      if (src === "calculated") return "Derived / Calculated";
      return "Recorded";
    }
    const src = (itemOrSource || "").toLowerCase().trim();
    if (src === "hardware") return "Hardware Live";
    if (src === "ambient_proxy") return "Ambient Temperature Proxy";
    if (src === "simulation") return "Prototype Data (Simulated)";
    if (src === "dataset_import") return "Dataset Import";
    if (src === "manual") return "Manual Entry";
    if (src === "calculated") return "Derived / Calculated";
    return "Recorded";
  }

  /**
   * Return human-friendly label for parameter keys
   */
  getParameterLabel(paramId) {
    const labels = {
      water_temperature: "Water Temperature",
      dissolved_oxygen: "Dissolved Oxygen",
      ph_level: "pH Level",
      turbidity_ntu: "Turbidity (NTU)",
      turbidity_secchi: "Secchi Depth",
      ammonia_mg_l: "Ammonia (NH3)",
      alkalinity_mg_l: "Total Alkalinity",
      indoor_temperature: "Air Temperature",
      relative_humidity: "Relative Humidity",
      substrate_temperature: "Substrate Temperature",
      substrate_moisture_index: "Substrate Moisture Index",
      air_quality_index: "Air Quality Index",
      nitrogen_mg_kg: "Nitrogen (N)",
      phosphorus_mg_kg: "Phosphorus (P)",
      potassium_mg_kg: "Potassium (K)",
      ammonia_ppm: "Ammonia Gas",
      co2_ppm: "Carbon Dioxide (CO2)",
      light_intensity: "Light Intensity",
      electrical_conductivity: "Conductivity",
    };
    return labels[paramId] || paramId.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  }
}

// Global Singleton for easy browser script usage
window.FarmAPI = new FarmAPIClient();
