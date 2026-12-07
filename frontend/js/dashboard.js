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
    this.setupPrototypeToggle();
    this.refreshAlertsCounter();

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
        this.refreshAlertsCounter();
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
        await this.refreshAlertsCounter();
        setTimeout(() => { refreshBtn.style.transform = ""; }, 300);
      });
    }

    // Start background polling
    this.startPolling();
  }

  /**
   * Prototype Demonstration Mode Toggle
   */
  async setupPrototypeToggle() {
    const toggleBtn = document.getElementById("btnProtoToggle");
    const toggleLabel = document.getElementById("protoToggleLabel");
    if (!toggleBtn) return;

    const updateState = (enabled) => {
      if (enabled) {
        toggleBtn.classList.add("active");
        toggleBtn.setAttribute("aria-pressed", "true");
        if (toggleLabel) toggleLabel.textContent = "Prototype Mode: ON";
        toggleBtn.title = "Prototype Demonstration Mode is ON (generating simulated readings for unavailable sensors). Click to switch to strict Hardware-only mode.";
      } else {
        toggleBtn.classList.remove("active");
        toggleBtn.setAttribute("aria-pressed", "false");
        if (toggleLabel) toggleLabel.textContent = "Prototype Mode: OFF";
        toggleBtn.title = "Prototype Demonstration Mode is OFF (strict hardware-only: missing sensors show Unavailable). Click to enable prototype demonstration mode.";
      }
    };

    try {
      const status = await window.FarmAPI.getPrototypeMode();
      updateState(status.enabled);
    } catch (e) {
      console.warn("Could not check prototype mode status:", e);
    }

    toggleBtn.addEventListener("click", async () => {
      toggleBtn.disabled = true;
      try {
        const isCurrentlyActive = toggleBtn.classList.contains("active");
        const res = await window.FarmAPI.togglePrototypeMode(!isCurrentlyActive);
        updateState(res.enabled);
        if (this.currentPage === "overview") {
          await this.refreshOverviewData();
        } else {
          await this.refreshSpeciesTelemetry();
        }
      } catch (err) {
        console.error("Failed to toggle prototype mode:", err);
      } finally {
        toggleBtn.disabled = false;
      }
    });
  }

  /**
   * Update Sidebar Alert Counter Badge
   */
  async refreshAlertsCounter() {
    const counterEl = document.getElementById("sidebarAlertCounter");
    if (!counterEl) return;
    try {
      const summary = await window.FarmAPI.getAlertsSummary();
      const count = summary.active_count || 0;
      counterEl.textContent = count;
      counterEl.style.display = count > 0 ? "inline-block" : "none";
    } catch (e) {
      // silent fallback
    }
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

    // Self-heal stale browser-cached HTML sidebar markup if old order is still in disk cache
    const sidebarNav = document.querySelector(".sidebar-nav");
    if (sidebarNav) {
      const expectedNav = [
        { href: "/", icon: "#icon-overview", label: "Overview" },
        { href: "/alerts.html", icon: "#icon-bell", label: "Alerts", hasCounter: true },
        { href: "/poultry.html", icon: "#icon-poultry", label: "Poultry" },
        { href: "/mushroom.html", icon: "#icon-mushroom", label: "Mushroom" },
        { href: "/aquaculture.html", icon: "#icon-aquaculture", label: "Aquaculture" },
      ];
      const existingLinks = Array.from(sidebarNav.querySelectorAll("a.nav-link"));
      const existingLabels = existingLinks.map((a) => {
        const s = a.querySelector("span:not(.nav-counter)");
        return s ? s.textContent.trim() : a.textContent.trim();
      });
      const expectedLabels = expectedNav.map((e) => e.label);
      const isOutdated =
        existingLabels.length !== expectedLabels.length ||
        existingLabels.some((lbl, idx) => lbl !== expectedLabels[idx]);

      if (isOutdated) {
        existingLinks.forEach((a) => a.remove());
        const fragment = document.createDocumentFragment();
        expectedNav.forEach((item) => {
          const a = document.createElement("a");
          a.href = item.href;
          a.className = "nav-link";
          a.innerHTML = `<svg class="icon"><use href="${item.icon}"></use></svg><span>${item.label}</span>${
            item.hasCounter ? '<span class="nav-counter" id="sidebarAlertCounter" style="display:none;">0</span>' : ""
          }`;
          fragment.appendChild(a);
        });
        sidebarNav.prepend(fragment);

        const reloadKey = `agrisense_html_cache_healed_${window.location.pathname}`;
        if (!sessionStorage.getItem(reloadKey)) {
          sessionStorage.setItem(reloadKey, "1");
          fetch(window.location.href, { cache: "reload" })
            .then(() => window.location.reload())
            .catch(() => {});
        }
      }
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
        link.setAttribute("aria-current", "page");
      } else {
        link.classList.remove("active");
        link.removeAttribute("aria-current");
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
    this._userSelectedOverviewTab = false;

    // Setup domain trends tab switches
    const tabAqua = document.getElementById("tabTrendsAqua");
    const tabPoultry = document.getElementById("tabTrendsPoultry");
    const tabMushroom = document.getElementById("tabTrendsMushroom");

    const setTab = async (domain, activeBtn, fromUser = true) => {
      if (fromUser) this._userSelectedOverviewTab = true;
      this.overviewActiveDomain = domain;
      [tabAqua, tabPoultry, tabMushroom].forEach((btn) => {
        if (!btn) return;
        btn.classList.remove("active");
        btn.setAttribute("aria-selected", "false");
      });
      if (activeBtn) {
        activeBtn.classList.add("active");
        activeBtn.setAttribute("aria-selected", "true");
      }
      await this.refreshOverviewTrends({ autoFallbackToActive: !fromUser });
    };

    if (tabAqua) tabAqua.addEventListener("click", () => setTab("aquaculture", tabAqua, true));
    if (tabPoultry) tabPoultry.addEventListener("click", () => setTab("poultry", tabPoultry, true));
    if (tabMushroom) tabMushroom.addEventListener("click", () => setTab("mushroom", tabMushroom, true));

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
    await this.refreshOverviewTrends({ autoFallbackToActive: true });
  }

  async refreshOverviewTrends(options = {}) {
    const canvas = document.getElementById("overviewTrendsChart");
    if (!canvas) return;

    const getDomainConfig = (domain) => {
      if (domain === "poultry") return { domain: "poultry", species: "broiler_chicken", farmUnitId: 2, tabId: "tabTrendsPoultry" };
      if (domain === "mushroom") return { domain: "mushroom", species: "oyster_mushroom", farmUnitId: 3, tabId: "tabTrendsMushroom" };
      return { domain: "aquaculture", species: "rohu", farmUnitId: 1, tabId: "tabTrendsAqua" };
    };

    const bounds = window.FarmAPI.computeTimeRangeDates(this.selectedTimeRange);
    let cfg = getDomainConfig(this.overviewActiveDomain || "aquaculture");

    try {
      let historyRes = await window.FarmAPI.getTelemetryHistory({
        farmUnitId: cfg.farmUnitId,
        speciesId: cfg.species,
        startTime: bounds.startTime,
        endTime: bounds.endTime,
        limit: 120,
      });

      // On initial load, automatically switch to an active hardware domain if default has no window rows
      if (options.autoFallbackToActive && !this._userSelectedOverviewTab && (!historyRes?.readings || historyRes.readings.length === 0)) {
        for (const candidate of ["mushroom", "poultry"]) {
          const candCfg = getDomainConfig(candidate);
          const candRes = await window.FarmAPI.getTelemetryHistory({
            farmUnitId: candCfg.farmUnitId,
            startTime: bounds.startTime,
            endTime: bounds.endTime,
            limit: 120,
          });
          if (candRes?.readings && candRes.readings.length > 0) {
            cfg = candCfg;
            this.overviewActiveDomain = candidate;
            historyRes = candRes;
            ["tabTrendsAqua", "tabTrendsPoultry", "tabTrendsMushroom"].forEach((id) => {
              const btn = document.getElementById(id);
              if (!btn) return;
              const isAct = id === candCfg.tabId;
              btn.classList.toggle("active", isAct);
              btn.setAttribute("aria-selected", isAct ? "true" : "false");
            });
            break;
          }
        }
      }

      window.FarmCharts.renderHistoricalTimeseries("overviewTrendsChart", {
        domain: cfg.domain,
        speciesId: cfg.species,
        readings: historyRes?.readings || [],
        rangeKey: this.selectedTimeRange,
        emptyContainerId: "chartEmptyState",
        tableContainerId: "overviewTableContainer",
      });
    } catch (e) {
      console.warn("Could not load overview trends:", e);
    }
  }

  async refreshOverviewData() {
    if (this._isRefreshingOverview) return;
    this._isRefreshingOverview = true;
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

      const applyOverviewUnit = (unitObj, metricsCfg, badgeId, badgeTextId) => {
        if (!unitObj || !unitObj.latest_metrics) return;
        metricsCfg.forEach(({ paramId, elId, unit }) => {
          const m = unitObj.latest_metrics.find((x) => x.parameter_id === paramId);
          const el = document.getElementById(elId);
          if (!el) return;
          if (!m || m.numeric_value === null || m.is_unavailable) {
            el.innerHTML = `<span style="font-size:15px; color:var(--text-3);">Unavailable</span>`;
          } else {
            el.innerHTML = `${window.FarmAPI.formatNumber(m.numeric_value)} <span class="metric-unit">${unit}</span>`;
          }
        });
        const primaryMetric = unitObj.latest_metrics.find((x) => x.parameter_id === metricsCfg[0].paramId);
        const prov = this.getProvenanceDisplay(primaryMetric);
        const badgeEl = document.getElementById(badgeId);
        const badgeTextEl = document.getElementById(badgeTextId);
        if (badgeEl && badgeTextEl) {
          badgeEl.className = `badge-prov ${prov.badgeClass}`;
          badgeTextEl.textContent = prov.badgeText;
        }
      };

      applyOverviewUnit(
        aquaUnit,
        [
          { paramId: "water_temperature", elId: "valAquaTemp", unit: "°C" },
          { paramId: "dissolved_oxygen", elId: "valAquaDO", unit: "mg/L" },
        ],
        "badgeAquaProv",
        "badgeAquaProvText"
      );

      applyOverviewUnit(
        poultryUnit,
        [
          { paramId: "indoor_temperature", elId: "valPoultryTemp", unit: "°C" },
          { paramId: "relative_humidity", elId: "valPoultryRH", unit: "%" },
        ],
        "badgePoultryProv",
        "badgePoultryProvText"
      );

      applyOverviewUnit(
        mushroomUnit,
        [
          { paramId: "indoor_temperature", elId: "valMushroomTemp", unit: "°C" },
          { paramId: "relative_humidity", elId: "valMushroomRH", unit: "%" },
        ],
        "badgeMushroomProv",
        "badgeMushroomProvText"
      );

      // Fetch summary, full alerts list, and real hardware status in parallel
      const [alertsRes, hwStatus] = await Promise.all([
        window.FarmAPI.getAlerts({ limit: 200 }).catch(() => ({ alerts: [], summary: {} })),
        window.FarmAPI.getHardwareStatus().catch(() => null),
      ]);
      const sortedAlerts = this._sortAlertsByPriority(alertsRes.alerts || []);

      // Update Edge Devices & Data Sources table honestly from unit telemetry + hardware status
      const devicesBody = document.getElementById("devicesTableBody");
      if (devicesBody && units.length > 0) {
        const orderedUnits = [mushroomUnit, poultryUnit, aquaUnit].filter(Boolean);
        devicesBody.innerHTML = orderedUnits
          .map((u, idx) => {
            const unitId = u.id ?? u.farm_unit_id ?? (idx + 1);
            const metrics = u.latest_metrics || [];
            const availableMetrics = metrics.filter((m) => !m.is_unavailable && m.numeric_value !== null);
            const hasHw = availableMetrics.some((m) => ["hardware", "ambient_proxy"].includes((m.source_type || "").toLowerCase()) && !m.is_simulated);
            const hasSim = availableMetrics.some((m) => m.is_simulated);
            const provClass = hasHw ? "hardware" : "simulated";
            const provText = hasHw ? (u.domain_code === "aquaculture" ? "Hybrid / Proxy" : "Hardware") : "Simulated";
            const tsMetric = availableMetrics[0];
            const lastRel = tsMetric ? window.FarmAPI.formatRelativeTime(tsMetric.recorded_at) : "Awaiting";
            const isFirst = idx === 0;
            const unitDomain = (u.domain_code || "").charAt(0).toUpperCase() + (u.domain_code || "").slice(1);
            return `
              <tr>
                <td style="font-weight:600; font-family:var(--font-mono); font-size:12px;">${hwStatus?.com_port ? `ESP32 (${hwStatus.com_port})` : `ESP32-NODE-0${unitId}`}</td>
                <td>Unit #${unitId} &bull; ${unitDomain}</td>
                <td class="num" ${isFirst ? 'id="deviceLastReading"' : ""}>${lastRel}</td>
                <td><span class="badge-prov ${provClass}" ${isFirst ? 'id="deviceBadgeProv"' : ""}>${provText}</span></td>
                <td><span class="num">${availableMetrics.length} of ${metrics.length || availableMetrics.length} reporting${hasHw && hasSim ? " (hybrid)" : ""}</span></td>
                <td><span style="color:var(--ok); font-weight:500;">Persistent MySQL</span></td>
              </tr>
            `;
          })
          .join("");
      }

      // Update Overview Health Summary (summary metrics only), Parameter Snapshot & Status
      this.renderFarmHealthSummary({
        scope: "farm",
        summary,
        alerts: sortedAlerts,
        hwStatus,
      });
      this.renderOverviewParametersSnapshot(summary.farm_units || [], sortedAlerts);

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
    } finally {
      this._isRefreshingOverview = false;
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

    // Sync segmented button highlight & ARIA state
    document.querySelectorAll("#speciesSegmentedControl .btn-seg").forEach((btn) => {
      const isMatch = btn.getAttribute("data-species") === speciesId;
      btn.classList.toggle("active", isMatch);
      btn.setAttribute("aria-selected", isMatch ? "true" : "false");
    });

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

    const unitTextEl = document.getElementById("farmUnitText");
    if (unitTextEl && detail.common_name) {
      if (this.currentDomain === "poultry") unitTextEl.textContent = `Unit #2 • ${detail.common_name} Shed`;
      else if (this.currentDomain === "aquaculture") unitTextEl.textContent = `Unit #1 • ${detail.common_name} Pond`;
      else if (this.currentDomain === "mushroom") unitTextEl.textContent = `Unit #3 • ${detail.common_name} Room`;
    }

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
    if (this._isRefreshingSpecies) return;
    this._isRefreshingSpecies = true;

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
        const parseTs = (ts) => (window.FarmAPI.parseUtcDate(ts)?.getTime() || 0);
        const latestTs = readings.reduce((max, r) => (parseTs(r.recorded_at) > parseTs(max) ? r.recorded_at : max), readings[0].recorded_at);
        if (freshnessEl) {
          freshnessEl.textContent = `Latest: ${window.FarmAPI.formatRelativeTime(latestTs)}`;
        }

        const hwReadings = readings.filter(
          (r) =>
            ((r.source_type || "").toLowerCase() === "hardware" ||
              (r.source_type || "").toLowerCase() === "ambient_proxy") &&
            !r.is_simulated &&
            !r.is_unavailable
        );

        if (modeBadgeEl && modePillEl && modeTextEl) {
          if (hwReadings.length > 0) {
            const latestHwTs = hwReadings.reduce(
              (max, r) => (parseTs(r.recorded_at) > parseTs(max) ? r.recorded_at : max),
              hwReadings[0].recorded_at
            );
            const ageSec = Math.max(0, Math.floor((Date.now() - parseTs(latestHwTs)) / 1000));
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
        const nh3Item = readings.find((r) => r.parameter_id === "ammonia_ppm");

        this.applyHeroTileState("cardPoultryHeroTemp", "valHeroTemp", "badgeHeroTempProv", "freshnessHeroTemp", tItem);
        this.applyHeroTileState("cardPoultryHeroRH", "valHeroRH", "badgeHeroRHProv", "freshnessHeroRH", rhItem);
        this.applyHeroTileState("cardPoultryHeroAmmonia", "valHeroAmmonia", "badgeHeroAmmoniaProv", "freshnessHeroAmmonia", nh3Item);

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
        const co2 = readings.find((r) => r.parameter_id === "co2_ppm");

        this.applyHeroTileState("cardMushroomTemp", "valMushroomTemp", "badgeMushroomTempProv", null, t);
        this.applyHeroTileState("cardMushroomRH", "valMushroomRH", "badgeMushroomRHProv", null, rh);
        this.applyHeroTileState("cardMushroomMoist", "valMushroomMoist", "badgeMushroomMoistProv", null, moist);
        this.applyHeroTileState("cardMushroomAQI", "valMushroomAQI", "badgeMushroomAQIProv", null, aqi);
        this.applyHeroTileState("cardMushroomCO2", "valMushroomCO2", "badgeMushroomCO2Prov", null, co2);
      }

      // Render Dynamic KPI Parameter Cards
      this.renderKPIParameterCards(readings);

      // Render Alert-First Domain Health Summary, Active Alerts & Recommended Actions
      const [domainAlertsRes, hwStatus, healthRes] = await Promise.all([
        window.FarmAPI.getAlerts({ domain: this.currentDomain, limit: 100 }).catch(() => ({ alerts: [] })),
        window.FarmAPI.getHardwareStatus().catch(() => null),
        window.FarmAPI.getHealth().catch(() => null),
      ]);
      if (window.StatusCluster) {
        window.StatusCluster.update(healthRes, readings);
      }
      const sortedDomainAlerts = this._sortAlertsByPriority(domainAlertsRes.alerts || []);
      this.renderFarmHealthSummary({
        scope: "domain",
        readings,
        alerts: sortedDomainAlerts,
        hwStatus,
      });
      this.renderPriorityAlertsPanel(
        "domainAlertsContainer",
        sortedDomainAlerts.filter((a) => a.status !== "resolved").length
          ? sortedDomainAlerts.filter((a) => a.status !== "resolved")
          : sortedDomainAlerts.slice(0, 4),
        `No active or recent alerts for ${this.currentDomain}. Current thresholds are in safe range.`
      );
      this.renderRecommendedActionsPanel("domainRecommendedActions", sortedDomainAlerts);

      // Update Aquaculture Parameter Availability Matrix dynamically from live readings
      const aquaMatrixBody = document.getElementById("aquaParamMatrixBody");
      if (aquaMatrixBody && this.currentDomain === "aquaculture") {
        const matrixParams = ["water_temperature", "dissolved_oxygen", "ph_level", "turbidity_ntu", "ammonia_mg_l"];
        const rowsHtml = matrixParams
          .map((pid) => {
            const item = readings.find((r) => r.parameter_id === pid);
            const prov = this.getProvenanceDisplay(item);
            const label = window.FarmAPI.getParameterLabel(pid);
            const valText =
              item && item.numeric_value !== null && !item.is_unavailable
                ? `Reading Active (${window.FarmAPI.formatNumber(item.numeric_value)} ${item.unit || ""})`
                : "Unavailable • Awaiting reading";
            const statusColor = prov.isUnavailable ? "var(--warn)" : "var(--ok)";
            return `
              <tr>
                <td><b>${this._escapeHtml(label)}</b></td>
                <td><span class="method-tag">${prov.isProxy ? "Hardware Pin GPIO 4 (Proxy)" : "Configured"}</span></td>
                <td><span class="badge-prov ${prov.badgeClass}">${this._escapeHtml(prov.badgeText)}</span></td>
                <td><span style="color:${statusColor}; font-weight:500;">${this._escapeHtml(valText)}</span></td>
              </tr>
            `;
          })
          .join("");
        aquaMatrixBody.innerHTML =
          rowsHtml +
          `
            <tr>
              <td><b>DS18B20 Submerged Probe</b></td>
              <td><span class="method-tag">Hardware Pin GPIO 18</span></td>
              <td><span class="badge-prov" style="border-style:dashed;">Unavailable</span></td>
              <td><span style="color:var(--warn); font-weight:500;">Unavailable &bull; Awaiting detection / Not reporting</span></td>
            </tr>
          `;
      }

      // Render Historical Trends Chart
      await this.refreshHistoricalTrends();

      // Evaluate AI Predictions & Explainable Warnings
      await this.refreshAIPredictions(readings);

      // Update Thermodynamic Microclimate Differential
      await this.refreshWeatherDifferential();
    } catch (err) {
      console.error("Failed to refresh species telemetry:", err);
    } finally {
      this._isRefreshingSpecies = false;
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

      // Update visible Assessment Card elements (#aiRiskPill, #aiMethodTag, #aiStatusExplanation)
      const aiRiskPill = document.getElementById("aiRiskPill");
      const aiMethodTag = document.getElementById("aiMethodTag");
      const aiStatusExp = document.getElementById("aiStatusExplanation");
      const speciesNameDisplay = (this.currentSpeciesDetail?.common_name || this.currentSpeciesId || "").replace(/_/g, " ");

      if (aiRiskPill) {
        aiRiskPill.className = "risk-pill";
        const rl = (pred.risk_level || "low").toLowerCase();
        if (rl === "critical" || rl === "high") aiRiskPill.classList.add("high");
        else if (rl === "medium" || rl === "moderate" || rl === "warning") aiRiskPill.classList.add("moderate");
        else if (pred.evaluation_type === "model_unavailable" || pred.evaluation_type === "insufficient_features") aiRiskPill.classList.add("moderate");
        else aiRiskPill.classList.add("low");
        aiRiskPill.textContent = pred.prediction_label || (pred.evaluation_type === "model_unavailable" ? "Baseline Thresholds" : "Evaluated");
      }

      if (aiMethodTag) {
        if (pred.method_type === "threshold_demo") {
          aiMethodTag.textContent = `Threshold demo: ${pred.model_id}`;
        } else if (pred.method_type === "rule_based" || pred.evaluation_type === "rule_engine") {
          aiMethodTag.textContent = `Rule-based: ${pred.model_id || "Biological Envelope Suitability"}`;
        } else if (pred.method_type === "direct_formula" || pred.evaluation_type === "direct_formula") {
          aiMethodTag.textContent = `Direct formula: ${pred.model_id || "NRC Analytical THI"}`;
        } else if (pred.method_type === "trained_ml" || pred.evaluation_type === "ml_model") {
          aiMethodTag.textContent = `Trained ML: ${pred.model_id}`;
        } else {
          aiMethodTag.textContent =
            this.currentDomain === "aquaculture"
              ? `Threshold demo: species threshold profile (${speciesNameDisplay})`
              : `Envelope guard: ${speciesNameDisplay}`;
        }
      }

      if (aiStatusExp) {
        if (this.currentDomain === "aquaculture") {
          const wt = features["water_temperature"];
          const dO = features["dissolved_oxygen"];
          const wtTxt = wt !== undefined && wt !== null ? `${window.FarmAPI.formatNumber(wt)} °C` : "—";
          const doTxt = dO !== undefined && dO !== null ? `${window.FarmAPI.formatNumber(dO)} mg/L` : "—";
          if (pred.evaluation_type === "model_unavailable" || pred.evaluation_type === "insufficient_features") {
            aiStatusExp.textContent = `${speciesNameDisplay}: Water temp proxy ${wtTxt}, Dissolved O₂ ${doTxt}. Evaluated via species threshold monitoring (${pred.status_message || "No trained ML model required"}).`;
          } else {
            aiStatusExp.textContent = `${speciesNameDisplay}: Water temperature (${wtTxt}) and dissolved oxygen (${doTxt}) — ${pred.status_message || pred.prediction_label}.`;
          }
        } else if (this.currentDomain === "mushroom") {
          const tVal = features["indoor_temperature"];
          const rhVal = features["relative_humidity"];
          const tTxt = tVal !== undefined && tVal !== null ? `${window.FarmAPI.formatNumber(tVal)} °C` : "—";
          const rhTxt = rhVal !== undefined && rhVal !== null ? `${window.FarmAPI.formatNumber(rhVal)} %` : "—";
          if (pred.evaluation_type === "model_unavailable" || pred.evaluation_type === "insufficient_features") {
            aiStatusExp.textContent = `${speciesNameDisplay}: Room temperature (${tTxt}) and relative humidity (${rhTxt}). ${pred.status_message || "Monitored against documented mycological thresholds."}`;
          } else {
            aiStatusExp.textContent = `${speciesNameDisplay}: Room temperature (${tTxt}) and relative humidity (${rhTxt}) — ${pred.status_message || pred.prediction_label}.`;
          }
        } else if (pred.status_message) {
          aiStatusExp.textContent = `${speciesNameDisplay}: ${pred.status_message}`;
        }
      }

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

  /**
   * Maps a telemetry item into consistent UI provenance classes and labels:
   * Hardware Live, Stale Hardware, Ambient Temperature Proxy, Prototype Data (Simulated), Unavailable.
   */
  getProvenanceDisplay(item) {
    if (!item || item.numeric_value === null || item.is_unavailable === true) {
      const isDS18B = item?.parameter_id === "water_temperature";
      return {
        isUnavailable: true,
        isProxy: false,
        isHw: false,
        isSim: false,
        isStale: true,
        badgeClass: isDS18B ? "unconnected" : "",
        badgeText: isDS18B ? "NOT CONNECTED" : "Unavailable",
        cardClass: "metric-card unavailable",
        relTime: "—",
      };
    }

    const src = (item.source_type || "").toLowerCase();
    const isProxy = Boolean(item.is_proxy) || src === "ambient_proxy";
    const isHw = src === "hardware" && !item.is_simulated;
    const isStale = Boolean(item.is_stale);
    const relTime = window.FarmAPI.formatRelativeTime(item.recorded_at);

    if (isProxy) {
      return {
        isUnavailable: false,
        isProxy: true,
        isHw: false,
        isSim: false,
        isStale: false,
        badgeClass: "proxy",
        badgeText: item.proxy_label || "Ambient Temperature Proxy",
        cardClass: "metric-card proxy",
        relTime,
      };
    }

    if (isHw) {
      return {
        isUnavailable: false,
        isProxy: false,
        isHw: true,
        isSim: false,
        isStale,
        badgeClass: isStale ? "stale" : "hardware",
        badgeText: isStale ? "Stale Hardware" : "Hardware Live",
        cardClass: isStale ? "metric-card stale" : "metric-card",
        relTime,
      };
    }

    return {
      isUnavailable: false,
      isProxy: false,
      isHw: false,
      isSim: true,
      isStale: false,
      badgeClass: "simulated",
      badgeText: "Prototype Data (Simulated)",
      cardClass: "metric-card simulated",
      relTime,
    };
  }

  /**
   * Shared helper to update static hero/sensor tiles cleanly across Poultry and Mushroom pages.
   */
  applyHeroTileState(cardId, valId, badgeId, freshId, item) {
    const cardEl = cardId ? document.getElementById(cardId) : null;
    const valEl = valId ? document.getElementById(valId) : null;
    const badgeEl = badgeId ? document.getElementById(badgeId) : null;
    const freshEl = freshId
      ? document.getElementById(freshId)
      : cardEl?.querySelector(".metric-footer .num") || cardEl?.querySelector(".metric-footer span:last-child");

    const prov = this.getProvenanceDisplay(item);
    if (cardEl) {
      const isHero = cardEl.classList.contains("hero");
      cardEl.className = `${prov.cardClass}${isHero ? " hero" : ""}`;
    }
    if (valEl) {
      valEl.textContent = prov.isUnavailable ? "Unavailable" : window.FarmAPI.formatNumber(item.numeric_value);
      valEl.style.fontSize = prov.isUnavailable ? "18px" : "";
    }
    if (badgeEl) {
      badgeEl.className = `badge-prov ${prov.badgeClass}`;
      badgeEl.innerHTML = `<span class="dot"></span>${prov.badgeText}`;
    }
    if (freshEl) {
      freshEl.textContent = prov.isUnavailable ? "—" : (prov.isStale ? `Recorded ${prov.relTime}` : prov.relTime);
    }
  }

  renderKPIParameterCards(readings) {
    const container = document.getElementById("parameterKpiGrid");
    if (!container) return;

    // Domain-wise standardized parameter catalogues (Section 2 of requirements)
    const domainCatalogue = {
      aquaculture: [
        { id: "water_temperature", label: "Water Temperature", unit: "°C", basis: "Submerged probe" },
        { id: "dissolved_oxygen", label: "Dissolved Oxygen", unit: "mg/L", basis: "Luminescent / Galvanic probe" },
        { id: "ph_level", label: "pH Level", unit: "pH", basis: "Glass electrode" },
        { id: "turbidity_ntu", label: "Turbidity", unit: "NTU", basis: "Optical 90° scattering" },
        { id: "ammonia_mg_l", label: "Ammonia (Toxic NH₃)", unit: "mg/L", basis: "Unionized toxic NH3 basis (temperature & pH dependent)" },
      ],
      poultry: [
        { id: "indoor_temperature", label: "Shed Temperature", unit: "°C", basis: "DHT22 / SHT31 sensor" },
        { id: "relative_humidity", label: "Relative Humidity", unit: "%", basis: "Capacitive hygrometer" },
        { id: "ammonia_ppm", label: "Ammonia (NH₃)", unit: "ppm", basis: "Electrochemical / MQ sensor" },
      ],
      mushroom: [
        { id: "indoor_temperature", label: "Air Temperature", unit: "°C", basis: "Ambient probe" },
        { id: "relative_humidity", label: "Relative Humidity", unit: "%", basis: "Capacitive hygrometer" },
        { id: "substrate_moisture_index", label: "Substrate Moisture", unit: "idx", basis: "Capacitive probe (uncalibrated relative index)" },
        { id: "air_quality_index", label: "Air Quality (MQ-135)", unit: "idx", basis: "MQ-135 relative gas index (uncalibrated)" },
        { id: "co2_ppm", label: "Carbon Dioxide (CO₂)", unit: "ppm", basis: "NDIR optical CO2 sensor" },
      ],
    };

    const domainParams = domainCatalogue[this.currentDomain] || [];
    const readingMap = {};
    (readings || []).forEach((r) => {
      readingMap[r.parameter_id] = r;
    });

    let targetParams = domainParams;
    if (!targetParams.length) {
      const availableParams = this.currentSpeciesDetail?.available_parameters || [];
      const allKeys = Array.from(new Set([...availableParams, ...Object.keys(readingMap)]));
      targetParams = allKeys.map((k) => ({
        id: k,
        label: window.FarmAPI.getParameterLabel(k),
        unit: readingMap[k]?.unit || "",
      }));
    }

    container.innerHTML = targetParams
      .map((param) => {
        const item = readingMap[param.id];
        const isUnavailable = !item || item.numeric_value === null || item.is_unavailable === true;
        const isIndex = param.id === "substrate_moisture_index" || param.id === "air_quality_index";
        const paramLabel = (param.label || window.FarmAPI.getParameterLabel(param.id)).toUpperCase();

        if (isUnavailable) {
          const isDS18B = param.id === "water_temperature";
          const unavailBadge = isDS18B ? "NOT CONNECTED" : "Unavailable";
          const unavailBody = isDS18B
            ? "DS18B20 probe not connected (requires 4.7k-ohm pull-up)"
            : "Physical sensor not installed";
          const unavailFooter = isDS18B ? "Hardware probe unavailable" : "Awaiting hardware";

          return `
            <div class="metric-card unavailable" data-testid="metric-${param.id}">
              <div class="metric-header">
                <span class="metric-label">${paramLabel}</span>
                <span class="badge-prov ${isDS18B ? 'unconnected' : ''}"><span class="dot"></span>${unavailBadge}</span>
              </div>
              <div class="metric-body" style="min-height:36px; align-items:center;">
                <span style="font-size:12px; color:var(--text-3); font-weight:500;">
                  ${unavailBody}
                </span>
              </div>
              <div class="metric-footer">
                <span>${unavailFooter}</span>
                <span>—</span>
              </div>
            </div>
          `;
        }

        const prov = this.getProvenanceDisplay(item);
        const relTime = prov.relTime;
        const provClass = prov.badgeClass;
        const provText = prov.badgeText;
        const cardClass = prov.cardClass;
        const displayLabel = prov.isProxy ? "AMBIENT TEMPERATURE PROXY" : paramLabel;

        let unitText = item.unit || param.unit || "";
        let uncalibratedTag = "";
        if (isIndex) {
          unitText = "idx";
          uncalibratedTag = `<span class="badge-prov uncalibrated" style="font-size:10px; margin-left:6px;">Uncalibrated</span>`;
        }
        let staleTag = "";
        if (prov.isHw && prov.isStale) {
          staleTag = `<span class="badge-prov stale" style="font-size:10px; margin-left:6px;" title="ESP32 hardware reading older than 180s">Stale</span>`;
        }

        let basisNote = "";
        if (prov.isProxy) {
          basisNote = `<span style="font-size:10px; color:var(--text-3); display:block; margin-top:2px;">${item.sensor_note || "DS18B20 (GPIO 18): Not Connected · Live DHT11 proxy"}</span>`;
        } else if (param.id === "ammonia_mg_l") {
          basisNote = `<span style="font-size:10px; color:var(--text-3); display:block; margin-top:2px;">Unionized toxic NH₃ basis</span>`;
        }

        return `
          <div class="${cardClass}" data-testid="metric-${param.id}">
            <div class="metric-header">
              <span class="metric-label">${displayLabel}</span>
              <span class="badge-prov ${provClass}">
                <span class="dot"></span>${provText}
              </span>
            </div>
            <div class="metric-body">
              <span class="metric-value num">${window.FarmAPI.formatNumber(item.numeric_value)}</span>
              <span class="metric-unit">${unitText}</span>
              ${uncalibratedTag}
              ${staleTag}
            </div>
            ${basisNote}
            <div class="metric-footer">
              <span>${prov.isProxy ? "DS18B20: Not Connected" : `Unit #${item.farm_unit_id || this.getDefaultFarmUnitId() || 1}`}</span>
              <span class="num">${prov.isStale ? 'Recorded ' + relTime : relTime}</span>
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
        if (this.currentPage === "overview") {
          await this.refreshOverviewTrends({ autoFallbackToActive: false });
        } else {
          await this.refreshHistoricalTrends();
        }
      });
    });
  }

  async refreshHistoricalTrends() {
    if (!this.currentDomain || !this.currentSpeciesId) return;

    const canvas = document.getElementById("domainTimeSeriesChart");
    if (!canvas) return;

    const bounds = window.FarmAPI.computeTimeRangeDates(this.selectedTimeRange);
    const storageBadge = document.getElementById("chartStorageBadge");
    const farmUnitId = this.getDefaultFarmUnitId();
    const tableContainerId =
      this.currentDomain === "aquaculture"
        ? "aquaTableContainer"
        : this.currentDomain === "poultry"
          ? "poultryTableContainer"
          : "tempTableContainer";

    try {
      let historyRes = await window.FarmAPI.getTelemetryHistory({
        farmUnitId,
        speciesId: this.currentSpeciesId,
        startTime: bounds.startTime,
        endTime: bounds.endTime,
        limit: 200,
      });

      let readings = historyRes?.readings || [];
      // For shared physical enclosures (Poultry Unit #2 & Mushroom Unit #3), fallback to unit-wide sensor history
      if (readings.length === 0 && this.currentDomain !== "aquaculture") {
        historyRes = await window.FarmAPI.getTelemetryHistory({
          farmUnitId,
          startTime: bounds.startTime,
          endTime: bounds.endTime,
          limit: 200,
        });
        readings = historyRes?.readings || [];
      }

      window.FarmCharts.renderHistoricalTimeseries("domainTimeSeriesChart", {
        domain: this.currentDomain,
        speciesId: this.currentSpeciesId,
        readings: readings,
        rangeKey: this.selectedTimeRange,
        emptyContainerId: "chartEmptyState",
        tableContainerId,
      });

      if (this.currentDomain === "mushroom" && document.getElementById("mushroomIndexesChart")) {
        window.FarmCharts.renderHistoricalTimeseries("mushroomIndexesChart", {
          domain: "mushroom",
          speciesId: this.currentSpeciesId,
          readings: readings,
          rangeKey: this.selectedTimeRange,
          chartType: "indexes",
          emptyContainerId: "indexChartEmptyState",
          tableContainerId: "indexTableContainer",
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
      // Aquaculture (4 species) — Standardized 5 parameters
      tilapia: [
        { parameter_id: "water_temperature", unit: "°C", normal: 27.5, warning: 32.5, critical: 36.5, jitter: 0.4 },
        { parameter_id: "dissolved_oxygen", unit: "mg/L", normal: 5.8, warning: 4.2, critical: 2.6, jitter: 0.2 },
        { parameter_id: "ph_level", unit: "pH", normal: 7.4, warning: 8.6, critical: 9.4, jitter: 0.1 },
        { parameter_id: "turbidity_ntu", unit: "NTU", normal: 18.0, warning: 38.0, critical: 68.0, jitter: 2.0 },
        { parameter_id: "ammonia_mg_l", unit: "mg/L", normal: 0.15, warning: 0.45, critical: 0.85, jitter: 0.02 },
      ],
      rohu: [
        { parameter_id: "water_temperature", unit: "°C", normal: 28.2, warning: 32.8, critical: 36.0, jitter: 0.4 },
        { parameter_id: "dissolved_oxygen", unit: "mg/L", normal: 6.2, warning: 4.5, critical: 2.8, jitter: 0.2 },
        { parameter_id: "ph_level", unit: "pH", normal: 7.8, warning: 8.7, critical: 9.2, jitter: 0.1 },
        { parameter_id: "turbidity_ntu", unit: "NTU", normal: 20.0, warning: 42.0, critical: 72.0, jitter: 1.5 },
        { parameter_id: "ammonia_mg_l", unit: "mg/L", normal: 0.12, warning: 0.42, critical: 0.80, jitter: 0.02 },
      ],
      catla: [
        { parameter_id: "water_temperature", unit: "°C", normal: 28.5, warning: 33.2, critical: 36.5, jitter: 0.4 },
        { parameter_id: "dissolved_oxygen", unit: "mg/L", normal: 6.5, warning: 4.6, critical: 2.7, jitter: 0.2 },
        { parameter_id: "ph_level", unit: "pH", normal: 7.9, warning: 8.8, critical: 9.3, jitter: 0.1 },
        { parameter_id: "turbidity_ntu", unit: "NTU", normal: 19.0, warning: 40.0, critical: 70.0, jitter: 1.5 },
        { parameter_id: "ammonia_mg_l", unit: "mg/L", normal: 0.10, warning: 0.40, critical: 0.78, jitter: 0.02 },
      ],
      common_carp: [
        { parameter_id: "water_temperature", unit: "°C", normal: 23.5, warning: 29.5, critical: 34.0, jitter: 0.4 },
        { parameter_id: "dissolved_oxygen", unit: "mg/L", normal: 5.4, warning: 3.8, critical: 2.2, jitter: 0.2 },
        { parameter_id: "ph_level", unit: "pH", normal: 7.3, warning: 8.6, critical: 9.1, jitter: 0.1 },
        { parameter_id: "turbidity_ntu", unit: "NTU", normal: 24.0, warning: 52.0, critical: 85.0, jitter: 2.5 },
        { parameter_id: "ammonia_mg_l", unit: "mg/L", normal: 0.18, warning: 0.48, critical: 0.88, jitter: 0.02 },
      ],
      // Poultry (4 species) — Standardized 3 parameters
      broiler_chicken: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 22.5, warning: 28.5, critical: 34.5, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 62.0, warning: 76.0, critical: 86.0, jitter: 1.5 },
        { parameter_id: "ammonia_ppm", unit: "ppm", normal: 12.0, warning: 22.0, critical: 35.0, jitter: 1.0 },
      ],
      layer_chicken: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 21.0, warning: 28.0, critical: 34.0, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 58.0, warning: 74.0, critical: 84.0, jitter: 1.5 },
        { parameter_id: "ammonia_ppm", unit: "ppm", normal: 11.0, warning: 21.0, critical: 33.0, jitter: 1.0 },
      ],
      country_chicken_desi: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 25.0, warning: 32.5, critical: 38.0, jitter: 0.5 },
        { parameter_id: "relative_humidity", unit: "%", normal: 55.0, warning: 72.0, critical: 82.0, jitter: 1.5 },
        { parameter_id: "ammonia_ppm", unit: "ppm", normal: 10.0, warning: 20.0, critical: 30.0, jitter: 1.0 },
      ],
      turkey: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 19.5, warning: 26.5, critical: 33.0, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 59.0, warning: 75.0, critical: 85.0, jitter: 1.5 },
        { parameter_id: "ammonia_ppm", unit: "ppm", normal: 13.0, warning: 23.0, critical: 34.0, jitter: 1.0 },
      ],
      // Mushroom (4 species) — Standardized 5 parameters
      oyster_mushroom: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 20.5, warning: 26.5, critical: 32.0, jitter: 0.3 },
        { parameter_id: "relative_humidity", unit: "%", normal: 88.5, warning: 73.0, critical: 58.0, jitter: 1.0 },
        { parameter_id: "substrate_moisture_index", unit: "index", normal: 68.0, warning: 54.0, critical: 42.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 110.0, warning: 220.0, critical: 350.0, jitter: 5.0 },
        { parameter_id: "co2_ppm", unit: "ppm", normal: 740.0, warning: 1450.0, critical: 2400.0, jitter: 20.0 },
      ],
      button_mushroom: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 16.5, warning: 21.5, critical: 26.5, jitter: 0.3 },
        { parameter_id: "relative_humidity", unit: "%", normal: 87.0, warning: 74.0, critical: 60.0, jitter: 1.0 },
        { parameter_id: "substrate_moisture_index", unit: "index", normal: 70.0, warning: 55.0, critical: 40.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 95.0, warning: 210.0, critical: 330.0, jitter: 5.0 },
        { parameter_id: "co2_ppm", unit: "ppm", normal: 980.0, warning: 1850.0, critical: 2900.0, jitter: 25.0 },
      ],
      milky_mushroom: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 31.5, warning: 24.0, critical: 18.5, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 82.5, warning: 68.0, critical: 52.0, jitter: 1.0 },
        { parameter_id: "substrate_moisture_index", unit: "index", normal: 72.0, warning: 56.0, critical: 44.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 105.0, warning: 215.0, critical: 340.0, jitter: 5.0 },
        { parameter_id: "co2_ppm", unit: "ppm", normal: 800.0, warning: 1550.0, critical: 2500.0, jitter: 20.0 },
      ],
      shiitake: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 18.0, warning: 24.5, critical: 30.0, jitter: 0.3 },
        { parameter_id: "relative_humidity", unit: "%", normal: 84.0, warning: 70.0, critical: 55.0, jitter: 1.0 },
        { parameter_id: "substrate_moisture_index", unit: "index", normal: 69.0, warning: 53.0, critical: 41.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 100.0, warning: 205.0, critical: 325.0, jitter: 5.0 },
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

  // ============================================================================
  // ALERT-FIRST SUMMARY, PRIORITY ALERTS, RECOMMENDED ACTIONS & SNAPSHOT
  // ============================================================================

  _escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  _sortAlertsByPriority(alerts = []) {
    const sevRank = { critical: 3, danger: 3, warning: 2, info: 1, information: 1 };
    const statusRank = { active: 3, new: 3, acknowledged: 2, resolved: 1 };
    return [...alerts].sort((a, b) => {
      const sa = statusRank[(a.status || "active").toLowerCase()] || 0;
      const sb = statusRank[(b.status || "active").toLowerCase()] || 0;
      if (sa !== sb) return sb - sa;
      const rA = sevRank[(a.severity || "info").toLowerCase()] || 0;
      const rB = sevRank[(b.severity || "info").toLowerCase()] || 0;
      if (rA !== rB) return rB - rA;
      const tA = window.FarmAPI.parseUtcDate(a.triggered_at || a.created_at)?.getTime() || 0;
      const tB = window.FarmAPI.parseUtcDate(b.triggered_at || b.created_at)?.getTime() || 0;
      return tB - tA;
    });
  }

  renderFarmHealthSummary({ scope = "farm", summary = null, readings = [], alerts = [], hwStatus = null } = {}) {
    const activeAlerts = alerts.filter((a) => (a.status || "").toLowerCase() !== "resolved");
    const critCount = activeAlerts.filter((a) => ["critical", "danger"].includes((a.severity || "").toLowerCase())).length;
    const warnCount = activeAlerts.filter((a) => (a.severity || "").toLowerCase() === "warning").length;

    let totalParams = 0;
    let latestTs = null;
    const considerTs = (ts) => {
      if (!ts) return;
      const parsed = window.FarmAPI.parseUtcDate(ts);
      if (!parsed || isNaN(parsed.getTime())) return;
      if (!latestTs || parsed.getTime() > latestTs.getTime()) latestTs = parsed;
    };

    if (scope === "farm" && summary && Array.isArray(summary.farm_units)) {
      summary.farm_units.forEach((u) => {
        (u.latest_metrics || []).forEach((m) => {
          if (m.numeric_value !== null && !m.is_unavailable) totalParams += 1;
          considerTs(m.recorded_at);
        });
      });
    } else if (Array.isArray(readings)) {
      readings.forEach((r) => {
        if (r.numeric_value !== null && !r.is_unavailable) totalParams += 1;
        considerTs(r.recorded_at);
      });
    }

    const normalCount = Math.max(0, totalParams - Math.min(totalParams, critCount + warnCount));

    const bannerEl = document.getElementById("healthOverallBanner");
    const bannerTextEl = document.getElementById("healthOverallText");
    if (bannerEl && bannerTextEl) {
      bannerEl.classList.remove("critical", "warning", "healthy");
      if (critCount > 0) {
        bannerEl.classList.add("critical");
        bannerTextEl.textContent = `${critCount} Critical Alert${critCount > 1 ? "s" : ""} — Immediate Action Required`;
      } else if (warnCount > 0) {
        bannerEl.classList.add("warning");
        bannerTextEl.textContent = `${warnCount} Warning Condition${warnCount > 1 ? "s" : ""} — Attention Needed`;
      } else {
        bannerEl.classList.add("healthy");
        bannerTextEl.textContent = scope === "farm" ? "Farm Conditions Normal — All Active Parameters Safe" : "Domain Envelope Healthy — No Active Alerts";
      }
    }

    const setTxt = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(val);
    };
    setTxt("sumCriticalCount", critCount);
    setTxt("sumWarningCount", warnCount);
    setTxt("sumNormalCount", normalCount);

    const hwEl = document.getElementById("sumHardwareStatus");
    const hwSubEl = document.getElementById("sumHardwareSub");
    if (hwEl) {
      if (hwStatus && hwStatus.is_streaming) {
        hwEl.textContent = "Hardware Live";
        hwEl.style.color = "var(--ok)";
        if (hwSubEl) hwSubEl.textContent = `ESP32 • ${hwStatus.com_port || "COM3"}`;
      } else if (hwStatus && hwStatus.node_status === "offline") {
        hwEl.textContent = "Standby / Proto";
        hwEl.style.color = "var(--warn)";
        if (hwSubEl) hwSubEl.textContent = "Bridge disconnected";
      } else {
        hwEl.textContent = "Hybrid Mode";
        hwEl.style.color = "var(--text)";
        if (hwSubEl) hwSubEl.textContent = "ESP32 + Prototype";
      }
    }

    const lastUpdateEl = document.getElementById("sumLastUpdate");
    const lastSubEl = document.getElementById("sumLastUpdateSub");
    if (lastUpdateEl) {
      if (hwStatus && hwStatus.last_seen_at) {
        const hwRel = window.FarmAPI.formatRelativeTime(hwStatus.last_seen_at);
        lastUpdateEl.textContent = hwRel;
        if (lastSubEl) lastSubEl.textContent = "ESP32 telemetry";
      } else if (latestTs) {
        lastUpdateEl.textContent = window.FarmAPI.formatRelativeTime(latestTs.toISOString());
        if (lastSubEl) lastSubEl.textContent = "Database latest";
      } else {
        lastUpdateEl.textContent = "Awaiting";
      }
    }
  }

  renderPriorityAlertsPanel(containerId, alerts = [], emptyMessage = "No active alerts across any domain.") {
    const container = document.getElementById(containerId);
    if (!container) return;

    if (!alerts || alerts.length === 0) {
      container.innerHTML = `
        <div class="alert-empty">
          <svg class="icon" style="width:20px; height:20px; color:var(--ok); margin-bottom:4px;"><use href="#icon-check"></use></svg>
          <div style="font-weight:600; color:var(--text);">${this._escapeHtml(emptyMessage)}</div>
          <div style="font-size:12px; margin-top:2px;">All monitored microclimatic parameters remain within safe operational limits.</div>
        </div>
      `;
      return;
    }

    container.innerHTML = alerts
      .map((a) => {
        const sev = (a.severity || "info").toLowerCase();
        const sevClass = sev === "critical" || sev === "danger" ? "critical" : (sev === "warning" ? "warning" : "info");
        const pillClass = sevClass === "critical" ? "high" : (sevClass === "warning" ? "moderate" : "low");
        const sevLabel = sevClass === "critical" ? "Critical" : (sevClass === "warning" ? "Warning" : "Info");
        const rawStatus = (a.status || "active").toLowerCase();
        const statusLabel = rawStatus === "active" ? "New" : rawStatus;
        const speciesName = (a.species_id || "").replace(/_/g, " ");
        const paramName = a.parameter_name || window.FarmAPI.getParameterLabel(a.parameter_id || "");
        const relTime = window.FarmAPI.formatRelativeTime(a.triggered_at || a.created_at);
        const isResolved = rawStatus === "resolved";
        const isAck = rawStatus === "acknowledged";
        const unitStr = a.unit ? ` ${this._escapeHtml(a.unit)}` : "";
        const obsVal = a.observed_value !== null && a.observed_value !== undefined ? `${a.observed_value}${unitStr}` : "—";
        const thrVal = a.threshold_limit !== null && a.threshold_limit !== undefined ? `${a.threshold_limit}${unitStr}` : "Policy Threshold";

        return `
          <article class="priority-alert-item severity-${sevClass}" data-alert-id="${a.id || ""}">
            <div class="priority-alert-head">
              <div class="priority-alert-title-row">
                <span class="risk-pill ${pillClass}">${sevLabel}</span>
                <strong style="font-size:14px; color:var(--text);">${this._escapeHtml(a.title || paramName)}</strong>
                <span class="alert-status-chip ${this._escapeHtml(rawStatus)}">${this._escapeHtml(statusLabel)}</span>
              </div>
              <div style="display:flex; align-items:center; gap:8px;">
                <span class="badge-prov ${a.is_simulated ? "simulated" : "hardware"}">
                  <span class="dot"></span>${a.is_simulated ? "Simulated" : "Hardware Live"}
                </span>
                <span class="num" style="font-size:12px; color:var(--text-3);">${this._escapeHtml(relTime)}</span>
              </div>
            </div>

            <div class="priority-alert-meta">
              <span>Domain: <strong style="color:var(--text); text-transform:capitalize;">${this._escapeHtml(a.domain_code || "Farm")}</strong></span>
              <span>Farm / Species: <strong style="color:var(--text); text-transform:capitalize;">Unit #${a.farm_unit_id || "—"} &bull; ${this._escapeHtml(speciesName || "General")}</strong></span>
              <span>Parameter: <strong style="color:var(--text);">${this._escapeHtml(paramName)}</strong></span>
              <span>Measured: <strong style="color:${sevClass === "critical" ? "var(--danger)" : (sevClass === "warning" ? "var(--warn)" : "var(--text)")};">${obsVal}</strong> (Safe Limit: ${thrVal})</span>
            </div>

            <div class="priority-alert-body">
              <div class="priority-alert-box">
                <div class="priority-alert-box-label">Why It Matters</div>
                <div>${this._escapeHtml(a.reason || a.message || "Parameter breached safe threshold envelope.")}</div>
              </div>
              <div class="priority-alert-box action-box">
                <div class="priority-alert-box-label">Recommended Action</div>
                <div>${this._escapeHtml(a.action || "Inspect sensor enclosure and verify operational controls.")}</div>
              </div>
            </div>

            <div class="priority-alert-footer">
              <span style="font-size:11px; color:var(--text-3);">${this._escapeHtml(a.impact || "")}</span>
              ${a.id ? `
                <div style="display:flex; gap:8px; margin-left:auto;">
                  ${!isResolved && !isAck ? `<button type="button" class="btn-seg btn-inline-ack" data-alert-id="${a.id}">Acknowledge</button>` : ""}
                  ${!isResolved ? `<button type="button" class="btn-seg btn-inline-resolve" data-alert-id="${a.id}" style="background:var(--accent); color:#fff;">Mark Resolved</button>` : ""}
                </div>
              ` : ""}
            </div>
          </article>
        `;
      })
      .join("");

    container.querySelectorAll(".btn-inline-ack").forEach((btn) => {
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        try {
          await window.FarmAPI.acknowledgeAlert(btn.dataset.alertId, "Farmer Operator");
          if (this.currentPage === "overview") await this.refreshOverviewData();
          else await this.refreshSpeciesTelemetry();
          await this.refreshAlertsCounter();
        } catch (err) {
          console.error("Acknowledge failed:", err);
          btn.disabled = false;
        }
      });
    });

    container.querySelectorAll(".btn-inline-resolve").forEach((btn) => {
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        try {
          await window.FarmAPI.resolveAlert(btn.dataset.alertId, "Farmer Operator");
          if (this.currentPage === "overview") await this.refreshOverviewData();
          else await this.refreshSpeciesTelemetry();
          await this.refreshAlertsCounter();
        } catch (err) {
          console.error("Resolve failed:", err);
          btn.disabled = false;
        }
      });
    });
  }

  renderRecommendedActionsPanel(containerId, alerts = []) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const actionable = alerts.filter((a) => (a.status || "").toLowerCase() !== "resolved");
    if (actionable.length === 0) {
      container.innerHTML = `
        <div class="recommended-action-item" style="grid-column: 1 / -1;">
          <div style="display:flex; align-items:center; gap:8px; font-weight:600; color:var(--ok); font-size:13px;">
            <svg class="icon" style="width:16px; height:16px;"><use href="#icon-check"></use></svg>
            <span>No Corrective Actions Needed</span>
          </div>
          <div style="font-size:12px; color:var(--text-2);">All currently monitored parameters are within safe ranges. Continue routine inspections and sensor checks.</div>
        </div>
      `;
      return;
    }

    container.innerHTML = actionable
      .slice(0, 6)
      .map((a, idx) => {
        const sev = (a.severity || "info").toLowerCase();
        const isCrit = sev === "critical" || sev === "danger";
        const pillClass = isCrit ? "high" : "moderate";
        const paramName = a.parameter_name || window.FarmAPI.getParameterLabel(a.parameter_id || "");
        const speciesName = (a.species_id || "").replace(/_/g, " ");
        return `
          <div class="recommended-action-item">
            <div style="display:flex; align-items:center; justify-content:space-between; gap:8px;">
              <span style="font-size:12px; font-weight:700; color:var(--text);">Action ${idx + 1}: ${this._escapeHtml(paramName)}</span>
              <span class="risk-pill ${pillClass}">${isCrit ? "Critical" : "Warning"}</span>
            </div>
            <div style="font-size:11px; color:var(--text-3); text-transform:capitalize;">
              ${this._escapeHtml(a.domain_code || "Farm")} &bull; ${this._escapeHtml(speciesName || "Unit #" + (a.farm_unit_id || "—"))} (${a.observed_value ?? "—"} ${this._escapeHtml(a.unit || "")})
            </div>
            <div style="font-size:12px; color:var(--text-2); line-height:1.45;">
              ${this._escapeHtml(a.action || "Inspect hardware and adjust environmental controls immediately.")}
            </div>
          </div>
        `;
      })
      .join("");
  }

  renderOverviewParametersSnapshot(units = [], alerts = []) {
    const container = document.getElementById("overviewParamsGrid");
    if (!container) return;

    const activeByKey = {};
    alerts
      .filter((a) => (a.status || "").toLowerCase() !== "resolved")
      .forEach((a) => {
        const k = `${a.domain_code}:${a.parameter_id}`;
        if (!activeByKey[k]) activeByKey[k] = (a.severity || "").toLowerCase();
      });

    const items = [];
    units.forEach((u) => {
      const unitId = u.id ?? u.farm_unit_id ?? "—";
      const domainLabel = (u.domain_code || "").charAt(0).toUpperCase() + (u.domain_code || "").slice(1);
      (u.latest_metrics || []).forEach((m) => {
        const prov = this.getProvenanceDisplay(m);
        const sev = activeByKey[`${u.domain_code}:${m.parameter_id}`];
        const statusPill = m.is_unavailable || m.numeric_value === null
          ? `<span class="method-tag">Unavailable</span>`
          : sev === "critical" || sev === "danger"
            ? `<span class="risk-pill high">Critical</span>`
            : sev === "warning"
              ? `<span class="risk-pill moderate">Warning</span>`
              : `<span class="risk-pill low">Normal</span>`;
        items.push(`
          <div class="metric-card ${prov.cardClass}">
            <div class="metric-header">
              <span class="metric-label">${this._escapeHtml(window.FarmAPI.getParameterLabel(m.parameter_id))}</span>
              ${statusPill}
            </div>
            <div class="metric-body">
              ${m.is_unavailable || m.numeric_value === null
            ? `<span style="font-size:14px; font-weight:600; color:var(--text-3);">Unavailable</span>`
            : `<span class="metric-value num" style="font-size:22px;">${window.FarmAPI.formatNumber(m.numeric_value)}</span><span class="metric-unit">${this._escapeHtml(m.unit || "")}</span>`}
            </div>
            <div class="metric-footer">
              <span>${this._escapeHtml(domainLabel)} &bull; Unit #${unitId}</span>
              <span class="badge-prov ${prov.badgeClass}"><span class="dot"></span>${this._escapeHtml(prov.badgeText)}</span>
            </div>
          </div>
        `);
      });
    });

    if (items.length === 0) {
      container.innerHTML = `<div style="grid-column:1/-1; color:var(--text-3); font-size:13px;">Awaiting telemetry across farm units...</div>`;
      return;
    }
    container.innerHTML = items.join("");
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
      await this.refreshAlertsCounter();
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
