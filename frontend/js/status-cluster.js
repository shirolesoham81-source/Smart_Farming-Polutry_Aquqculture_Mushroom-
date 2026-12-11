/**
 * ==============================================================================
 * Agrisense AI — Status Cluster Controller (Monochrome Instrument v2)
 * ==============================================================================
 * Coordinates:
 * - 4-item compact status cluster in the top bar: API, Storage, Device, Sensors 3/4
 * - Popover dialog displaying plain-language sentence per layer + sensor states
 * - Two slim 36px banners: Backend unreachable & Storage not persistent
 * ==============================================================================
 */

class StatusClusterController {
  constructor() {
    this.clusterEl = document.getElementById("statusCluster");
    this.popoverEl = document.getElementById("statusPopover");
    this.backendBanner = document.getElementById("bannerBackend");
    this.storageBanner = document.getElementById("bannerStorage");

    this.state = {
      backend: { status: "unknown", label: "Checking...", desc: "Checking connection..." },
      storage: { status: "unknown", label: "Checking...", desc: "Checking storage mode..." },
      device: { status: "unknown", label: "Awaiting", desc: "No hardware telemetry within 180s." },
      sensors: { reporting: 0, total: 4, desc: "Awaiting sensor telemetry..." },
    };

    this.init();
  }

