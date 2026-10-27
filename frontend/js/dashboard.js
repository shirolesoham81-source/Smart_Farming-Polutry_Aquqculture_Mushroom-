/**
 * ==============================================================================
 * FarmDashboard - Core Controller for Multi-Domain IoT Monitoring UI
 * ==============================================================================
 * Coordinates API polling, UI updates, domain/species switches, Chart rendering,
 * and simulator integration.
 */

class FarmDashboardController {
  constructor() {
    this.currentPage = this.detectCurrentPage();
    this.currentDomain = this.detectCurrentDomain();
    this.currentSpeciesId = null;
    this.currentSpeciesDetail = null;
    this.pollInterval = 5000; // 5s telemetry polling
    this.weatherInterval = 30000; // 30s weather polling
    this.telemetryTimer = null;
    this.weatherTimer = null;
    this.selectedTimeRange = "24h";
    this.acknowledgedAlerts = new Set();
    try {
      const storedAck = JSON.parse(localStorage.getItem("ack_alerts") || "[]");
      if (Array.isArray(storedAck)) {
        this.acknowledgedAlerts = new Set(storedAck.filter((x) => typeof x === "string"));
      }
    } catch (e) {
      this.acknowledgedAlerts = new Set();
    }
    this.latestIndoorMetrics = { temp: null, rh: null };
    this.lastTelemetryReadings = [];
  }

  detectCurrentPage() {
    const path = window.location.pathname.toLowerCase();
    if (path.includes("aquaculture")) return "aquaculture";
    if (path.includes("poultry")) return "poultry";
    if (path.includes("mushroom")) return "mushroom";
    return "overview";
  }

  detectCurrentDomain() {
    const page = this.detectCurrentPage();
    if (page === "aquaculture") return "aquaculture";
    if (page === "poultry") return "poultry";
    if (page === "mushroom") return "mushroom";
    return null;
  }

  getDefaultFarmUnitId() {
    if (this.currentDomain === "aquaculture") return 1;
    if (this.currentDomain === "poultry") return 2;
    if (this.currentDomain === "mushroom") return 3;
    return null;
  }

  /**
   * Initialize Dashboard
   */
  async init() {
    this.setupNavigation();
    this.setupHealthMonitoring();
    this.setupClock();
    this.setupSimulatorModal();

    if (this.currentPage === "overview") {
      await this.initOverviewPage();
    } else {
      await this.initDomainPage();
    }

    // Pause polling when tab is hidden, resume immediately on visibility
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) {
        this.stopPolling();
      } else {
        this.startPolling();
        if (this.currentPage === "overview") {
          this.refreshOverviewData();
          this.refreshWeatherWidget();
        } else {
          this.refreshSpeciesTelemetry();
          this.refreshWeatherWidget();
        }
        this.checkHealth();
      }
    });

    // Wire manual refresh button
    const refreshBtn = document.getElementById("btnRefresh");
    if (refreshBtn) {
      refreshBtn.addEventListener("click", async () => {
        refreshBtn.style.transform = "rotate(180deg)";
        if (this.currentPage === "overview") {
          await this.refreshOverviewData();
          await this.refreshWeatherWidget();
        } else {
          await this.refreshSpeciesTelemetry();
          await this.refreshWeatherWidget();
        }
        await this.checkHealth();
        setTimeout(() => { refreshBtn.style.transform = ""; }, 300);
      });
    }

    // Start background polling
    this.startPolling();
  }

  /**
   * Navigation active link and mobile drawer setup
   */
  setupNavigation() {
    // Mobile menu toggle
    const toggleBtn = document.getElementById("mobileMenuToggle");
    const sidebar = document.getElementById("appSidebar");
    if (toggleBtn && sidebar) {
      toggleBtn.addEventListener("click", () => {
        sidebar.classList.toggle("open");
      });
      // Close on outside click on mobile
      document.addEventListener("click", (e) => {
        if (!sidebar.contains(e.target) && !toggleBtn.contains(e.target) && sidebar.classList.contains("open")) {
          sidebar.classList.remove("open");
        }
      });
      // Close on anchor link click on mobile
      const anchorLinks = sidebar.querySelectorAll("a[href^='#']");
      anchorLinks.forEach((anchor) => {
        anchor.addEventListener("click", () => {
          if (sidebar.classList.contains("open")) {
            sidebar.classList.remove("open");
          }
        });
      });
    }

    // Highlight current nav item
    const navLinks = document.querySelectorAll(".nav-link");
    navLinks.forEach((link) => {
      const href = link.getAttribute("href") || "";
      if (
        (this.currentPage === "overview" && (href === "/" || href === "index.html" || href.includes("overview"))) ||
        (this.currentPage !== "overview" && href.includes(this.currentPage) && !href.startsWith("#"))
      ) {
        link.classList.add("active");
      } else {
        link.classList.remove("active");
      }
    });
  }

  /**
   * Setup Real-Time Clock Display
   */
  setupClock() {
    const clockEl = document.getElementById("systemClock");
    if (!clockEl) return;
    const updateTime = () => {
      const now = new Date();
      clockEl.textContent = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    };
    updateTime();
    setInterval(updateTime, 1000);
  }

  /**
   * Health monitoring and connection status listener
   */
  setupHealthMonitoring() {
    const banner = document.getElementById("connectionBanner");
    const statusDot = document.getElementById("systemStatusDot");
    const statusText = document.getElementById("systemStatusText");
    const dbSubInfo = document.getElementById("dbSubInfo");

    window.FarmAPI.on("statusChange", (online, details) => {
      if (banner) {
        if (!online) {
          banner.classList.add("active");
          const msgEl = document.getElementById("connectionBannerMsg");
          if (msgEl) msgEl.textContent = `Backend connection lost (${details?.error || "Offline"}). Retrying...`;
        } else {
          banner.classList.remove("active");
        }
      }

      if (statusDot && statusText) {
        if (!online) {
          statusDot.className = "status-dot offline";
          statusText.textContent = "Offline";
        }
      }
    });

    // Initial check
    this.checkHealth(statusDot, statusText, dbSubInfo);
  }

  async checkHealth(statusDot, statusText, dbSubInfo) {
    try {
      const health = await window.FarmAPI.getHealth();
      if (statusDot && statusText) {
        if (health.status === "healthy") {
          statusDot.className = "status-dot";
          statusText.textContent = "Operational";
        } else {
          statusDot.className = "status-dot degraded";
          statusText.textContent = "Degraded (Memory Cache)";
        }
      }
      if (dbSubInfo && health.database) {
        const isPersistent = health.is_persistent !== undefined ? health.is_persistent : (health.status === "healthy");
        const modeLabel = isPersistent ? "MySQL 8.0: Persistent" : "RAM Cache (Non-Persistent)";
        dbSubInfo.textContent = modeLabel;
        dbSubInfo.style.color = isPersistent ? "var(--text-muted)" : "#fbbf24";
      }
      const dbHeaderBadge = document.getElementById("dbHeaderBadge");
      if (dbHeaderBadge) {
        const isPersistent = health.is_persistent !== undefined ? health.is_persistent : (health.status === "healthy");
        if (isPersistent) {
          dbHeaderBadge.className = "kpi-badge badge-hardware";
          dbHeaderBadge.textContent = "💾 Persistent MySQL";
          dbHeaderBadge.title = "Connected to MySQL 8.0 database with persistent storage";
        } else {
          dbHeaderBadge.className = "kpi-badge badge-simulation";
          dbHeaderBadge.textContent = "⚠️ RAM Cache (Ephemeral)";
          dbHeaderBadge.title = "Database disconnected; running on temporary in-memory fallback. Data will not survive restart.";
        }
      }
    } catch (e) {
      if (statusDot && statusText) {
        statusDot.className = "status-dot offline";
        statusText.textContent = "Disconnected";
      }
      if (dbSubInfo) {
        dbSubInfo.textContent = "Backend Unreachable";
        dbSubInfo.style.color = "#ef4444";
      }
      const dbHeaderBadge = document.getElementById("dbHeaderBadge");
      if (dbHeaderBadge) {
        dbHeaderBadge.className = "kpi-badge badge-unavailable";
        dbHeaderBadge.textContent = "❌ Backend Offline";
      }
    }
  }

  // ============================================================================
  // OVERVIEW PAGE CONTROLLER
  // ============================================================================

  async initOverviewPage() {
    this.overviewActiveDomain = "aquaculture";

    // Setup domain trends tab switches
    const tabAqua = document.getElementById("tabTrendsAqua");
    const tabPoultry = document.getElementById("tabTrendsPoultry");
    const tabMushroom = document.getElementById("tabTrendsMushroom");

    const setTab = async (domain, activeBtn) => {
      this.overviewActiveDomain = domain;
      [tabAqua, tabPoultry, tabMushroom].forEach((btn) => btn && btn.classList.remove("active"));
      if (activeBtn) activeBtn.classList.add("active");
      await this.refreshOverviewTrends();
    };

    if (tabAqua) tabAqua.addEventListener("click", () => setTab("aquaculture", tabAqua));
    if (tabPoultry) tabPoultry.addEventListener("click", () => setTab("poultry", tabPoultry));
    if (tabMushroom) tabMushroom.addEventListener("click", () => setTab("mushroom", tabMushroom));

    // Setup table toggle
    const btnTable = document.getElementById("btnToggleOverviewTable");
    if (btnTable) {
      btnTable.addEventListener("click", () => {
        window.FarmCharts.toggleTableView("overviewTrendsChart", "overviewTableContainer");
      });
    }

    // Setup time range controls on overview
    this.setupTimeRangeControls();

    await this.refreshOverviewData();
    await this.refreshWeatherWidget();
    await this.refreshOverviewTrends();
  }

  async refreshOverviewTrends() {
    const canvas = document.getElementById("overviewTrendsChart");
    if (!canvas) return;

    const domain = this.overviewActiveDomain || "aquaculture";
    let defaultSpecies = "rohu";
    let farmUnitId = 1;
    if (domain === "poultry") {
      defaultSpecies = "broiler_chicken";
      farmUnitId = 2;
    } else if (domain === "mushroom") {
      defaultSpecies = "oyster_mushroom";
      farmUnitId = 3;
    }

    const bounds = window.FarmAPI.computeTimeRangeDates(this.selectedTimeRange);
    try {
      const historyRes = await window.FarmAPI.getTelemetryHistory({
        farmUnitId: farmUnitId,
        speciesId: defaultSpecies,
        startTime: bounds.startTime,
        endTime: bounds.endTime,
        limit: 100,
      });

      window.FarmCharts.renderHistoricalTimeseries("overviewTrendsChart", {
        domain: domain,
        speciesId: defaultSpecies,
        readings: historyRes?.readings || [],
        rangeKey: this.selectedTimeRange,
        emptyContainerId: "chartEmptyState",
      });
    } catch (e) {
      console.warn("Could not load overview trends:", e);
    }
  }

  async refreshOverviewData() {
    try {
      const summary = await window.FarmAPI.getDashboardSummary();
      if (!summary) return;

      this.lastTelemetryReadings = summary.recent_telemetry || [];

      // Update Status Cluster with real health and readings
      const health = await window.FarmAPI.getHealth().catch(() => null);
      if (window.StatusCluster) {
        window.StatusCluster.update(health, this.lastTelemetryReadings);
      }

      // Update Domain Summary Cards
      const units = summary.farm_units || [];
      const aquaUnit = units.find((u) => u.domain_code === "aquaculture");
      const poultryUnit = units.find((u) => u.domain_code === "poultry");
      const mushroomUnit = units.find((u) => u.domain_code === "mushroom");

      if (aquaUnit && aquaUnit.latest_metrics) {
        const wt = aquaUnit.latest_metrics.find((m) => m.parameter_id === "water_temperature");
        const doM = aquaUnit.latest_metrics.find((m) => m.parameter_id === "dissolved_oxygen");
        const elT = document.getElementById("valAquaTemp");
        const elDO = document.getElementById("valAquaDO");
        if (elT && wt) elT.innerHTML = `${window.FarmAPI.formatNumber(wt.numeric_value)} <span class="metric-unit">°C</span>`;
        if (elDO && doM) elDO.innerHTML = `${window.FarmAPI.formatNumber(doM.numeric_value)} <span class="metric-unit">mg/L</span>`;

        const badgeAqua = document.getElementById("badgeAquaProv");
        const badgeAquaText = document.getElementById("badgeAquaProvText");
        const isHw = (wt && (wt.source_type || "").toLowerCase() === "hardware" && !wt.is_simulated);
        if (badgeAqua && badgeAquaText) {
          badgeAqua.className = `badge-prov ${isHw ? "hardware" : "simulated"}`;
          badgeAquaText.textContent = isHw ? "Hardware" : "Simulated";
        }
      }

      if (poultryUnit && poultryUnit.latest_metrics) {
        const temp = poultryUnit.latest_metrics.find((m) => m.parameter_id === "indoor_temperature");
        const rh = poultryUnit.latest_metrics.find((m) => m.parameter_id === "relative_humidity");
        const elT = document.getElementById("valPoultryTemp");
        const elRH = document.getElementById("valPoultryRH");
        if (elT && temp) elT.innerHTML = `${window.FarmAPI.formatNumber(temp.numeric_value)} <span class="metric-unit">°C</span>`;
        if (elRH && rh) elRH.innerHTML = `${window.FarmAPI.formatNumber(rh.numeric_value)} <span class="metric-unit">%</span>`;

        const badgeP = document.getElementById("badgePoultryProv");
        const badgePText = document.getElementById("badgePoultryProvText");
        const isHw = (temp && (temp.source_type || "").toLowerCase() === "hardware" && !temp.is_simulated);
        if (badgeP && badgePText) {
          badgeP.className = `badge-prov ${isHw ? "hardware" : "simulated"}`;
          badgePText.textContent = isHw ? "Hardware" : "Simulated";
        }
      }

      if (mushroomUnit && mushroomUnit.latest_metrics) {
        const temp = mushroomUnit.latest_metrics.find((m) => m.parameter_id === "indoor_temperature");
        const rh = mushroomUnit.latest_metrics.find((m) => m.parameter_id === "relative_humidity");
        const elT = document.getElementById("valMushroomTemp");
        const elRH = document.getElementById("valMushroomRH");
        if (elT && temp) elT.innerHTML = `${window.FarmAPI.formatNumber(temp.numeric_value)} <span class="metric-unit">°C</span>`;
        if (elRH && rh) elRH.innerHTML = `${window.FarmAPI.formatNumber(rh.numeric_value)} <span class="metric-unit">%</span>`;

        const badgeM = document.getElementById("badgeMushroomProv");
        const badgeMText = document.getElementById("badgeMushroomProvText");
        const isHw = (temp && (temp.source_type || "").toLowerCase() === "hardware" && !temp.is_simulated);
        if (badgeM && badgeMText) {
          badgeM.className = `badge-prov ${isHw ? "hardware" : "simulated"}`;
          badgeMText.textContent = isHw ? "Hardware" : "Simulated";
        }
      }

      // Update Device Reading row
      const devLastEl = document.getElementById("deviceLastReading");
      const devBadgeProv = document.getElementById("deviceBadgeProv");
      if (this.lastTelemetryReadings.length > 0) {
        const hw = this.lastTelemetryReadings.filter((r) => (r.source_type || "").toLowerCase() === "hardware" && !r.is_simulated);
        if (hw.length > 0) {
          const latestTs = hw.reduce((m, r) => (new Date(r.recorded_at) > new Date(m) ? r.recorded_at : m), hw[0].recorded_at);
          if (devLastEl) devLastEl.textContent = window.FarmAPI.formatRelativeTime(latestTs);
          if (devBadgeProv) {
            devBadgeProv.className = "badge-prov hardware";
            devBadgeProv.textContent = "Hardware";
          }
        } else {
          if (devLastEl) devLastEl.textContent = window.FarmAPI.formatRelativeTime(this.lastTelemetryReadings[0].recorded_at);
          if (devBadgeProv) {
            devBadgeProv.className = "badge-prov simulated";
            devBadgeProv.textContent = "Simulated";
          }
        }
      }

      // Update Active Alerts in overviewAlertsList
      const alertsContainer = document.getElementById("overviewAlertsList");
      if (alertsContainer) {
        if (!summary.recent_alerts || !summary.recent_alerts.length) {
          alertsContainer.innerHTML = `
            <div class="alert-empty">
              <svg class="icon" style="width:20px; height:20px; color:var(--ok); margin-bottom:4px;"><use href="#icon-check"></use></svg>
              <div>No active alerts across any domain.</div>
              <div style="font-size:11px; margin-top:2px;">All microclimatic parameters are in optimal range.</div>
            </div>
          `;
        } else {
          alertsContainer.innerHTML = summary.recent_alerts
            .map((a) => {
              const iconHref = a.severity === "danger" || a.severity === "critical" ? "#icon-alert" : "#icon-alert";
              return `
                <div class="alert-row">
                  <div class="alert-left">
                    <svg class="icon" style="color:var(--${a.severity === 'danger' || a.severity === 'critical' ? 'danger' : 'warn'});"><use href="${iconHref}"></use></svg>
                    <span>${a.message || a.condition}</span>
                  </div>
                  <span style="font-size:11px; color:var(--text-3);">${window.FarmAPI.formatRelativeTime(a.created_at)}</span>
                </div>
              `;
            })
            .join("");
        }
      }

      // Update KPI counter metrics for legacy tests
      const setVal = (id, val) => {
        const el = document.getElementById(id);
        if (el) el.textContent = val;
      };
      if (summary.counts) {
        setVal("totalDomainsCount", summary.counts.total_domains);
        setVal("totalSpeciesCount", summary.counts.total_species);
        setVal("totalFarmUnitsCount", summary.counts.total_farm_units);
        setVal("totalTelemetryCount", summary.counts.total_telemetry_readings);
        setVal("simulatedReadingsCount", summary.counts.simulated_readings_count);
        setVal("activeAlertsCount", summary.counts.active_alerts_count);
      }

      // Render Active Farm Units and Recent Telemetry Table for tests
      this.renderFarmUnitsList(summary.farm_units || []);
      this.renderRecentTelemetryTable(summary.recent_telemetry || []);
    } catch (err) {
      console.error("Failed to load dashboard summary:", err);
    }
  }

  renderFarmUnitsList(units) {
    const container = document.getElementById("farmUnitsGrid");
    if (!container) return;

    if (!units.length) {
      container.innerHTML = `<div class="chart-empty-state"><div class="icon">🏷️</div><p>No active farm units provisioned.</p></div>`;
      return;
    }

    container.innerHTML = units
      .map((u) => {
        let domainColor = "var(--domain-aqua)";
        let domainPage = "aquaculture.html";
        if (u.domain_code === "poultry") {
          domainColor = "var(--domain-poultry)";
          domainPage = "poultry.html";
        } else if (u.domain_code === "mushroom") {
          domainColor = "var(--domain-mushroom)";
          domainPage = "mushroom.html";
        }

        const metricsPreview = (u.latest_metrics || [])
          .slice(0, 3)
          .map((m) => `<span>${window.FarmAPI.getParameterLabel(m.parameter_id)}: <b>${window.FarmAPI.formatNumber(m.numeric_value)} ${m.unit}</b></span>`)
          .join(" &bull; ");

        return `
          <div class="kpi-card" style="border-left: 4px solid ${domainColor};">
            <div class="kpi-header">
              <span class="kpi-title">${u.domain_code.toUpperCase()}</span>
              <span class="kpi-badge ${u.is_active ? "badge-hardware" : "badge-unavailable"}">
                ${u.is_active ? "ACTIVE" : "INACTIVE"}
              </span>
            </div>
            <div style="margin-bottom: 0.5rem;">
              <h3 style="font-size: 1.05rem; font-weight: 700; color: var(--text-main);">${u.name}</h3>
              <p style="font-size: 0.78rem; color: var(--color-primary-light);">Species: ${u.current_species_name}</p>
            </div>
            <div style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 0.75rem;">
              ${metricsPreview || "Awaiting sensor measurements..."}
            </div>
            <div class="kpi-footer">
              <span class="mono">${u.unit_identifier}</span>
              <a href="${domainPage}?species=${u.current_species_id}" class="btn btn-secondary btn-sm">Monitor Unit &rarr;</a>
            </div>
          </div>
        `;
      })
      .join("");
  }

  renderRecentTelemetryTable(readings) {
    const tbody = document.getElementById("recentTelemetryBody");
    if (!tbody) return;

    if (!readings.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding: 2rem; color: var(--text-dim);">No telemetry recorded yet. Click "Simulate Telemetry" above to inject test records.</td></tr>`;
      return;
    }

    tbody.innerHTML = readings
      .map((r) => {
        const badgeClass = window.FarmAPI.getSourceBadgeClass(r);
        const sourceLabel = window.FarmAPI.getSourceLabel(r);
        const relTime = window.FarmAPI.formatRelativeTime(r.recorded_at);
        const paramLabel = window.FarmAPI.getParameterLabel(r.parameter_id);

        return `
          <tr>
            <td class="mono">${relTime}</td>
            <td style="font-weight: 600;">${r.species_id.replace(/_/g, " ")}</td>
            <td class="mono">Unit #${r.farm_unit_id}</td>
            <td>${paramLabel}</td>
            <td class="mono" style="font-weight: 700; color: var(--text-main);">${window.FarmAPI.formatNumber(r.numeric_value)}</td>
            <td class="mono" style="color: var(--text-muted);">${r.unit}</td>
            <td><span class="kpi-badge ${badgeClass}">${sourceLabel}</span></td>
          </tr>
        `;
      })
      .join("");
  }

  // ============================================================================
  // DOMAIN PAGES CONTROLLER (Aquaculture, Poultry, Mushroom)
  // ============================================================================

  async initDomainPage() {
    const domain = this.currentDomain;
    if (!domain) return;

    // Setup historical chart time-range buttons (1H, 24H, 7D, 30D)
    this.setupTimeRangeControls();

    // Load registered species for this domain
    await this.populateSpeciesSelector(domain);

    // Initial weather fetch
    await this.refreshWeatherWidget();
  }

  async populateSpeciesSelector(domain) {
    const selectEl = document.getElementById("speciesSelect");
    if (!selectEl) return;

    try {
      const speciesList = await window.FarmAPI.getSpecies(domain);
      selectEl.innerHTML = "";

      if (!speciesList.length) {
        selectEl.innerHTML = `<option value="">No species registered for ${domain}</option>`;
        return;
      }

      // Check URL query param first, then localStorage, or fallback to first species
      const urlParams = new URLSearchParams(window.location.search);
      const urlSpecies = urlParams.get("species");
      const storedSpecies = localStorage.getItem(`last_species_${domain}`);
      const defaultId = urlSpecies || storedSpecies || speciesList[0].id;

      speciesList.forEach((sp) => {
        const opt = document.createElement("option");
        opt.value = sp.id;
        opt.textContent = `${sp.common_name} (${sp.scientific_name || "Commercial"})`;
        if (sp.id === defaultId) {
          opt.selected = true;
        }
        selectEl.appendChild(opt);
      });

      this.currentSpeciesId = selectEl.value;

      // Event listener for selection change
      selectEl.addEventListener("change", (e) => {
        this.selectSpecies(e.target.value);
      });

      // Load initial species
      await this.selectSpecies(this.currentSpeciesId);
    } catch (err) {
      console.error("Failed to populate species list:", err);
    }
  }

  async selectSpecies(speciesId) {
    if (!speciesId) return;
    this.currentSpeciesId = speciesId;
    localStorage.setItem(`last_species_${this.currentDomain}`, speciesId);

    // Update URL query param without full page reload
    const newUrl = new URL(window.location.href);
    newUrl.searchParams.set("species", speciesId);
    window.history.replaceState({}, "", newUrl);

    // Clear chart buffer for fresh view
    window.FarmCharts.clearSpeciesBuffer(speciesId);

    // Load historical telemetry records into chart buffer
    try {
      const historyRes = await window.FarmAPI.getTelemetryHistory({
        farmUnitId: this.getDefaultFarmUnitId(),
        speciesId: speciesId,
        limit: 50,
      });
      (historyRes.readings || []).forEach((h) => {
        window.FarmCharts.recordReading(speciesId, h);
      });
    } catch (e) {
      console.warn("Could not load telemetry history:", e);
    }

    // Fetch species detailed biological envelope
    try {
      const detail = await window.FarmAPI.getSpeciesDetail(speciesId);
      this.currentSpeciesDetail = detail;

      // Update Header & Profile Drawer
      this.renderSpeciesProfile(detail);

      // Fetch and render latest telemetry for this species
      await this.refreshSpeciesTelemetry();
    } catch (err) {
      console.error(`Failed to load details for species ${speciesId}:`, err);
    }
  }

  renderSpeciesProfile(detail) {
    // Header tags
    const commonNameEl = document.getElementById("headerSpeciesCommonName");
    const sciNameEl = document.getElementById("headerSpeciesSciName");
    const purposeEl = document.getElementById("headerSpeciesPurpose");

    if (commonNameEl) commonNameEl.textContent = detail.common_name;
    if (sciNameEl) sciNameEl.textContent = detail.scientific_name || "Commercial Cultivar";
    if (purposeEl) purposeEl.textContent = detail.primary_purpose || "Agricultural Production";

    // Growth Stages Timeline
    const stagesContainer = document.getElementById("growthStagesList");
    if (stagesContainer) {
      const stages = detail.growth_stages || [];
      if (!stages.length) {
        stagesContainer.innerHTML = `<p style="font-size:0.8rem; color:var(--text-dim);">No documented lifecycle stages recorded for this species.</p>`;
      } else {
        stagesContainer.innerHTML = stages
          .map((s) => {
            const tempEnv = s.temp_optimal_c ? `${s.temp_optimal_c}°C (range ${s.temp_min_c}–${s.temp_max_c}°C)` : "—";
            const humOrDoEnv = s.humidity_or_do_optimal ? `${s.humidity_or_do_optimal} (range ${s.humidity_or_do_min}–${s.humidity_or_do_max})` : "—";
            const duration = s.duration_days_min ? `${s.duration_days_min}–${s.duration_days_max} days` : "Standard cycle";

            return `
              <div class="stage-item">
                <div class="stage-header">
                  <span class="stage-name">Stage ${s.stage_order}: ${s.stage_name}</span>
                  <span class="stage-duration">${duration}</span>
                </div>
                <div class="stage-envelope">
                  <div>Optimal Temp: <span>${tempEnv}</span></div>
                  <div>Optimal Env / DO: <span>${humOrDoEnv}</span></div>
                </div>
                <div class="stage-provenance">Citation: ${s.reference_provenance || "Standard agricultural norm"}</div>
              </div>
            `;
          })
          .join("");
      }
    }

    // Documented Thresholds Table
    const threshContainer = document.getElementById("thresholdsTableBody");
    if (threshContainer) {
      const thresh = detail.thresholds || [];
      if (!thresh.length) {
        threshContainer.innerHTML = `<tr><td colspan="5" style="text-align:center; color: var(--text-dim); padding: 1rem;">No reference thresholds documented yet.</td></tr>`;
      } else {
        threshContainer.innerHTML = thresh
          .map((t) => `
            <tr>
              <td><b>${window.FarmAPI.getParameterLabel(t.parameter_id)}</b></td>
              <td class="mono">${t.unit}</td>
              <td class="mono" style="color: #f59e0b;">${t.warning_low !== null ? t.warning_low : "—"} / ${t.warning_high !== null ? t.warning_high : "—"}</td>
              <td class="mono" style="color: #ef4444;">${t.critical_low !== null ? t.critical_low : "—"} / ${t.critical_high !== null ? t.critical_high : "—"}</td>
              <td style="font-size: 0.72rem; color: var(--text-dim);">${t.provenance_source}</td>
            </tr>
          `)
          .join("");
      }
    }

    // Dataset reference footnote
    const dsNoteEl = document.getElementById("speciesDatasetRef");
    if (dsNoteEl) {
      dsNoteEl.textContent = detail.verified_dataset_ref
        ? `Verified Reference Dataset: ${detail.verified_dataset_ref} (${detail.data_availability_status})`
        : `Empirical Status: ${detail.data_availability_status || "Standard Literature Demonstration Profile"}`;
    }
  }

  async refreshSpeciesTelemetry() {
    if (!this.currentSpeciesId) return;

    try {
      const farmUnitId = this.getDefaultFarmUnitId();
      const telemetryRes = await window.FarmAPI.getLatestTelemetry(farmUnitId, this.currentSpeciesId);
      const readings = telemetryRes.readings || [];
      this.lastTelemetryReadings = readings;

      // Extract indoor/pond metrics for microclimate differential
      if (this.currentDomain === "aquaculture") {
        const wt = readings.find((r) => r.parameter_id === "water_temperature");
        this.latestIndoorMetrics.temp = (wt && wt.numeric_value !== null && !isNaN(wt.numeric_value)) ? wt.numeric_value : null;
        this.latestIndoorMetrics.rh = null;
      } else {
        const t = readings.find((r) => r.parameter_id === "indoor_temperature");
        const rh = readings.find((r) => r.parameter_id === "relative_humidity");
        this.latestIndoorMetrics.temp = (t && t.numeric_value !== null && !isNaN(t.numeric_value)) ? t.numeric_value : null;
        this.latestIndoorMetrics.rh = (rh && rh.numeric_value !== null && !isNaN(rh.numeric_value)) ? rh.numeric_value : null;
      }

      // Update Freshness Indicator & Honest Device Connectivity Mode Badge
      const freshnessEl = document.getElementById("telemetryFreshness");
      const modeBadgeEl = document.getElementById("telemetryModeBadge");
      const modePillEl = document.getElementById("telemetryModePill");
      const modeTextEl = document.getElementById("telemetryModeText");

      if (readings.length > 0) {
        const latestTs = readings.reduce((max, r) => (new Date(r.recorded_at) > new Date(max) ? r.recorded_at : max), readings[0].recorded_at);
        if (freshnessEl) {
          freshnessEl.textContent = `Latest: ${window.FarmAPI.formatRelativeTime(latestTs)}`;
        }

        const hwReadings = readings.filter(
          (r) => (r.source_type || "").toLowerCase() === "hardware" && !r.is_simulated
        );

        if (modeBadgeEl && modePillEl && modeTextEl) {
          if (hwReadings.length > 0) {
            const latestHwTs = hwReadings.reduce(
              (max, r) => (new Date(r.recorded_at) > new Date(max) ? r.recorded_at : max),
              hwReadings[0].recorded_at
            );
            const ageSec = Math.floor((Date.now() - new Date(latestHwTs).getTime()) / 1000);
            if (ageSec <= 180) {
              modeBadgeEl.className = "header-badge hardware";
              modePillEl.style.backgroundColor = "var(--status-good)";
              modeTextEl.textContent = "ESP32 Hardware Online";
              modeBadgeEl.title = `ESP32 node actively streaming hardware telemetry (${ageSec}s ago)`;
            } else {
              modeBadgeEl.className = "header-badge stale";
              modePillEl.style.backgroundColor = "var(--status-warning)";
              modeTextEl.textContent = "ESP32 Hardware (Historical)";
              modeBadgeEl.title = `Last hardware telemetry received ${window.FarmAPI.formatRelativeTime(latestHwTs)}. ESP32 node is currently idle/offline.`;
            }
          } else {
            modeBadgeEl.className = "header-badge simulation";
            modePillEl.style.backgroundColor = "var(--source-sim)";
            modeTextEl.textContent = "Simulation Mode Active";
            modeBadgeEl.title = "Serving simulated sensor telemetry";
          }
        }
      } else {
        if (freshnessEl) {
          freshnessEl.textContent = "Awaiting Telemetry";
        }
        if (modeBadgeEl && modePillEl && modeTextEl) {
          modeBadgeEl.className = "header-badge";
          modePillEl.style.backgroundColor = "var(--text-dim)";
          modeTextEl.textContent = "Awaiting Ingestion";
          modeBadgeEl.title = "No telemetry recorded yet for this species";
        }
      }

      // Record readings into chart buffer for live streaming
      readings.forEach((r) => {
        window.FarmCharts.recordReading(this.currentSpeciesId, r);
      });

      // Update Poultry Hero Metric Cards & Heat-Stress Severity Bar
      if (this.currentDomain === "poultry") {
        const tItem = readings.find((r) => r.parameter_id === "indoor_temperature");
        const rhItem = readings.find((r) => r.parameter_id === "relative_humidity");
        const valHeroT = document.getElementById("valHeroTemp");
        const valHeroRH = document.getElementById("valHeroRH");
        const badgeHeroT = document.getElementById("badgeHeroTempProv");
        const badgeHeroRH = document.getElementById("badgeHeroRHProv");
        const freshHeroT = document.getElementById("freshnessHeroTemp");
        const freshHeroRH = document.getElementById("freshnessHeroRH");

        if (tItem && valHeroT) {
          valHeroT.textContent = window.FarmAPI.formatNumber(tItem.numeric_value);
          if (freshHeroT) freshHeroT.textContent = window.FarmAPI.formatRelativeTime(tItem.recorded_at);
          if (badgeHeroT) {
            const isHw = (tItem.source_type || "").toLowerCase() === "hardware" && !tItem.is_simulated;
            badgeHeroT.className = `badge-prov ${isHw ? "hardware" : "simulated"}`;
            badgeHeroT.innerHTML = `<span class="dot"></span>${isHw ? "Hardware" : "Simulated"}`;
          }
        }
        if (rhItem && valHeroRH) {
          valHeroRH.textContent = window.FarmAPI.formatNumber(rhItem.numeric_value);
          if (freshHeroRH) freshHeroRH.textContent = window.FarmAPI.formatRelativeTime(rhItem.recorded_at);
          if (badgeHeroRH) {
            const isHw = (rhItem.source_type || "").toLowerCase() === "hardware" && !rhItem.is_simulated;
            badgeHeroRH.className = `badge-prov ${isHw ? "hardware" : "simulated"}`;
            badgeHeroRH.innerHTML = `<span class="dot"></span>${isHw ? "Hardware" : "Simulated"}`;
          }
        }

        // Heat stress calculation from NRC THI formula
        const pillStress = document.getElementById("poultryStressPill");
        const inputsText = document.getElementById("poultryThiInputs");
        const segC = document.getElementById("segComfort");
        const segMi = document.getElementById("segMild");
        const segMo = document.getElementById("segModerate");
        const segS = document.getElementById("segSevere");

        const tVal = tItem?.numeric_value;
        const rhVal = rhItem?.numeric_value;

        if (tVal !== null && tVal !== undefined && rhVal !== null && rhVal !== undefined) {
          const thi = Math.round((0.8 * tVal + (rhVal / 100.0) * (tVal - 14.4) + 46.4) * 10) / 10;
          [segC, segMi, segMo, segS].forEach((s) => s && s.classList.remove("active"));

          let levelLabel = "Comfort";
          let levelClass = "low";

          if (thi < 72.0) {
            levelLabel = "Comfort";
            levelClass = "low";
            if (segC) segC.classList.add("active");
          } else if (thi < 76.0) {
            levelLabel = "Alert (Mild)";
            levelClass = "moderate";
            if (segMi) segMi.classList.add("active");
          } else if (thi < 80.0) {
            levelLabel = "Danger";
            levelClass = "moderate";
            if (segMo) segMo.classList.add("active");
          } else {
            levelLabel = "Emergency";
            levelClass = "high";
            if (segS) segS.classList.add("active");
          }

          if (pillStress) {
            pillStress.className = `risk-pill ${levelClass}`;
            pillStress.textContent = levelLabel;
          }
          if (inputsText) {
            inputsText.textContent = `Computed from ${tVal} °C and ${rhVal} % RH (THI: ${thi})`;
          }
        } else {
          if (pillStress) {
            pillStress.className = "risk-pill";
            pillStress.textContent = "Unavailable";
          }
          if (inputsText) {
            inputsText.textContent = "Inputs unavailable: awaiting temperature and humidity telemetry";
          }
          [segC, segMi, segMo, segS].forEach((s) => s && s.classList.remove("active"));
        }
      }

      // Update Mushroom Individual Sensor Tiles
      if (this.currentDomain === "mushroom") {
        // DS18B20 probe unavailable / Awaiting detection
        // parameter_id: "substrate_moisture_index", unit: "index"
        // parameter_id: "air_quality_index", unit: "index"
        const t = readings.find((r) => r.parameter_id === "indoor_temperature");
        const rh = readings.find((r) => r.parameter_id === "relative_humidity");
        const moist = readings.find((r) => r.parameter_id === "substrate_moisture_index");
        const aqi = readings.find((r) => r.parameter_id === "air_quality_index");

        const elT = document.getElementById("valMushroomTemp");
        const elRH = document.getElementById("valMushroomRH");
        const elM = document.getElementById("valMushroomMoist");
        const elA = document.getElementById("valMushroomAQI");

        if (elT && t) elT.textContent = window.FarmAPI.formatNumber(t.numeric_value);
        if (elRH && rh) elRH.textContent = window.FarmAPI.formatNumber(rh.numeric_value);
        if (elM && moist) elM.textContent = window.FarmAPI.formatNumber(moist.numeric_value);
        if (elA && aqi) elA.textContent = window.FarmAPI.formatNumber(aqi.numeric_value);
      }

      // Render Dynamic KPI Parameter Cards
      this.renderKPIParameterCards(readings);

      // Render Historical Trends Chart
      await this.refreshHistoricalTrends();

      // Evaluate AI Predictions & Explainable Warnings
      await this.refreshAIPredictions(readings);

      // Update Thermodynamic Microclimate Differential
      await this.refreshWeatherDifferential();
    } catch (err) {
      console.error("Failed to refresh species telemetry:", err);
    }
  }

  async refreshAIPredictions(readings) {
    const container = document.getElementById("aiInsightsBody");
    const badgeEl = document.getElementById("aiModelBadge");
    const subtitleEl = document.getElementById("aiModelSubtitle");
    if (!container) return;

    if (!readings || !readings.length) {
      container.innerHTML = `<div style="color: var(--text-dim); font-size: 0.82rem; padding: 0.75rem;">Awaiting sensor telemetry to evaluate predictive intelligence...</div>`;
      if (badgeEl) badgeEl.textContent = "Awaiting Data";
      return;
    }

    const features = {};
    let isAnySim = false;
    readings.forEach((r) => {
      features[r.parameter_id] = r.numeric_value;
      if (r.is_simulated) isAnySim = true;
    });

    if (this.currentDomain === "poultry" && !features["bird_age_days"]) {
      features["bird_age_days"] = 21.0;
    }
    if (this.currentDomain === "mushroom" && !features["growth_stage"]) {
      features["growth_stage"] = "fruiting";
    }

    try {
      let pred = await window.FarmAPI.evaluatePrediction({
        domain: this.currentDomain,
        species_id: this.currentSpeciesId,
        features: features,
        is_simulated: isAnySim,
      });

      // Scientific Guard: If poultry species lacks ML model, compute Direct Formula THI
      if (
        (!pred || pred.evaluation_type === "model_unavailable") &&
        this.currentDomain === "poultry" &&
        features["indoor_temperature"] !== undefined &&
        features["relative_humidity"] !== undefined
      ) {
        const t = Number(features["indoor_temperature"]);
        const rh = Number(features["relative_humidity"]);
        if (!isNaN(t) && !isNaN(rh)) {
          const thi = Math.round((0.8 * t + (rh / 100.0) * (t - 14.4) + 46.4) * 10) / 10;
          let thiRisk = "normal";
          let thiLabel = "Thermal Comfort";
          let thiScore = 0.95;
          const thiWarnings = [];

          if (thi >= 80.0) {
            thiRisk = "critical";
            thiLabel = "Severe Heat Stress";
            thiScore = 0.20;
            thiWarnings.push({
              condition: "Critical Thermal Stress (THI ≥ 80.0)",
              severity: "critical",
              parameter: "Temperature-Humidity Index (THI)",
              observed_value: thi,
              unit: "index",
              recommended_range: "< 72.0 index",
              action: "Thermal emergency: activate tunnel exhaust fans at 100%, run evaporative cooling pads, and ensure constant cool drinking water.",
              provenance: "NRC (1971) Standard Avian Heat Stress Formula [Direct Analytical Formula]",
            });
          } else if (thi >= 72.0) {
            thiRisk = "warning";
            thiLabel = "Mild-to-Moderate Heat Stress";
            thiScore = 0.60;
            thiWarnings.push({
              condition: "Elevated Heat Stress (72.0 ≤ THI < 80.0)",
              severity: "warning",
              parameter: "Temperature-Humidity Index (THI)",
              observed_value: thi,
              unit: "index",
              recommended_range: "< 72.0 index",
              action: "Increase mechanical ventilation rate, monitor water-to-feed consumption ratio, and inspect evaporative pad water distribution.",
              provenance: "NRC (1971) Standard Avian Heat Stress Formula [Direct Analytical Formula]",
            });
          }

          pred = {
            domain: "poultry",
            species_id: this.currentSpeciesId,
            evaluation_type: "direct_formula",
            model_id: "poultry_thi_analytical",
            model_version: "1.0",
            prediction_label: thiLabel,
            risk_level: thiRisk,
            evaluation_score: thiScore,
            warnings: thiWarnings,
            status_message: "Flock heat comfort evaluated via NRC analytical Temperature-Humidity Index formula",
            limitations: "Direct analytical formula (NRC 1971). Bioclimatic heat stress screening indicator only; not a clinical or veterinary disease diagnosis.",
            is_demonstration_data: isAnySim,
          };
        }
      }

      if (!pred) return;

      // Update Header Badges with explicit method transparency
      if (badgeEl) {
        if (pred.method_type === "direct_formula" || pred.evaluation_type === "direct_formula") {
          badgeEl.className = "kpi-badge badge-hardware";
          badgeEl.textContent = "Direct Formula: THI Index (NRC)";
        } else if (pred.method_type === "rule_based" || pred.evaluation_type === "rule_engine") {
          badgeEl.className = "kpi-badge badge-dataset_import";
          badgeEl.textContent = `Rule-based Assessment: ${pred.model_id}`;
        } else if (pred.method_type === "threshold_demo") {
          badgeEl.className = "kpi-badge badge-simulation";
          badgeEl.textContent = `Threshold Demo: ${pred.model_id}`;
        } else if (pred.method_type === "trained_ml" || pred.evaluation_type === "ml_model") {
          badgeEl.className = "kpi-badge badge-simulation";
          badgeEl.textContent = `Trained ML Model: ${pred.model_id}`;
        } else if (pred.is_demonstration_data) {
          badgeEl.className = "kpi-badge badge-simulation";
          badgeEl.textContent = "Demo Input";
        } else {
          badgeEl.className = "kpi-badge badge-unavailable";
          badgeEl.textContent = "Model Unavailable";
        }
      }

      if (subtitleEl) {
        subtitleEl.textContent = pred.status_message || "Predictive intelligence evaluation completed";
      }

      if (pred.evaluation_type === "model_unavailable" || pred.evaluation_type === "insufficient_features") {
        container.innerHTML = `
          <div style="background: var(--bg-base); border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); padding: 1.25rem;">
            <div style="font-weight: 700; color: #f59e0b; margin-bottom: 0.4rem;">
              ⚠️ ${pred.evaluation_type === 'insufficient_features' ? 'Insufficient Parameters' : 'Scientific Boundary: No Trained Model Available'}
            </div>
            <p style="font-size: 0.82rem; color: var(--text-muted); line-height: 1.5;">
              ${pred.status_message}
            </p>
            ${pred.limitations ? `<div style="font-size: 0.72rem; color: var(--text-dim); margin-top: 0.5rem; border-top: 1px solid rgba(255,255,255,0.04); padding-top: 0.35rem;">Scientific Justification: ${pred.limitations}</div>` : ''}
          </div>
        `;
        return;
      }

      let riskColor = "#10b981";
      if (pred.risk_level === "critical" || pred.risk_level === "high") riskColor = "#ef4444";
      else if (pred.risk_level === "medium" || pred.risk_level === "warning") riskColor = "#f59e0b";

      let methodLabel = "Ensemble Agreement";
      if (pred.evaluation_type === "direct_formula") methodLabel = "Thermal Comfort Index";
      else if (pred.evaluation_type === "rule_engine") methodLabel = "Bioclimatic Suitability";

      const scoreDisplay = pred.evaluation_score !== null && pred.evaluation_score !== undefined
        ? `${methodLabel}: ${(pred.evaluation_score * 100).toFixed(0)}%`
        : "";

      // Alert Deduplication & Acknowledgement Logic
      const rawWarnings = pred.warnings || [];
      const seenWarningKeys = new Set();
      const uniqueWarnings = [];
      for (const w of rawWarnings) {
        // Disallow alerts for missing, NaN, or null values
        if (w.observed_value === null || w.observed_value === undefined || isNaN(w.observed_value)) {
          continue;
        }
        const dedupKey = `${w.parameter}_${w.condition}_${w.severity}`;
        if (!seenWarningKeys.has(dedupKey)) {
          seenWarningKeys.add(dedupKey);
          uniqueWarnings.push(w);
        }
      }

      const warningsHtml = uniqueWarnings.length
        ? uniqueWarnings.map((w) => {
            const alertKey = `${this.currentSpeciesId}_${w.parameter}_${w.severity}`.replace(/[^a-zA-Z0-9_]/g, "_");
            const isAck = this.acknowledgedAlerts.has(alertKey);
            const sevBadge = w.severity === "critical" ? "badge-danger" : (w.severity === "warning" ? "badge-warn" : "badge-hardware");

            return `
              <div class="ai-warning-card ${w.severity} ${isAck ? "alert-item-acknowledged" : ""}" id="alertCard_${alertKey}">
                <div class="ai-warning-title-row">
                  <span>${w.severity === "critical" ? "🚨" : "⚠️"} ${w.condition}</span>
                  <div style="display:flex; align-items:center; gap: 0.5rem;">
                    <span class="kpi-badge ${sevBadge}">${w.severity.toUpperCase()}</span>
                    <button type="button" class="btn btn-xs alert-ack-btn" title="${isAck ? 'Operator acknowledged (Browser-local; physical condition remains active)' : 'Acknowledge alert (marks notification as seen in this browser; condition remains active until telemetry normalizes)'}" onclick="window.Dashboard.acknowledgeAlert('${alertKey}')">
                      ${isAck ? "✓ Acknowledged (Local)" : "Acknowledge"}
                    </button>
                  </div>
                </div>
                <div class="ai-warning-desc">
                  <span>Domain: <b>${this.currentDomain}</b> | Species: <b>${(this.currentSpeciesId || "").replace(/_/g, " ")}</b></span><br>
                  <span>Parameter: <b>${w.parameter}</b></span> |
                  <span>Observed: <b style="color:var(--text-main);">${w.observed_value} ${w.unit || ""}</b></span>
                  ${w.recommended_range ? ` | <span>Reference Range: <code class="mono">${w.recommended_range}</code></span>` : ""}
                  ${isAck ? `<div style="font-size:0.68rem; color:var(--text-dim); margin-top:0.25rem;">ℹ️ Operator acknowledged notification (stored locally in browser session; physical hazard remains active until readings normalize).</div>` : ""}
                </div>
                <div class="ai-warning-action">
                  <b>Recommended Action:</b> ${w.action}
                </div>
                <div class="ai-warning-provenance">
                  <b>Scientific Basis:</b> ${w.provenance} ${w.is_provisional ? "(Provisional literature assumption)" : ""}
                </div>
              </div>
            `;
          }).join("")
        : `<div style="font-size: 0.8rem; color: #34d399; padding: 0.75rem; background: rgba(16,185,129,0.06); border-radius: var(--radius-sm); border: 1px solid rgba(16,185,129,0.2);">
            ✅ All evaluated parameters align with optimal bioclimatic envelopes. No adverse stress predicted.
          </div>`;

      container.innerHTML = `
        <div class="ai-insight-panel">
          <div class="ai-prediction-scorebox" style="border-left: 4px solid ${riskColor};">
            <div>
              <div class="ai-score-label">Assessment Result</div>
              <div class="ai-score-value" style="color: ${riskColor};">${pred.prediction_label}</div>
              <div style="font-size: 0.8rem; color: var(--text-muted); margin-top: 0.35rem; font-weight: 600;">
                Risk Severity: <span style="text-transform: uppercase; color: ${riskColor};">${pred.risk_level}</span>
              </div>
            </div>
            <div>
              <div style="font-size: 0.8rem; font-family: var(--font-mono); color: var(--color-primary-light);">
                ${scoreDisplay}
              </div>
              <div class="ai-model-meta">
                ${pred.is_demonstration_data ? '<span class="kpi-badge badge-simulation" style="font-size:0.65rem; margin-bottom: 0.3rem;">Simulated Inputs</span><br>' : ''}
                Engine: <code class="mono">${pred.model_id}</code> (v${pred.model_version || '1.0'})
              </div>
            </div>
          </div>

          <div>
            <div style="font-size: 0.8rem; font-weight: 700; color: var(--text-muted); margin-bottom: 0.6rem; text-transform: uppercase;">
              Active Alerts & Recommended Interventions
            </div>
            <div class="ai-warnings-list">
              ${warningsHtml}
            </div>
          </div>
        </div>
      `;
    } catch (err) {
      console.warn("Prediction evaluation failed:", err);
      container.innerHTML = `<div style="font-size: 0.8rem; color: var(--text-dim);">Prediction service unavailable: ${err.message}</div>`;
    }
  }

  renderKPIParameterCards(readings) {
    const container = document.getElementById("parameterKpiGrid");
    if (!container) return;

    const availableParams = this.currentSpeciesDetail?.available_parameters || [];
    if (!availableParams.length && !readings.length) {
      container.innerHTML = `<div class="chart-empty-state"><p>No parameters configured for this species.</p></div>`;
      return;
    }

    const readingMap = {};
    readings.forEach((r) => {
      readingMap[r.parameter_id] = r;
    });

    const allParamKeys = Array.from(new Set([...availableParams, ...Object.keys(readingMap)]));

    container.innerHTML = allParamKeys
      .map((paramId) => {
        const item = readingMap[paramId];
        const paramLabel = window.FarmAPI.getParameterLabel(paramId).toUpperCase();
        const isDs18b20 = paramId === "water_temperature" && this.currentDomain === "mushroom" || paramId === "substrate_temperature";
        const isIndex = paramId === "substrate_moisture_index" || paramId === "air_quality_index";

        if (!item || (isDs18b20 && (item.numeric_value === null || item.is_unavailable))) {
          return `
            <div class="metric-card unavailable" data-testid="metric-${paramId}">
              <div class="metric-header">
                <span class="metric-label">${paramLabel}</span>
                <span class="badge-prov"><span class="dot"></span>Unavailable</span>
              </div>
              <div class="metric-body" style="min-height:36px; align-items:center;">
                <span style="font-size:13px; color:var(--text-3); font-weight:500;">
                  ${isDs18b20 ? "Awaiting detection / Not reporting" : "Sensor not detected"}
                </span>
              </div>
              <div class="metric-footer">
                <span>${isDs18b20 ? "GPIO 18 probe not detected" : "No telemetry"}</span>
                <span>—</span>
              </div>
            </div>
          `;
        }

        const isSim = item.is_simulated || (item.source_type || "").toLowerCase() === "simulation";
        const isHw = (item.source_type || "").toLowerCase() === "hardware" && !item.is_simulated;
        const relTime = window.FarmAPI.formatRelativeTime(item.recorded_at);

        let provClass = isHw ? "hardware" : "simulated";
        let provText = isHw ? "Hardware" : "Simulated";
        let cardClass = isSim ? "metric-card simulated" : "metric-card";

        // Unit adjustment for indexes (strictly idx with Uncalibrated tag)
        let unitText = item.unit || "";
        let uncalibratedTag = "";
        if (isIndex) {
          unitText = "idx";
          uncalibratedTag = `<span class="badge-prov uncalibrated" style="font-size:10px; margin-left:6px;">Uncalibrated</span>`;
        }

        return `
          <div class="${cardClass}" data-testid="metric-${paramId}">
            <div class="metric-header">
              <span class="metric-label">${paramLabel}</span>
              <span class="badge-prov ${provClass}">
                <span class="dot"></span>${provText}
              </span>
            </div>
            <div class="metric-body">
              <span class="metric-value num">${window.FarmAPI.formatNumber(item.numeric_value)}</span>
              <span class="metric-unit">${unitText}</span>
              ${uncalibratedTag}
            </div>
            <div class="metric-footer">
              <span>Unit #${item.farm_unit_id || 1}</span>
              <span class="num">${relTime}</span>
            </div>
          </div>
        `;
      })
      .join("");
  }

  setupTimeRangeControls() {
    const rangeBtns = document.querySelectorAll(".time-range-btn");
    rangeBtns.forEach((btn) => {
      btn.addEventListener("click", async () => {
        rangeBtns.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        this.selectedTimeRange = btn.getAttribute("data-range") || "24h";
        await this.refreshHistoricalTrends();
      });
    });
  }

  async refreshHistoricalTrends() {
    if (!this.currentDomain || !this.currentSpeciesId) return;

    const canvas = document.getElementById("domainTimeSeriesChart");
    if (!canvas) return;

    const bounds = window.FarmAPI.computeTimeRangeDates(this.selectedTimeRange);
    const storageBadge = document.getElementById("chartStorageBadge");

    try {
      const historyRes = await window.FarmAPI.getTelemetryHistory({
        farmUnitId: this.getDefaultFarmUnitId(),
        speciesId: this.currentSpeciesId,
        startTime: bounds.startTime,
        endTime: bounds.endTime,
        limit: 200,
      });

      const readings = historyRes?.readings || [];

      window.FarmCharts.renderHistoricalTimeseries("domainTimeSeriesChart", {
        domain: this.currentDomain,
        speciesId: this.currentSpeciesId,
        readings: readings,
        rangeKey: this.selectedTimeRange,
        emptyContainerId: "chartEmptyState",
      });

      if (this.currentDomain === "mushroom" && document.getElementById("mushroomIndexesChart")) {
        window.FarmCharts.renderHistoricalTimeseries("mushroomIndexesChart", {
          domain: "mushroom",
          speciesId: this.currentSpeciesId,
          readings: readings,
          rangeKey: this.selectedTimeRange,
          chartType: "indexes",
        });
      }

      if (storageBadge) {
        const isPersistent = historyRes?.storage_mode === "persistent_mysql";
        storageBadge.className = isPersistent ? "kpi-badge badge-hardware" : "kpi-badge badge-simulation";
        storageBadge.textContent = isPersistent ? "💾 MySQL History" : "⚠️ Ephemeral Buffer";
        storageBadge.title = isPersistent
          ? `Verified persistent MySQL storage (${historyRes.total_count || 0} total records in filter)`
          : "In-memory telemetry buffer. Data will not survive server restart.";
      }
    } catch (err) {
      console.warn("Failed to load historical telemetry:", err);
      const emptyEl = document.getElementById("chartEmptyState");
      if (emptyEl) {
        emptyEl.style.display = "flex";
        const p = emptyEl.querySelector("p");
        if (p) p.innerHTML = `<span style="color:#ef4444;">Historical telemetry query failed: ${err.message}</span>`;
      }
    }
  }

  renderDomainChart() {
    // Delegates to the full historical timeseries renderer
    this.refreshHistoricalTrends();
  }

  // ============================================================================
  // WEATHER WIDGET & DIFFERENTIAL CONTROLLER
  // ============================================================================

  async refreshWeatherWidget() {
    try {
      const weather = await window.FarmAPI.getCurrentWeather(16.7107, 81.0952);
      if (!weather) return;

      const setVal = (id, val) => {
        const el = document.getElementById(id);
        if (el) el.textContent = val;
      };

      setVal("weatherTemp", window.FarmAPI.formatNumber(weather.ambient_temperature_c));
      setVal("weatherHumidity", `${window.FarmAPI.formatNumber(weather.relative_humidity_pct)}%`);
      setVal("weatherCondition", weather.weather_condition || "Clear");
      setVal("weatherRain", `${window.FarmAPI.formatNumber(weather.precipitation_rate_mm_h)} mm/h`);
      setVal("weatherSolar", `${window.FarmAPI.formatNumber(weather.solar_radiation_w_m2, 0)} W/m²`);
      setVal("weatherWind", `${window.FarmAPI.formatNumber(weather.wind_speed_m_s)} m/s`);

      const providerEl = document.getElementById("weatherProviderName");
      if (providerEl) {
        if (weather.is_mock) {
          providerEl.textContent = "Offline Mock Weather";
          providerEl.className = "weather-condition-pill mock-mode";
          providerEl.title = `Simulated diurnal weather model for offline development (${weather.source_provider})`;
        } else {
          const staleTag = weather.is_stale ? " (Stale)" : "";
          const ageTag = weather.cache_age_seconds !== null && weather.cache_age_seconds !== undefined ? ` [${Math.round(weather.cache_age_seconds)}s old]` : "";
          providerEl.textContent = `Live: ${weather.source_provider}${staleTag}`;
          providerEl.className = `weather-condition-pill ${weather.is_stale ? "mock-mode" : "live-mode"}`;
          providerEl.title = `Real-time meteorological observations via Open-Meteo API${ageTag}`;
        }
      }

      // Also refresh thermodynamic microclimate differential
      await this.refreshWeatherDifferential();
    } catch (err) {
      console.warn("Weather widget fetch failed:", err);
    }
  }

  async refreshWeatherDifferential() {
    if (this.currentPage === "overview" || !this.currentDomain) return;

    const panel = document.getElementById("weatherDifferentialPanel");
    if (!panel) return;

    try {
      const indoorTemp = this.latestIndoorMetrics.temp;
      const indoorRh = this.latestIndoorMetrics.rh;

      const diff = await window.FarmAPI.getWeatherDifferential(indoorTemp, indoorRh, 16.7107, 81.0952);
      if (!diff) return;

      const badge = document.getElementById("weatherDiffBadge");
      const tempEl = document.getElementById("weatherDiffTemp");
      const rhEl = document.getElementById("weatherDiffRh");
      const coolingEl = document.getElementById("weatherDiffCooling");
      const adviceEl = document.getElementById("weatherDiffAdvice");

      if (badge) {
        if (diff.is_live_weather) {
          badge.className = "kpi-badge badge-hardware";
          badge.textContent = "Live Gradient";
        } else {
          badge.className = "kpi-badge badge-simulation";
          badge.textContent = "Offline Model";
        }
      }

      if (tempEl) {
        if (diff.temp_differential_c !== null && diff.temp_differential_c !== undefined) {
          const sign = diff.temp_differential_c > 0 ? "+" : "";
          tempEl.textContent = `${sign}${diff.temp_differential_c.toFixed(1)} °C`;
          tempEl.style.color = Math.abs(diff.temp_differential_c) > 4 ? "#ef4444" : "var(--color-primary-light)";
        } else {
          tempEl.textContent = "— °C";
          tempEl.style.color = "var(--text-dim)";
        }
      }

      if (rhEl) {
        if (diff.rh_differential_pct !== null && diff.rh_differential_pct !== undefined) {
          const sign = diff.rh_differential_pct > 0 ? "+" : "";
          rhEl.textContent = `${sign}${diff.rh_differential_pct.toFixed(1)} %`;
        } else {
          rhEl.textContent = "— %";
        }
      }

      if (coolingEl) {
        coolingEl.textContent = diff.cooling_status || diff.cooling_potential || "Balanced";
      }

      if (adviceEl) {
        adviceEl.innerHTML = `<b>Microclimate Analysis:</b> ${diff.ventilation_recommendation || "Maintain standard operational envelope"}`;
      }
    } catch (err) {
      console.warn("Weather differential calculation error:", err);
    }
  }

  acknowledgeAlert(alertKey) {
    if (!alertKey) return;
    if (this.acknowledgedAlerts.has(alertKey)) {
      this.acknowledgedAlerts.delete(alertKey);
    } else {
      this.acknowledgedAlerts.add(alertKey);
    }

    try {
      localStorage.setItem("ack_alerts", JSON.stringify(Array.from(this.acknowledgedAlerts)));
    } catch (e) {
      console.warn("Could not save alert state to localStorage:", e);
    }

    if (this.lastTelemetryReadings && this.lastTelemetryReadings.length) {
      this.refreshAIPredictions(this.lastTelemetryReadings);
    }
  }

  // ============================================================================
  // TELEMETRY SIMULATOR MODAL INTEGRATION
  // ============================================================================

  setupSimulatorModal() {
    const modal = document.getElementById("simModal");
    const openBtns = document.querySelectorAll(".btn-open-sim");
    const closeBtn = document.getElementById("simModalClose");
    const cancelBtn = document.getElementById("simModalCancel");
    const submitBtn = document.getElementById("simModalSubmit");
    const form = document.getElementById("simForm");

    if (!modal) return;

    openBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        modal.classList.add("active");
        const speciesSel = document.getElementById("simSpeciesSelect");
        if (speciesSel && this.currentSpeciesId) {
          speciesSel.value = this.currentSpeciesId;
        }
      });
    });

    const closeModal = () => modal.classList.remove("active");
    if (closeBtn) closeBtn.addEventListener("click", closeModal);
    if (cancelBtn) cancelBtn.addEventListener("click", closeModal);

    if (submitBtn && form) {
      submitBtn.addEventListener("click", async () => {
        const species = document.getElementById("simSpeciesSelect")?.value || "rohu";
        const farmUnitId = parseInt(document.getElementById("simFarmUnitId")?.value || "1", 10);
        const scenario = document.getElementById("simScenario")?.value || "normal";
        submitBtn.disabled = true;
        submitBtn.textContent = "Injecting...";

        try {
          await this.triggerSimulationPayload(species, farmUnitId, scenario);
          closeModal();
          // Instant refresh
          if (this.currentPage === "overview") {
            await this.refreshOverviewData();
          } else {
            await this.refreshSpeciesTelemetry();
          }
        } catch (err) {
          alert(`Simulation error: ${err.message}`);
        } finally {
          submitBtn.disabled = false;
          submitBtn.textContent = "Simulate & Post";
        }
      });
    }
  }

  /**
   * Generates realistic simulated readings adhering strictly to profiles
   * and posts to /api/v1/telemetry
   * Supports normal, warning, and critical scenarios across all 12 species.
   */
  async triggerSimulationPayload(speciesId, farmUnitId = 1, scenario = "normal") {
    const profiles = {
      // Aquaculture (4 species)
      tilapia: [
        { parameter_id: "water_temperature", unit: "°C", normal: 27.5, warning: 32.5, critical: 36.5, jitter: 0.4 },
        { parameter_id: "dissolved_oxygen", unit: "mg/L", normal: 5.8, warning: 4.2, critical: 2.6, jitter: 0.2 },
        { parameter_id: "ph_level", unit: "pH", normal: 7.4, warning: 8.6, critical: 9.4, jitter: 0.1 },
        { parameter_id: "turbidity_ntu", unit: "NTU", normal: 14.5, warning: 38.0, critical: 68.0, jitter: 2.0 },
      ],
      rohu: [
        { parameter_id: "water_temperature", unit: "°C", normal: 28.2, warning: 32.8, critical: 36.0, jitter: 0.4 },
        { parameter_id: "dissolved_oxygen", unit: "mg/L", normal: 6.2, warning: 4.5, critical: 2.8, jitter: 0.2 },
        { parameter_id: "ph_level", unit: "pH", normal: 7.8, warning: 8.7, critical: 9.2, jitter: 0.1 },
        { parameter_id: "turbidity_secchi", unit: "cm", normal: 28.0, warning: 18.0, critical: 11.0, jitter: 1.5 },
      ],
      catla: [
        { parameter_id: "water_temperature", unit: "°C", normal: 28.5, warning: 33.2, critical: 36.5, jitter: 0.4 },
        { parameter_id: "dissolved_oxygen", unit: "mg/L", normal: 6.5, warning: 4.6, critical: 2.7, jitter: 0.2 },
        { parameter_id: "ph_level", unit: "pH", normal: 7.9, warning: 8.8, critical: 9.3, jitter: 0.1 },
        { parameter_id: "turbidity_secchi", unit: "cm", normal: 30.0, warning: 19.0, critical: 10.0, jitter: 1.5 },
      ],
      common_carp: [
        { parameter_id: "water_temperature", unit: "°C", normal: 23.5, warning: 29.5, critical: 34.0, jitter: 0.4 },
        { parameter_id: "dissolved_oxygen", unit: "mg/L", normal: 5.4, warning: 3.8, critical: 2.2, jitter: 0.2 },
        { parameter_id: "ph_level", unit: "pH", normal: 7.3, warning: 8.6, critical: 9.1, jitter: 0.1 },
        { parameter_id: "turbidity_ntu", unit: "NTU", normal: 24.0, warning: 52.0, critical: 85.0, jitter: 2.5 },
      ],
      // Poultry (4 species)
      broiler_chicken: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 22.5, warning: 28.5, critical: 34.5, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 62.0, warning: 76.0, critical: 86.0, jitter: 1.5 },
        { parameter_id: "ammonia_ppm", unit: "ppm", normal: 8.5, warning: 19.5, critical: 32.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 145.0, warning: 240.0, critical: 380.0, jitter: 5.0 },
      ],
      layer_chicken: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 21.0, warning: 28.0, critical: 34.0, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 58.0, warning: 74.0, critical: 84.0, jitter: 1.5 },
        { parameter_id: "light_intensity", unit: "lux", normal: 25.0, warning: 8.0, critical: 2.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 160.0, warning: 235.0, critical: 360.0, jitter: 5.0 },
      ],
      country_chicken_desi: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 25.0, warning: 32.5, critical: 38.0, jitter: 0.5 },
        { parameter_id: "relative_humidity", unit: "%", normal: 55.0, warning: 72.0, critical: 82.0, jitter: 1.5 },
        { parameter_id: "air_quality_index", unit: "index", normal: 85.0, warning: 185.0, critical: 320.0, jitter: 4.0 },
      ],
      turkey: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 19.5, warning: 26.5, critical: 33.0, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 59.0, warning: 75.0, critical: 85.0, jitter: 1.5 },
        { parameter_id: "air_quality_index", unit: "index", normal: 130.0, warning: 220.0, critical: 350.0, jitter: 5.0 },
      ],
      // Mushroom (4 species)
      oyster_mushroom: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 20.5, warning: 26.5, critical: 32.0, jitter: 0.3 },
        { parameter_id: "relative_humidity", unit: "%", normal: 88.5, warning: 73.0, critical: 58.0, jitter: 1.0 },
        { parameter_id: "substrate_temperature", unit: "°C", normal: 21.8, warning: 27.5, critical: 33.5, jitter: 0.3 },
        { parameter_id: "substrate_moisture_index", unit: "index", normal: 68.0, warning: 54.0, critical: 42.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 110.0, warning: 220.0, critical: 350.0, jitter: 5.0 },
        { parameter_id: "co2_ppm", unit: "ppm", normal: 740.0, warning: 1450.0, critical: 2400.0, jitter: 20.0 },
      ],
      button_mushroom: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 16.5, warning: 21.5, critical: 26.5, jitter: 0.3 },
        { parameter_id: "relative_humidity", unit: "%", normal: 87.0, warning: 74.0, critical: 60.0, jitter: 1.0 },
        { parameter_id: "substrate_temperature", unit: "°C", normal: 18.0, warning: 23.5, critical: 29.0, jitter: 0.3 },
        { parameter_id: "co2_ppm", unit: "ppm", normal: 980.0, warning: 1850.0, critical: 2900.0, jitter: 25.0 },
      ],
      milky_mushroom: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 31.5, warning: 24.0, critical: 18.5, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 82.5, warning: 68.0, critical: 52.0, jitter: 1.0 },
        { parameter_id: "substrate_temperature", unit: "°C", normal: 30.5, warning: 23.0, critical: 18.0, jitter: 0.3 },
      ],
      shiitake: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 18.0, warning: 24.5, critical: 30.0, jitter: 0.3 },
        { parameter_id: "relative_humidity", unit: "%", normal: 84.0, warning: 70.0, critical: 55.0, jitter: 1.0 },
        { parameter_id: "substrate_temperature", unit: "°C", normal: 19.0, warning: 25.5, critical: 31.0, jitter: 0.3 },
        { parameter_id: "co2_ppm", unit: "ppm", normal: 820.0, warning: 1650.0, critical: 2600.0, jitter: 20.0 },
      ],
    };

    const speciesConfig = profiles[speciesId] || profiles["rohu"];
    const mode = ["normal", "warning", "critical"].includes(scenario) ? scenario : "normal";

    const readings = speciesConfig.map((item) => {
      const base = item[mode] !== undefined ? item[mode] : item.normal;
      const jitterVal = (Math.random() * 2 - 1) * (item.jitter || 0.2);
      const val = Math.round((base + jitterVal) * 100) / 100;
      return {
        parameter_id: item.parameter_id,
        numeric_value: val,
        unit: item.unit,
      };
    });

    const payload = {
      farm_unit_id: farmUnitId,
      species_id: speciesId,
      source_type: "simulation",
      is_simulated: true,
      device_uuid: `sim-${speciesId}-${mode}-ui`,
      readings: readings,
    };

    return window.FarmAPI.ingestTelemetry(payload);
  }

  /**
   * Start recurring polling cycles
   */
  startPolling() {
    this.stopPolling();

    // Telemetry Polling (every 5 seconds)
    this.telemetryTimer = setInterval(async () => {
      if (this.currentPage === "overview") {
        await this.refreshOverviewData();
      } else {
        await this.refreshSpeciesTelemetry();
      }
    }, this.pollInterval);

    // Weather Polling (every 30 seconds)
    this.weatherTimer = setInterval(async () => {
      await this.refreshWeatherWidget();
    }, this.weatherInterval);
  }

  stopPolling() {
    if (this.telemetryTimer) clearInterval(this.telemetryTimer);
    if (this.weatherTimer) clearInterval(this.weatherTimer);
  }
}

// Instantiate on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  window.Dashboard = new FarmDashboardController();
  window.Dashboard.init();
});