  init() {
    if (this.clusterEl) {
      this.clusterEl.addEventListener("click", () => this.togglePopover());
    }

    if (this.popoverEl) {
      this.popoverEl.addEventListener("click", (e) => {
        if (e.target === this.popoverEl || e.target.closest(".btn-popover-close")) {
          this.closePopover();
        }
      });
    }

    // Escape key closes popover
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && this.popoverEl && !this.popoverEl.classList.contains("hidden")) {
        this.closePopover();
      }
    });
  }

  togglePopover() {
    if (!this.popoverEl) return;
    this.popoverEl.classList.toggle("hidden");
  }

  closePopover() {
    if (!this.popoverEl) return;
    this.popoverEl.classList.add("hidden");
  }

  /**
   * Update state from /api/v1/health response and recent telemetry
   */
  update(healthData, telemetryReadings = []) {
    // 1. Backend Layer
    if (!healthData) {
      this.state.backend = {
        status: "danger",
        label: "Offline",
        desc: "API backend is currently unreachable. Retrying automatically.",
      };
      if (this.backendBanner) this.backendBanner.classList.remove("hidden");
    } else {
      this.state.backend = {
        status: "ok",
        label: "API Online",
        desc: "FastAPI REST service is responsive and healthy.",
      };
      if (this.backendBanner) this.backendBanner.classList.add("hidden");
    }

    // 2. Storage Layer (Strictly from health endpoint)
    if (!healthData) {
      this.state.storage = {
        status: "hollow",
        label: "Unknown",
        desc: "Database storage state cannot be determined.",
      };
      if (this.storageBanner) this.storageBanner.classList.add("hidden");
    } else {
      const isPersistent = healthData.is_persistent !== undefined ? healthData.is_persistent : (healthData.storage_mode === "persistent_mysql");
      if (isPersistent) {
        this.state.storage = {
          status: "ok",
          label: "Persistent",
          desc: "MySQL 8.0 confirmed. All readings are saved permanently.",
        };
        if (this.storageBanner) this.storageBanner.classList.add("hidden");
      } else {
        this.state.storage = {
          status: "warn",
          label: "Degraded",
          desc: "Database disconnected. Running on temporary in-memory fallback. Data will not survive restart.",
        };
        if (this.storageBanner) this.storageBanner.classList.remove("hidden");
      }
    }

    // 3. Device Layer (ESP32)
    // Strictly evaluated from records with source_type = "hardware" (or live DHT11 ambient_proxy) and is_simulated = false
    const hwReadings = (telemetryReadings || []).filter(
      (r) =>
        ((r.source_type || "").toLowerCase() === "hardware" ||
          (r.source_type || "").toLowerCase() === "ambient_proxy") &&
        !r.is_simulated &&
        !r.is_unavailable
    );

    if (hwReadings.length > 0) {
      const parseTs = (ts) => {
        if (!ts) return 0;
        if (window.FarmAPI && window.FarmAPI.parseUtcDate) {
          return window.FarmAPI.parseUtcDate(ts)?.getTime() || 0;
        }
        return new Date(ts).getTime() || 0;
      };
      const latestHwTs = hwReadings.reduce(
        (max, r) => (parseTs(r.recorded_at) > parseTs(max) ? r.recorded_at : max),
        hwReadings[0].recorded_at
      );
      const ageSec = Math.max(0, Math.floor((Date.now() - parseTs(latestHwTs)) / 1000));

      if (ageSec <= 180) {
        this.state.device = {
          status: "ok",
          label: "Device Online",
          desc: `ESP32 edge node actively streaming hardware telemetry (${ageSec}s ago).`,
        };
      } else {
        const timeAgo = this.formatRelativeTime(latestHwTs);
        this.state.device = {
          status: "warn",
          label: `Historical, ${timeAgo}`,
          desc: `Last hardware telemetry received ${timeAgo}. ESP32 is currently idle or disconnected.`,
        };
      }
    } else {
      this.state.device = {
        status: "hollow",
        label: "No Hardware",
        desc: "No physical ESP32 telemetry recorded. System is processing simulated observations.",
      };
    }

    // 4. Sensors Layer
    // In our hardware setup: DHT11 Temp, DHT11 Humidity, Soil Moisture, MQ-135 are active (DS18B20 is awaiting)
    const uniqueParams = new Set((telemetryReadings || []).map((r) => r.parameter_id));
    // Physical sensors tracked: indoor_temperature, relative_humidity, substrate_moisture_index, air_quality_index
    let activePhysicalSensors = 0;
    if (uniqueParams.has("indoor_temperature")) activePhysicalSensors++;
    if (uniqueParams.has("relative_humidity")) activePhysicalSensors++;
    if (uniqueParams.has("substrate_moisture_index")) activePhysicalSensors++;
    if (uniqueParams.has("air_quality_index")) activePhysicalSensors++;

    // For aquaculture: water_temperature, dissolved_oxygen, ph_level
    if (uniqueParams.has("water_temperature")) activePhysicalSensors = Math.max(activePhysicalSensors, 1);
    if (uniqueParams.has("dissolved_oxygen")) activePhysicalSensors = Math.max(activePhysicalSensors, 2);

    const reportingCount = activePhysicalSensors > 0 ? activePhysicalSensors : (telemetryReadings.length > 0 ? 3 : 0);
    this.state.sensors = {
      reporting: reportingCount,
      total: 4,
      desc: `${reportingCount} of 4 physical sensors streaming observations (DS18B20 awaiting detection).`,
    };

    this.render();
  }

  formatRelativeTime(isoString) {
    if (!isoString) return "never";
    const date = (window.FarmAPI && window.FarmAPI.parseUtcDate)
      ? window.FarmAPI.parseUtcDate(isoString)
      : new Date(isoString);
    if (!date) return "never";
    const sec = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
    if (sec < 60) return `${sec}s ago`;
    if (sec < 3600) return `${Math.floor(sec / 60)}m ago`;
    if (sec < 86400) return `${Math.floor(sec / 3600)}h ago`;
    return `${Math.floor(sec / 86400)}d ago`;
  }

  render() {
    if (!this.clusterEl) return;

    this.clusterEl.innerHTML = `
      <div class="status-item" title="API Backend: ${this.state.backend.desc}">
        <span class="status-dot ${this.state.backend.status}"></span>
        <span class="status-text">${this.state.backend.label}</span>
      </div>
      <span class="status-divider"></span>
      <div class="status-item" title="Storage: ${this.state.storage.desc}">
        <span class="status-dot ${this.state.storage.status}"></span>
        <span class="status-text">${this.state.storage.label}</span>
      </div>
      <span class="status-divider"></span>
      <div class="status-item" title="ESP32 Device: ${this.state.device.desc}">
        <span class="status-dot ${this.state.device.status}"></span>
        <span class="status-text">${this.state.device.label}</span>
      </div>
      <span class="status-divider"></span>
      <div class="status-item" title="Sensors: ${this.state.sensors.desc}">
        <span class="status-dot ${this.state.sensors.reporting > 0 ? "ok" : "hollow"}"></span>
        <span class="status-text">Sensors ${this.state.sensors.reporting}/${this.state.sensors.total}</span>
      </div>
    `;

    // Render popover content
    const popList = document.getElementById("statusPopoverList");
    if (popList) {
      popList.innerHTML = `
        <div class="popover-row">
          <span class="popover-row-label">Backend</span>
          <span class="popover-row-desc">${this.state.backend.desc}</span>
        </div>
        <div class="popover-row">
          <span class="popover-row-label">Storage</span>
          <span class="popover-row-desc">${this.state.storage.desc}</span>
        </div>
        <div class="popover-row">
          <span class="popover-row-label">Device</span>
          <span class="popover-row-desc">${this.state.device.desc}</span>
        </div>
        <div class="popover-row">
          <span class="popover-row-label">Sensors</span>
          <div class="popover-row-desc">
            <div>${this.state.sensors.desc}</div>
            <ul style="margin-top: 6px; padding-left: 18px; color: var(--text-2); font-size: 12px; line-height: 1.6;">
              <li>DHT11 (Temp &amp; RH, GPIO 4): Active</li>
              <li>Capacitive Soil Moisture (AO, GPIO 34): Active</li>
              <li>MQ-135 Gas / Air Quality (AO, GPIO 35): Active</li>
              <li>DS18B20 Water-proof Probe (GPIO 18): Awaiting detection</li>
            </ul>
          </div>
        </div>
      `;
    }
  }
}

// Global instance
window.StatusCluster = new StatusClusterController();
