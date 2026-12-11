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
      const [summary, health, alertsRes, hwStatus, allSpecies, activityRes] = await Promise.all([
        window.FarmAPI.getDashboardSummary(),
        window.FarmAPI.getHealth().catch(() => null),
        window.FarmAPI.getAlerts({ limit: 200 }).catch(() => ({ alerts: [], summary: {} })),
        window.FarmAPI.getHardwareStatus().catch(() => null),
        window.FarmAPI.getSpecies().catch(() => []),
        window.FarmAPI.getDashboardActivity(8).catch(() => ({ events: [] })),
      ]);
      if (!summary) return;

      this.lastTelemetryReadings = summary.recent_telemetry || [];
      if (window.StatusCluster) {
        window.StatusCluster.update(health, this.lastTelemetryReadings);
      }

      const units = summary.farm_units || [];
      const activeAlerts = (alertsRes.alerts || []).filter((a) => (a.status || "").toLowerCase() !== "resolved");
      const speciesByDomain = { aquaculture: [], poultry: [], mushroom: [] };
      (allSpecies || []).forEach((sp) => {
        const d = (sp.domain_code || "").toLowerCase();
        if (speciesByDomain[d]) speciesByDomain[d].push(sp);
      });

      const expectedParams = { aquaculture: 5, poultry: 4, mushroom: 7 };
      const domainMeta = [
        {
          code: "aquaculture",
          label: "Aquaculture",
          cardId: "cardDomainAqua",
          pillId: "pillAquaStatus",
          speciesCountId: "aquaSpeciesCount",
          speciesNamesId: "aquaSpeciesNames",
          paramRatioId: "aquaParamRatio",
          lastTelId: "aquaLastTelemetry",
          badgeId: "badgeAquaProv",
          badgeTextId: "badgeAquaProvText",
          unitLabelId: "aquaUnitLabel",
        },
        {
          code: "poultry",
          label: "Poultry",
          cardId: "cardDomainPoultry",
          pillId: "pillPoultryStatus",
          speciesCountId: "poultrySpeciesCount",
          speciesNamesId: "poultrySpeciesNames",
          paramRatioId: "poultryParamRatio",
          lastTelId: "poultryLastTelemetry",
          badgeId: "badgePoultryProv",
          badgeTextId: "badgePoultryProvText",
          unitLabelId: "poultryUnitLabel",
        },
        {
          code: "mushroom",
          label: "Mushroom",
          cardId: "cardDomainMushroom",
          pillId: "pillMushroomStatus",
          speciesCountId: "mushroomSpeciesCount",
          speciesNamesId: "mushroomSpeciesNames",
          paramRatioId: "mushroomParamRatio",
          lastTelId: "mushroomLastTelemetry",
          badgeId: "badgeMushroomProv",
          badgeTextId: "badgeMushroomProvText",
          unitLabelId: "mushroomUnitLabel",
        },
      ];

      let healthyDomainsCount = 0;
      let attentionDomainsCount = 0;
      let totalAvailableParams = 0;
      const totalConfiguredParams = 16;
      const availChartRows = [];
      let latestFarmTs = null;

      const considerTs = (ts) => {
        if (!ts) return;
        const parsed = window.FarmAPI.parseUtcDate(ts);
        if (!parsed || isNaN(parsed.getTime())) return;
        if (!latestFarmTs || parsed.getTime() > latestFarmTs.getTime()) latestFarmTs = parsed;
      };

      domainMeta.forEach((meta) => {
        const unitObj = units.find((u) => (u.domain_code || "").toLowerCase() === meta.code);
        const metrics = unitObj?.latest_metrics || [];
        const expected = expectedParams[meta.code] || 0;
        const reportingMetrics = metrics.filter((m) => !m.is_unavailable && m.numeric_value !== null && m.numeric_value !== undefined);
        const reportingCount = Math.min(expected, reportingMetrics.length);
        totalAvailableParams += reportingCount;

        let hwCount = 0;
        let simCount = 0;
        let unavailCount = Math.max(0, expected - reportingCount);
        let domainLatestTs = null;

        reportingMetrics.slice(0, expected).forEach((m) => {
          const src = (m.source_type || "").toLowerCase();
          if ((src === "hardware" || src === "ambient_proxy") && !m.is_simulated) hwCount += 1;
          else simCount += 1;

          considerTs(m.recorded_at);
          const d = window.FarmAPI.parseUtcDate(m.recorded_at);
          if (d && !isNaN(d.getTime()) && (!domainLatestTs || d.getTime() > domainLatestTs.getTime())) {
            domainLatestTs = d;
          }
        });

        availChartRows.push({
          label: meta.label,
          hwCount,
          simCount,
          unavailCount,
        });

        // Domain active alerts
        const domAlerts = activeAlerts.filter((a) => (a.domain_code || "").toLowerCase() === meta.code);
        const hasCrit = domAlerts.some((a) => ["critical", "danger"].includes((a.severity || "").toLowerCase()));
        const hasWarn = domAlerts.some((a) => (a.severity || "").toLowerCase() === "warning");
        const hasStaleHw = reportingMetrics.some((m) => Boolean(m.is_stale));

        let domStatus = "Healthy";
        let cardCls = "healthy";
        let pillCls = "risk-pill low";
        const nodeSt = (hwStatus?.node_status || "").toUpperCase();

        if (reportingCount === 0) {
          domStatus = nodeSt === "DISCONNECTED" || nodeSt === "STALE" ? "Offline" : "Unavailable";
          cardCls = domStatus.toLowerCase();
          pillCls = "method-tag";
          attentionDomainsCount += 1;
        } else if (hasCrit) {
          domStatus = "Critical";
          cardCls = "critical";
          pillCls = "risk-pill high";
          attentionDomainsCount += 1;
        } else if (hasWarn || reportingCount < expected || hasStaleHw) {
          domStatus = "Warning";
          cardCls = "warning";
          pillCls = "risk-pill moderate";
          attentionDomainsCount += 1;
        } else {
          healthyDomainsCount += 1;
        }

        const cardEl = document.getElementById(meta.cardId);
        if (cardEl) cardEl.className = `cmd-domain-card ${cardCls}`;

        const pillEl = document.getElementById(meta.pillId);
        if (pillEl) {
          pillEl.className = pillCls;
          pillEl.textContent = domStatus;
        }

        const spList = speciesByDomain[meta.code] || [];
        const spCountEl = document.getElementById(meta.speciesCountId);
        if (spCountEl) spCountEl.textContent = `${spList.length || 4} Species`;

        const spNamesEl = document.getElementById(meta.speciesNamesId);
        if (spNamesEl && spList.length > 0) {
          spNamesEl.textContent = spList.map((s) => s.common_name).join(", ");
        }

        const ratioEl = document.getElementById(meta.paramRatioId);
        if (ratioEl) ratioEl.textContent = `${reportingCount} / ${expected}`;

        const lastTelEl = document.getElementById(meta.lastTelId);
        if (lastTelEl) {
          lastTelEl.textContent = domainLatestTs ? window.FarmAPI.formatRelativeTime(domainLatestTs.toISOString()) : "Unavailable";
        }

        const unitLabelEl = document.getElementById(meta.unitLabelId);
        if (unitLabelEl && unitObj) {
          unitLabelEl.textContent = `Unit #${unitObj.id} • ${unitObj.name}`;
        }

        const badgeEl = document.getElementById(meta.badgeId);
        const badgeTextEl = document.getElementById(meta.badgeTextId);
        if (badgeEl && badgeTextEl) {
          if (reportingCount === 0) {
            badgeEl.className = "badge-prov";
            badgeTextEl.textContent = "Unavailable";
          } else if (hwCount > 0 && simCount > 0) {
            badgeEl.className = meta.code === "aquaculture" ? "badge-prov proxy" : "badge-prov hardware";
            badgeTextEl.textContent = meta.code === "aquaculture" ? "Proxy + Proto" : "Hardware + Proto";
          } else if (hwCount > 0) {
            badgeEl.className = hasStaleHw ? "badge-prov stale" : "badge-prov hardware";
            badgeTextEl.textContent = hasStaleHw ? "Stale Hardware" : "Hardware Live";
          } else {
            badgeEl.className = "badge-prov simulated";
            badgeTextEl.textContent = "Prototype Data";
          }
        }
      });

      // A. Overall Farm Summary (4 Cards)
      const setTxt = (id, val) => {
        const el = document.getElementById(id);
        if (el) el.textContent = String(val);
      };
      const activeUnitsCount = units.filter((u) => u.is_active !== false).length || summary.counts?.total_farm_units || 0;
      setTxt("cmdActiveUnits", activeUnitsCount);
      setTxt("cmdActiveUnitsSub", `${units.length || 3} domains monitored`);
      setTxt("cmdHealthyDomains", healthyDomainsCount);
      setTxt("cmdHealthyDomainsSub", healthyDomainsCount === 3 ? "All domains within limits" : "Healthy status verified");
      setTxt("cmdAttentionDomains", attentionDomainsCount);
      setTxt("cmdAttentionDomainsSub", attentionDomainsCount > 0 ? "Alerts or offline/unavailable sensors" : "No attention required");
      setTxt("cmdAvailableParams", `${totalAvailableParams} / ${totalConfiguredParams}`);
      setTxt("cmdAvailableParamsSub", `${totalConfiguredParams - totalAvailableParams} currently unavailable`);

      const attCard = document.getElementById("cmdAttentionCard");
      const attVal = document.getElementById("cmdAttentionDomains");
      if (attCard && attVal) {
        if (attentionDomainsCount === 0) {
          attCard.className = "cmd-kpi-card ok";
          attVal.style.color = "var(--ok)";
        } else {
          attCard.className = "cmd-kpi-card warn";
          attVal.style.color = "var(--warn)";
        }
      }

      const syncEl = document.getElementById("cmdLastSyncBadge");
      if (syncEl) {
        syncEl.className = "badge-prov hardware";
        syncEl.innerHTML = `<span class="dot"></span>Synced ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}`;
      }

      // C. Hardware and System Connectivity
      this.renderSystemConnectivity({
        health,
        hwStatus,
        recentTelemetry: this.lastTelemetryReadings,
        units,
        latestFarmTs,
      });

      // D. Recent Monitoring Activity Timeline (No alert cards)
      this.renderCommandActivityTimeline(activityRes?.events || []);

      // F. Monitoring Trends — Chart 1: Domain Parameter Availability
      if (window.FarmCharts && typeof window.FarmCharts.renderDomainAvailabilityChart === "function") {
        window.FarmCharts.renderDomainAvailabilityChart("overviewDomainAvailChart", availChartRows, "availChartEmptyState");
      }
    } catch (err) {
      console.error("Failed to load dashboard summary:", err);
    } finally {
      this._isRefreshingOverview = false;
    }
  }

  /**
   * Renders Section C (Hardware & System Connectivity) strictly from real backend/hardware states.
   * Never marks a physical probe online merely because ESP32 node is running.
   */
  renderSystemConnectivity({ health, hwStatus, recentTelemetry = [], units = [], latestFarmTs = null } = {}) {
    const grid = document.getElementById("cmdConnectivityGrid");
    if (!grid) return;

    const allMetrics = [];
    (units || []).forEach((u) => {
      (u.latest_metrics || []).forEach((m) => allMetrics.push(m));
    });
    (recentTelemetry || []).forEach((m) => allMetrics.push(m));

    const hasFreshPhysicalReading = (paramIds) => {
      const ids = Array.isArray(paramIds) ? paramIds : [paramIds];
      return allMetrics.some((m) => {
        if (!ids.includes(m.parameter_id)) return false;
        const src = (m.source_type || "").toLowerCase();
        if (src !== "hardware" || m.is_simulated || m.is_unavailable || m.is_stale) return false;
        const ts = window.FarmAPI.parseUtcDate(m.recorded_at)?.getTime() || 0;
        return Date.now() - ts <= 180000;
      });
    };

    const hasHistoricalPhysicalReading = (paramIds) => {
      const ids = Array.isArray(paramIds) ? paramIds : [paramIds];
      return allMetrics.some(
        (m) => ids.includes(m.parameter_id) && (m.source_type || "").toLowerCase() === "hardware" && !m.is_simulated
      );
    };

    const nodeSt = (hwStatus?.node_status || "DISCONNECTED").toUpperCase();
    const espOnline = Boolean(hwStatus?.is_streaming);
    const espStale = nodeSt === "STALE";

    const dsLive =
      Boolean((hwStatus?.bridge_details?.last_raw_cycle || {}).ds18b20_detected) && espOnline ||
      hasFreshPhysicalReading("water_temperature");

    const buildSensorState = (name, gpio, paramIds, forceUnavailableIfNotLive = false) => {
      if (forceUnavailableIfNotLive && !dsLive) {
        return { name, pillCls: "neutral", pillText: "Unavailable", detail: `${gpio} • Not detected` };
      }
      if (hasFreshPhysicalReading(paramIds)) {
        return { name, pillCls: "ok", pillText: "Online", detail: `${gpio} • Reporting live` };
      }
      if (hasHistoricalPhysicalReading(paramIds) || espStale) {
        return { name, pillCls: "warn", pillText: "Stale / Offline", detail: `${gpio} • No recent reading` };
      }
      return { name, pillCls: "danger", pillText: "Offline", detail: `${gpio} • Not reporting` };
    };

    const apiOnline = Boolean(health && health.status);
    const isPersistentDb = health
      ? (health.is_persistent !== undefined ? Boolean(health.is_persistent) : health.storage_mode === "persistent_mysql")
      : false;

    const lastCommTs = hwStatus?.last_seen_at || (latestFarmTs ? latestFarmTs.toISOString() : null);
    const lastCommRel = lastCommTs ? window.FarmAPI.formatRelativeTime(lastCommTs) : "No readings yet";
    const lastCommBadge = document.getElementById("cmdLastCommBadge");
    if (lastCommBadge) {
      lastCommBadge.className = `badge-prov ${espOnline ? "hardware" : (lastCommTs ? "stale" : "")}`;
      lastCommBadge.innerHTML = `<span class="dot"></span>Last Comm: ${this._escapeHtml(lastCommRel)}`;
    }

    const items = [
      {
        name: "ESP32 Edge Node",
        pillCls: espOnline ? "ok" : (espStale ? "warn" : "danger"),
        pillText: espOnline ? "Connected" : (espStale ? "Stale" : "Offline"),
        detail: `${hwStatus?.com_port || "COM3"} • ${nodeSt}`,
      },
      buildSensorState("DHT11 Temp & RH", "GPIO 4", ["indoor_temperature", "relative_humidity"]),
      buildSensorState("Soil Moisture ADC", "GPIO 34", ["substrate_moisture_index"]),
      buildSensorState("MQ-135 Gas Sensor", "GPIO 35", ["air_quality_index"]),
      buildSensorState("DS18B20 Probe", "GPIO 18", ["water_temperature"], true),
      {
        name: "FastAPI Backend",
        pillCls: apiOnline ? "ok" : "danger",
        pillText: apiOnline ? "Online" : "Offline",
        detail: apiOnline ? "REST API responsive" : "API unreachable",
      },
      {
        name: "MySQL 8.0 Database",
        pillCls: !health ? "neutral" : (isPersistentDb ? "ok" : "warn"),
        pillText: !health ? "Unknown" : (isPersistentDb ? "Connected" : "In-Memory"),
        detail: isPersistentDb ? "Persistent storage active" : "Ephemeral memory fallback",
      },
      {
        name: "Last Telemetry",
        pillCls: lastCommTs ? (espOnline ? "ok" : "warn") : "neutral",
        pillText: lastCommRel,
        detail: lastCommTs
          ? (window.FarmAPI.parseUtcDate(lastCommTs)?.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) || "Recorded")
          : "Awaiting telemetry",
      },
    ];

    grid.innerHTML = items
      .map(
        (it) => `
          <div class="cmd-conn-item">
            <div class="cmd-conn-top">
              <span class="cmd-conn-name">${this._escapeHtml(it.name)}</span>
              <span class="cmd-status-pill ${it.pillCls}"><span class="dot"></span>${this._escapeHtml(it.pillText)}</span>
            </div>
            <div class="cmd-conn-detail">${this._escapeHtml(it.detail)}</div>
          </div>
        `
      )
      .join("");
  }

  /**
   * Renders Section D (Recent Monitoring Activity) without individual alert cards.
   */
  renderCommandActivityTimeline(events = []) {
    const container = document.getElementById("cmdActivityTimeline");
    if (!container) return;

    if (!events || events.length === 0) {
      container.innerHTML = `<div style="font-size:13px; color:var(--text-3); padding:8px 0;">No recent monitoring events recorded yet.</div>`;
      return;
    }

    container.innerHTML = events
      .slice(0, 7)
      .map((ev) => {
        const sev = (ev.severity || "info").toLowerCase();
        const dotCls = sev === "ok" ? "ok" : (sev === "warning" ? "warning" : (sev === "critical" || sev === "danger" ? "danger" : "info"));
        const rel = ev.timestamp ? window.FarmAPI.formatRelativeTime(ev.timestamp) : "Now";
        return `
          <div class="cmd-activity-item">
            <div class="cmd-activity-left">
              <span class="cmd-activity-dot ${dotCls}"></span>
              <div>
                <div class="cmd-activity-title">${this._escapeHtml(ev.title || "System Event")}</div>
                <div class="cmd-activity-detail">${this._escapeHtml(ev.detail || "")}</div>
              </div>
            </div>
            <span class="cmd-activity-time">${this._escapeHtml(rel)}</span>
          </div>
        `;
      })
      .join("");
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

    // Setup Poultry chart series selector (All / Temp & RH / MQ-135 AQI)
    const poultrySeriesGroup = document.getElementById("poultrySeriesFilter");
    if (poultrySeriesGroup) {
      this.poultryChartSeries = "all";
      const seriesBtns = poultrySeriesGroup.querySelectorAll("[data-poultry-series]");
      seriesBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
          seriesBtns.forEach((b) => b.classList.remove("active"));
          btn.classList.add("active");
          this.poultryChartSeries = btn.getAttribute("data-poultry-series") || "all";
          this.refreshHistoricalTrends();
        });
      });
    }

    // Setup Mushroom index/NPK chart series selector (All / Indices / NPK)
    const mushroomSeriesGroup = document.getElementById("mushroomIndexSeriesFilter");
    if (mushroomSeriesGroup) {
      this.mushroomChartSeries = "all";
      const mSeriesBtns = mushroomSeriesGroup.querySelectorAll("[data-mushroom-series]");
      mSeriesBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
          mSeriesBtns.forEach((b) => b.classList.remove("active"));
          btn.classList.add("active");
          this.mushroomChartSeries = btn.getAttribute("data-mushroom-series") || "all";
          this.refreshHistoricalTrends();
        });
      });
    }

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
      const [telemetryRes, domainAlertsRes, hwStatus, healthRes] = await Promise.all([
        window.FarmAPI.getLatestTelemetry(farmUnitId, this.currentSpeciesId),
        window.FarmAPI.getAlerts({ domain: this.currentDomain, limit: 100 }).catch(() => ({ alerts: [] })),
        window.FarmAPI.getHardwareStatus().catch(() => null),
        window.FarmAPI.getHealth().catch(() => null),
      ]);
      const readings = telemetryRes.readings || [];
      this.lastTelemetryReadings = readings;
      const sortedDomainAlerts = this._sortAlertsByPriority(domainAlertsRes.alerts || []);
      if (window.StatusCluster) {
        window.StatusCluster.update(healthRes, readings);
      }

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
        const freshHwReadings = hwReadings.filter((r) => !r.is_stale && Math.max(0, Math.floor((Date.now() - parseTs(r.recorded_at)) / 1000)) <= 180);

        if (modeBadgeEl && modePillEl && modeTextEl) {
          if (freshHwReadings.length > 0) {
            const latestHwTs = freshHwReadings.reduce(
              (max, r) => (parseTs(r.recorded_at) > parseTs(max) ? r.recorded_at : max),
              freshHwReadings[0].recorded_at
            );
            const ageSec = Math.max(0, Math.floor((Date.now() - parseTs(latestHwTs)) / 1000));
            modeBadgeEl.className = "header-badge hardware";
            modePillEl.style.backgroundColor = "var(--status-good)";
            modeTextEl.textContent = "ESP32 Hardware Online";
            modeBadgeEl.title = `ESP32 node actively streaming hardware telemetry (${ageSec}s ago)`;
          } else if (hwReadings.length > 0 || (hwStatus && hwStatus.node_status === "STALE")) {
            const latestHwTs = hwReadings.length > 0
              ? hwReadings.reduce((max, r) => (parseTs(r.recorded_at) > parseTs(max) ? r.recorded_at : max), hwReadings[0].recorded_at)
              : hwStatus?.last_seen_at;
            modeBadgeEl.className = "header-badge stale";
            modePillEl.style.backgroundColor = "var(--status-warning)";
            modeTextEl.textContent = "ESP32 Hardware (Historical)";
            modeBadgeEl.title = latestHwTs
              ? `Last hardware telemetry received ${window.FarmAPI.formatRelativeTime(latestHwTs)}. ESP32 node is currently idle/offline.`
              : "ESP32 hardware node is offline/stale.";
          } else if (hwStatus && (hwStatus.node_status === "DISCONNECTED" || hwStatus.node_status === "offline") && readings.some((r) => r.is_unavailable)) {
            modeBadgeEl.className = "header-badge stale";
            modePillEl.style.backgroundColor = "var(--status-danger)";
            modeTextEl.textContent = "Hardware Offline";
            modeBadgeEl.title = "ESP32 hardware is disconnected and Prototype Mode is OFF.";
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
        const aqiItem = readings.find((r) => r.parameter_id === "air_quality_index");

        this.applyHeroTileState("cardPoultryHeroTemp", "valHeroTemp", "badgeHeroTempProv", "freshnessHeroTemp", tItem, {
          paramId: "indoor_temperature",
          statusId: "statusHeroTemp",
          sourceId: "sourceHeroTemp",
          alerts: sortedDomainAlerts,
        });
        this.applyHeroTileState("cardPoultryHeroRH", "valHeroRH", "badgeHeroRHProv", "freshnessHeroRH", rhItem, {
          paramId: "relative_humidity",
          statusId: "statusHeroRH",
          sourceId: "sourceHeroRH",
          alerts: sortedDomainAlerts,
        });
        this.applyHeroTileState("cardPoultryHeroAmmonia", "valHeroAmmonia", "badgeHeroAmmoniaProv", "freshnessHeroAmmonia", nh3Item, {
          paramId: "ammonia_ppm",
          statusId: "statusHeroAmmonia",
          sourceId: "sourceHeroAmmonia",
          alerts: sortedDomainAlerts,
        });
        this.applyMQ135AQITileState({
          cardId: "cardPoultryHeroAQI",
          valId: "valHeroAQI",
          rawAdcId: "rawAdcHeroAQI",
          statusId: "statusHeroAQI",
          sourceId: "sourceHeroAQI",
          badgeId: "badgeHeroAQIProv",
          freshId: "freshnessHeroAQI",
        }, aqiItem);

        // Heat stress calculation from NRC THI formula
        const pillStress = document.getElementById("poultryStressPill");
        const inputsText = document.getElementById("poultryThiInputs");
        const segC = document.getElementById("segComfort");
        const segMi = document.getElementById("segMild");
        const segMo = document.getElementById("segModerate");
        const segS = document.getElementById("segSevere");

        const tVal = tItem?.numeric_value;
        const rhVal = rhItem?.numeric_value;

        if (tVal !== null && tVal !== undefined && !tItem?.is_unavailable && rhVal !== null && rhVal !== undefined && !rhItem?.is_unavailable) {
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

      // Update Mushroom Individual Sensor Tiles (7 standardized Mushroom parameters)
      if (this.currentDomain === "mushroom") {
        const t = readings.find((r) => r.parameter_id === "indoor_temperature");
        const rh = readings.find((r) => r.parameter_id === "relative_humidity");
        const moist = readings.find((r) => r.parameter_id === "substrate_moisture_index");
        const aqi = readings.find((r) => r.parameter_id === "air_quality_index");
        const nItem = readings.find((r) => r.parameter_id === "nitrogen_mg_kg");
        const pItem = readings.find((r) => r.parameter_id === "phosphorus_mg_kg");
        const kItem = readings.find((r) => r.parameter_id === "potassium_mg_kg");

        this.applyHeroTileState("cardMushroomTemp", "valMushroomTemp", "badgeMushroomTempProv", "freshnessMushroomTemp", t, {
          paramId: "indoor_temperature",
          statusId: "statusMushroomTemp",
          sourceId: "sourceMushroomTemp",
          alerts: sortedDomainAlerts,
        });
        this.applyHeroTileState("cardMushroomRH", "valMushroomRH", "badgeMushroomRHProv", "freshnessMushroomRH", rh, {
          paramId: "relative_humidity",
          statusId: "statusMushroomRH",
          sourceId: "sourceMushroomRH",
          alerts: sortedDomainAlerts,
        });
        this.applyHeroTileState("cardMushroomMoist", "valMushroomMoist", "badgeMushroomMoistProv", "freshnessMushroomMoist", moist, {
          paramId: "substrate_moisture_index",
          statusId: "statusMushroomMoist",
          sourceId: "sourceMushroomMoist",
          alerts: sortedDomainAlerts,
        });
        this.applyMQ135AQITileState({
          cardId: "cardMushroomAQI",
          valId: "valMushroomAQI",
          rawAdcId: "rawAdcMushroomAQI",
          statusId: "statusMushroomAQI",
          sourceId: "sourceMushroomAQI",
          badgeId: "badgeMushroomAQIProv",
          freshId: "freshnessMushroomAQI",
        }, aqi);
        this.applyHeroTileState("cardMushroomN", "valMushroomN", "badgeMushroomNProv", "freshnessMushroomN", nItem, {
          paramId: "nitrogen_mg_kg",
          statusId: "statusMushroomN",
          sourceId: "sourceMushroomN",
          alerts: sortedDomainAlerts,
        });
        this.applyHeroTileState("cardMushroomP", "valMushroomP", "badgeMushroomPProv", "freshnessMushroomP", pItem, {
          paramId: "phosphorus_mg_kg",
          statusId: "statusMushroomP",
          sourceId: "sourceMushroomP",
          alerts: sortedDomainAlerts,
        });
        this.applyHeroTileState("cardMushroomK", "valMushroomK", "badgeMushroomKProv", "freshnessMushroomK", kItem, {
          paramId: "potassium_mg_kg",
          statusId: "statusMushroomK",
          sourceId: "sourceMushroomK",
          alerts: sortedDomainAlerts,
        });
      }

      // Render Dynamic KPI Parameter Cards (Aquaculture 5 params & fallback)
      this.renderKPIParameterCards(readings, sortedDomainAlerts);

      // Render Alert-First Domain Health Summary, Active Alerts & Recommended Actions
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
        // DS18B20 probe unavailable / Awaiting detection (Aquaculture water probe)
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
   * Evaluates Normal / Warning / Critical / Unavailable state using current reading vs species thresholds
   * (or matching active species alerts when threshold bounds are not loaded yet).
   */
  _evaluateParameterStatus(paramId, item, alerts = []) {
    if (!item || item.numeric_value === null || item.numeric_value === undefined || item.is_unavailable === true) {
      return {
        status: "unavailable",
        label: "Unavailable",
        pillClass: "method-tag",
        cardStatusClass: "",
      };
    }

    const num = Number(item.numeric_value);
    const thresh = (this.currentSpeciesDetail?.thresholds || []).find((t) => t.parameter_id === paramId);
    if (thresh && !isNaN(num)) {
      if (
        (thresh.critical_low !== null && thresh.critical_low !== undefined && num < Number(thresh.critical_low)) ||
        (thresh.critical_high !== null && thresh.critical_high !== undefined && num > Number(thresh.critical_high))
      ) {
        return { status: "critical", label: "Critical", pillClass: "risk-pill high", cardStatusClass: "status-critical" };
      }
      if (
        (thresh.warning_low !== null && thresh.warning_low !== undefined && num < Number(thresh.warning_low)) ||
        (thresh.warning_high !== null && thresh.warning_high !== undefined && num > Number(thresh.warning_high))
      ) {
        return { status: "warning", label: "Warning", pillClass: "risk-pill moderate", cardStatusClass: "status-warning" };
      }
      return { status: "normal", label: "Normal", pillClass: "risk-pill low", cardStatusClass: "status-normal" };
    }

    const activeMatching = (alerts || []).filter(
      (a) =>
        (a.status || "").toLowerCase() !== "resolved" &&
        a.parameter_id === paramId &&
        (!this.currentSpeciesId || a.species_id === this.currentSpeciesId)
    );
    if (activeMatching.some((a) => ["critical", "danger"].includes((a.severity || "").toLowerCase()))) {
      return { status: "critical", label: "Critical", pillClass: "risk-pill high", cardStatusClass: "status-critical" };
    }
    if (activeMatching.some((a) => (a.severity || "").toLowerCase() === "warning")) {
      return { status: "warning", label: "Warning", pillClass: "risk-pill moderate", cardStatusClass: "status-warning" };
    }

    return { status: "normal", label: "Normal", pillClass: "risk-pill low", cardStatusClass: "status-normal" };
  }

  /**
   * Maps parameter ID and provenance state to an honest physical/prototype sensor label.
   */
  _getSensorSourceDescriptor(paramId, prov) {
    if (paramId === "water_temperature") {
      if (prov.isProxy) return "DHT11 Proxy (GPIO 4)";
      if (prov.isHw) return "DS18B20 (GPIO 18)";
      if (prov.isUnavailable) return "DS18B20 (GPIO 18) Off";
      return "DS18B20 Off · Prototype";
    }
    if (paramId === "indoor_temperature" || paramId === "relative_humidity") {
      if (prov.isHw) return "DHT11 (GPIO 4)";
      if (prov.isUnavailable) return "DHT11 Offline";
      return "Simulated Fallback";
    }
    if (paramId === "substrate_moisture_index") {
      if (prov.isHw) return "Soil ADC (GPIO 34)";
      if (prov.isUnavailable) return "Soil Sensor Offline";
      return "Simulated ADC Index";
    }
    if (paramId === "air_quality_index") {
      if (prov.isHw) return "MQ-135 (GPIO 35)";
      if (prov.isUnavailable) return "MQ-135 Offline";
      return "Simulated Raw Index";
    }
    if (paramId === "nitrogen_mg_kg" || paramId === "phosphorus_mg_kg" || paramId === "potassium_mg_kg") {
      if (prov.isHw) return "NPK Sensor (RS485)";
      if (prov.isUnavailable) return "NPK Sensor Not Connected";
      return "Prototype Data (No NPK sensor)";
    }
    if (prov.isHw) return "Physical Sensor";
    if (prov.isUnavailable) return "Sensor not installed";
    return "No physical probe";
  }

  /**
   * Shared helper to update static hero/sensor tiles cleanly across Poultry and Mushroom pages.
   */
  applyHeroTileState(cardId, valId, badgeId, freshId, item, opts = {}) {
    const cardEl = cardId ? document.getElementById(cardId) : null;
    const valEl = valId ? document.getElementById(valId) : null;
    const badgeEl = badgeId ? document.getElementById(badgeId) : null;
    const freshEl = freshId
      ? document.getElementById(freshId)
      : cardEl?.querySelector(".metric-footer .num") || cardEl?.querySelector(".metric-footer span:last-child");
    const statusEl = opts.statusId ? document.getElementById(opts.statusId) : null;
    const sourceEl = opts.sourceId ? document.getElementById(opts.sourceId) : null;

    const prov = this.getProvenanceDisplay(item);
    const paramId = opts.paramId || item?.parameter_id || "";
    const evalSt = this._evaluateParameterStatus(paramId, item, opts.alerts || []);

    if (cardEl) {
      const isHero = cardEl.classList.contains("hero");
      const statusCls = evalSt.cardStatusClass ? ` ${evalSt.cardStatusClass}` : "";
      cardEl.className = `${prov.cardClass}${isHero ? " hero" : ""}${statusCls}`;
    }
    if (valEl) {
      valEl.textContent = prov.isUnavailable ? "Unavailable" : window.FarmAPI.formatNumber(item.numeric_value);
      valEl.style.fontSize = prov.isUnavailable ? "18px" : "";
    }
    if (badgeEl) {
      badgeEl.className = `badge-prov ${prov.badgeClass}`;
      badgeEl.innerHTML = `<span class="dot"></span>${prov.badgeText}`;
    }
    if (statusEl) {
      statusEl.className = evalSt.pillClass;
      statusEl.textContent = evalSt.label;
    }
    if (sourceEl) {
      sourceEl.textContent = this._getSensorSourceDescriptor(paramId, prov);
    }
    if (freshEl) {
      freshEl.textContent = prov.isUnavailable ? "—" : (prov.isStale ? `Recorded ${prov.relTime}` : prov.relTime);
    }
  }

  /**
   * Shared helper to render MQ-135 Air Quality Index (Prototype Indicator) hero cards
   * on both Poultry and Mushroom pages with derived score, preserved raw 12-bit ADC count,
   * transparent classification (Good/Moderate/Poor/Unavailable), and provenance.
   */
  applyMQ135AQITileState(cfg, item) {
    const cardEl = document.getElementById(cfg.cardId);
    if (!cardEl) return;

    const valEl = document.getElementById(cfg.valId);
    const rawAdcEl = document.getElementById(cfg.rawAdcId);
    const statusEl = document.getElementById(cfg.statusId);
    const sourceEl = document.getElementById(cfg.sourceId);
    const badgeEl = document.getElementById(cfg.badgeId);
    const freshEl = document.getElementById(cfg.freshId);

    const prov = this.getProvenanceDisplay(item);
    if (prov.isUnavailable) {
      cardEl.className = "metric-card unavailable" + (cardEl.classList.contains("hero") ? " hero" : "");
      if (valEl) {
        valEl.textContent = "Unavailable";
        valEl.style.fontSize = "18px";
      }
      if (rawAdcEl) rawAdcEl.textContent = "MQ-135 Raw ADC: — / 4095";
      if (statusEl) {
        statusEl.className = "method-tag";
        statusEl.textContent = "Unavailable";
      }
      if (sourceEl) sourceEl.textContent = "ESP32 / MQ-135 Offline";
      if (badgeEl) {
        badgeEl.className = "badge-prov";
        badgeEl.innerHTML = `<span class="dot"></span>Unavailable`;
      }
      if (freshEl) freshEl.textContent = "—";
      return;
    }

    const rawAdc = Number(item.raw_adc !== null && item.raw_adc !== undefined ? item.raw_adc : item.numeric_value);
    const derivedIdx =
      item.derived_index !== null && item.derived_index !== undefined
        ? Number(item.derived_index)
        : Math.round(Math.min(500.0, Math.max(0.0, ((rawAdc - 120.0) / 600.0) * 100.0)) * 10) / 10;

    const category =
      item.aqi_category || (derivedIdx < 35.0 ? "Good" : derivedIdx < 70.0 ? "Moderate" : "Poor");
    const catMeta =
      category === "Poor"
        ? { pillClass: "risk-pill high", cardStatusClass: "status-critical" }
        : category === "Moderate"
        ? { pillClass: "risk-pill moderate", cardStatusClass: "status-warning" }
        : { pillClass: "risk-pill low", cardStatusClass: "status-normal" };

    const isHero = cardEl.classList.contains("hero");
    cardEl.className = `${prov.cardClass}${isHero ? " hero" : ""} ${catMeta.cardStatusClass}`;
    if (valEl) {
      valEl.textContent = window.FarmAPI.formatNumber(derivedIdx);
      valEl.style.fontSize = "";
    }
    if (rawAdcEl) {
      rawAdcEl.textContent = `MQ-135 Raw ADC: ${Math.round(rawAdc)} / 4095`;
    }
    if (statusEl) {
      statusEl.className = catMeta.pillClass;
      statusEl.textContent = category;
    }
    if (sourceEl) {
      sourceEl.textContent = prov.isHw ? "ESP32 / MQ-135 (GPIO 35)" : "ESP32 / MQ-135 (Prototype)";
    }
    if (badgeEl) {
      badgeEl.className = `badge-prov ${prov.badgeClass}`;
      badgeEl.innerHTML = `<span class="dot"></span>${prov.badgeText}`;
    }
    if (freshEl) {
      freshEl.textContent = prov.isStale ? `Recorded ${prov.relTime}` : prov.relTime;
    }
  }

  renderKPIParameterCards(readings, domainAlerts = []) {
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
        { id: "indoor_temperature", label: "Indoor Temperature", unit: "°C", basis: "DHT11 sensor (GPIO 4)" },
        { id: "relative_humidity", label: "Relative Humidity", unit: "%", basis: "DHT11 sensor (GPIO 4)" },
        { id: "ammonia_ppm", label: "Ammonia (NH₃)", unit: "ppm", basis: "Prototype / electrochemical sensor" },
        { id: "air_quality_index", label: "Air Quality Index (Prototype)", unit: "idx", basis: "MQ-135 gas sensor (GPIO 35 · uncalibrated relative index)" },
      ],
      mushroom: [
        { id: "indoor_temperature", label: "Indoor Temperature", unit: "°C", basis: "DHT11 sensor (GPIO 4)" },
        { id: "relative_humidity", label: "Relative Humidity", unit: "%", basis: "DHT11 sensor (GPIO 4)" },
        { id: "substrate_moisture_index", label: "Substrate Moisture Index", unit: "idx", basis: "Soil moisture sensor (GPIO 34 · uncalibrated index)" },
        { id: "air_quality_index", label: "Air Quality Index (Prototype)", unit: "idx", basis: "MQ-135 gas sensor (GPIO 35 · uncalibrated relative index)" },
        { id: "nitrogen_mg_kg", label: "Nitrogen (N)", unit: "mg/kg", basis: "NPK sensor (provisional extractable substrate mg/kg)" },
        { id: "phosphorus_mg_kg", label: "Phosphorus (P)", unit: "mg/kg", basis: "NPK sensor (provisional extractable substrate mg/kg)" },
        { id: "potassium_mg_kg", label: "Potassium (K)", unit: "mg/kg", basis: "NPK sensor (provisional extractable substrate mg/kg)" },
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
        const prov = this.getProvenanceDisplay(item);
        const evalSt = this._evaluateParameterStatus(param.id, item, domainAlerts);
        const sourceDesc = this._getSensorSourceDescriptor(param.id, prov);
        const isUnavailable = prov.isUnavailable;
        const isIndex = param.id === "substrate_moisture_index" || param.id === "air_quality_index";
        const paramLabel = (param.label || window.FarmAPI.getParameterLabel(param.id)).toUpperCase();

        if (isUnavailable) {
          const isDS18B = param.id === "water_temperature";
          const unavailBadge = isDS18B ? "NOT CONNECTED" : "Unavailable";
          const unavailBody = isDS18B
            ? "DS18B20 probe not connected (requires 4.7k-ohm pull-up)"
            : "Physical sensor not installed";

          return `
            <div class="metric-card unavailable" data-testid="metric-${param.id}">
              <div class="metric-header">
                <span class="metric-label">${paramLabel}</span>
                <span class="${evalSt.pillClass}">${evalSt.label}</span>
              </div>
              <div class="metric-body" style="min-height:36px; align-items:center;">
                <span style="font-size:12px; color:var(--text-3); font-weight:500;">
                  ${unavailBody}
                </span>
              </div>
              <div class="metric-source-line">
                <span>${this._escapeHtml(sourceDesc)}</span>
                <span class="badge-prov ${isDS18B ? "unconnected" : ""}"><span class="dot"></span>${unavailBadge}</span>
              </div>
              <div class="metric-footer">
                <span>${isDS18B ? "Hardware probe unavailable" : "Awaiting hardware"}</span>
                <span>—</span>
              </div>
            </div>
          `;
        }

        const relTime = prov.relTime;
        const provClass = prov.badgeClass;
        const provText = prov.badgeText;
        const cardClass = `${prov.cardClass}${evalSt.cardStatusClass ? " " + evalSt.cardStatusClass : ""}`;
        const displayLabel = prov.isProxy ? "WATER TEMP · AMBIENT PROXY" : paramLabel;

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
          basisNote = `<span style="font-size:10px; color:var(--text-3); display:block; margin-top:2px;">${this._escapeHtml(item.sensor_note || "DS18B20 (GPIO 18): Not Connected · Live DHT11 proxy")}</span>`;
        } else if (param.id === "ammonia_mg_l") {
          basisNote = `<span style="font-size:10px; color:var(--text-3); display:block; margin-top:2px;">Unionized toxic NH₃ basis</span>`;
        }

        return `
          <div class="${cardClass}" data-testid="metric-${param.id}">
            <div class="metric-header">
              <span class="metric-label">${displayLabel}</span>
              <span class="${evalSt.pillClass}">${evalSt.label}</span>
            </div>
            <div class="metric-body">
              <span class="metric-value num">${window.FarmAPI.formatNumber(item.numeric_value)}</span>
              <span class="metric-unit">${unitText}</span>
              ${uncalibratedTag}
              ${staleTag}
            </div>
            <div class="metric-source-line">
              <span>${this._escapeHtml(sourceDesc)}</span>
              <span class="badge-prov ${provClass}">
                <span class="dot"></span>${provText}
              </span>
            </div>
            ${basisNote}
            <div class="metric-footer">
              <span>${prov.isProxy ? "DS18B20: Not Connected" : `Unit #${item.farm_unit_id || this.getDefaultFarmUnitId() || 1}`}</span>
              <span class="num">${prov.isStale ? "Recorded " + relTime : relTime}</span>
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
        poultrySeries: this.poultryChartSeries || "all",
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
          mushroomSeries: this.mushroomChartSeries || "all",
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

      setVal("weatherTemp", `${window.FarmAPI.formatNumber(weather.ambient_temperature_c)} °C`);
      setVal("weatherHumidity", `${window.FarmAPI.formatNumber(weather.relative_humidity_pct)} %`);
      setVal("weatherCondition", weather.weather_condition || "Clear");
      setVal("weatherRain", `${window.FarmAPI.formatNumber(weather.precipitation_rate_mm_h)} mm/h`);
      setVal(
        "weatherRainProb",
        weather.precipitation_probability_pct !== null && weather.precipitation_probability_pct !== undefined
          ? `${Math.round(Number(weather.precipitation_probability_pct))}%`
          : "N/A"
      );
      setVal("weatherSolar", `${window.FarmAPI.formatNumber(weather.solar_radiation_w_m2, 0)} W/m²`);
      setVal("weatherWind", `${window.FarmAPI.formatNumber(weather.wind_speed_m_s)} m/s`);

      const sourceTagEl = document.getElementById("weatherSourceTag");
      if (sourceTagEl) {
        sourceTagEl.textContent = weather.is_mock ? "Offline Diurnal Model" : "Open-Meteo API";
      }

      const recEl = document.getElementById("weatherRecommendation");
      if (recEl) {
        const extT = Number(weather.ambient_temperature_c);
        const extRh = Number(weather.relative_humidity_pct);
        const rain = Number(weather.precipitation_rate_mm_h || 0);
        let recText = "External conditions are mild. Standard cross-ventilation and routine pond monitoring recommended.";
        if (rain >= 0.5) {
          recText = "Active precipitation detected outdoors: verify pond bund drainage/runoff control and limit humid intake air into mushroom rooms.";
        } else if (!isNaN(extT) && extT >= 32.0) {
          recText = "High external ambient heat: prioritize poultry tunnel ventilation/cooling pads and monitor pond surface oxygen depletion.";
        } else if (!isNaN(extRh) && extRh >= 82.0) {
          recText = "High external humidity: watch poultry shed litter moisture closely and verify fresh-air exchange rates.";
        } else if (!isNaN(extT) && extT <= 18.0) {
          recText = "Cool outdoor air: conserve thermal insulation inside poultry brooding zones and mushroom fruiting rooms.";
        }
        recEl.textContent = recText;
      }

      const providerEl = document.getElementById("weatherProviderName");
      if (providerEl) {
        if (weather.is_mock) {
          providerEl.textContent = "External: Offline Model";
          providerEl.className = "weather-condition-pill mock-mode";
          providerEl.title = `Simulated diurnal weather model (${weather.source_provider}) — segregated from farm sensors`;
        } else {
          const staleTag = weather.is_stale ? " (Stale)" : "";
          const ageTag = weather.cache_age_seconds !== null && weather.cache_age_seconds !== undefined ? ` [${Math.round(weather.cache_age_seconds)}s old]` : "";
          providerEl.textContent = `External: Open-Meteo${staleTag}`;
          providerEl.className = `weather-condition-pill ${weather.is_stale ? "mock-mode" : "live-mode"}`;
          providerEl.title = `Real-time meteorological observations via Open-Meteo API${ageTag} — segregated from farm sensors`;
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
      // Poultry (4 species) — Standardized 4 parameters
      broiler_chicken: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 22.5, warning: 28.5, critical: 34.5, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 62.0, warning: 76.0, critical: 86.0, jitter: 1.5 },
        { parameter_id: "ammonia_ppm", unit: "ppm", normal: 12.0, warning: 22.0, critical: 35.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 165.0, warning: 360.0, critical: 580.0, jitter: 8.0 },
      ],
      layer_chicken: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 21.0, warning: 28.0, critical: 34.0, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 58.0, warning: 74.0, critical: 84.0, jitter: 1.5 },
        { parameter_id: "ammonia_ppm", unit: "ppm", normal: 11.0, warning: 21.0, critical: 33.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 160.0, warning: 350.0, critical: 560.0, jitter: 8.0 },
      ],
      country_chicken_desi: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 25.0, warning: 32.5, critical: 38.0, jitter: 0.5 },
        { parameter_id: "relative_humidity", unit: "%", normal: 55.0, warning: 72.0, critical: 82.0, jitter: 1.5 },
        { parameter_id: "ammonia_ppm", unit: "ppm", normal: 10.0, warning: 20.0, critical: 30.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 155.0, warning: 345.0, critical: 550.0, jitter: 8.0 },
      ],
      turkey: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 19.5, warning: 26.5, critical: 33.0, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 59.0, warning: 75.0, critical: 85.0, jitter: 1.5 },
        { parameter_id: "ammonia_ppm", unit: "ppm", normal: 13.0, warning: 23.0, critical: 34.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 170.0, warning: 365.0, critical: 590.0, jitter: 8.0 },
      ],
      // Mushroom (4 species) — Standardized 7 parameters
      oyster_mushroom: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 20.5, warning: 26.5, critical: 32.0, jitter: 0.3 },
        { parameter_id: "relative_humidity", unit: "%", normal: 88.5, warning: 73.0, critical: 58.0, jitter: 1.0 },
        { parameter_id: "substrate_moisture_index", unit: "index", normal: 68.0, warning: 54.0, critical: 42.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 165.0, warning: 360.0, critical: 580.0, jitter: 8.0 },
        { parameter_id: "nitrogen_mg_kg", unit: "mg/kg", normal: 110.0, warning: 22.0, critical: 8.0, jitter: 3.0 },
        { parameter_id: "phosphorus_mg_kg", unit: "mg/kg", normal: 55.0, warning: 12.0, critical: 4.0, jitter: 1.5 },
        { parameter_id: "potassium_mg_kg", unit: "mg/kg", normal: 140.0, warning: 30.0, critical: 10.0, jitter: 4.0 },
      ],
      button_mushroom: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 16.5, warning: 21.5, critical: 26.5, jitter: 0.3 },
        { parameter_id: "relative_humidity", unit: "%", normal: 87.0, warning: 74.0, critical: 60.0, jitter: 1.0 },
        { parameter_id: "substrate_moisture_index", unit: "index", normal: 70.0, warning: 55.0, critical: 40.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 155.0, warning: 350.0, critical: 560.0, jitter: 8.0 },
        { parameter_id: "nitrogen_mg_kg", unit: "mg/kg", normal: 120.0, warning: 24.0, critical: 8.0, jitter: 3.0 },
        { parameter_id: "phosphorus_mg_kg", unit: "mg/kg", normal: 60.0, warning: 12.0, critical: 4.0, jitter: 1.5 },
        { parameter_id: "potassium_mg_kg", unit: "mg/kg", normal: 150.0, warning: 32.0, critical: 12.0, jitter: 4.0 },
      ],
      milky_mushroom: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 31.5, warning: 24.0, critical: 18.5, jitter: 0.4 },
        { parameter_id: "relative_humidity", unit: "%", normal: 82.5, warning: 68.0, critical: 52.0, jitter: 1.0 },
        { parameter_id: "substrate_moisture_index", unit: "index", normal: 72.0, warning: 56.0, critical: 44.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 160.0, warning: 355.0, critical: 570.0, jitter: 8.0 },
        { parameter_id: "nitrogen_mg_kg", unit: "mg/kg", normal: 105.0, warning: 22.0, critical: 8.0, jitter: 3.0 },
        { parameter_id: "phosphorus_mg_kg", unit: "mg/kg", normal: 52.0, warning: 11.0, critical: 4.0, jitter: 1.5 },
        { parameter_id: "potassium_mg_kg", unit: "mg/kg", normal: 135.0, warning: 28.0, critical: 10.0, jitter: 4.0 },
      ],
      shiitake: [
        { parameter_id: "indoor_temperature", unit: "°C", normal: 18.0, warning: 24.5, critical: 30.0, jitter: 0.3 },
        { parameter_id: "relative_humidity", unit: "%", normal: 84.0, warning: 70.0, critical: 55.0, jitter: 1.0 },
        { parameter_id: "substrate_moisture_index", unit: "index", normal: 69.0, warning: 53.0, critical: 41.0, jitter: 1.0 },
        { parameter_id: "air_quality_index", unit: "index", normal: 150.0, warning: 345.0, critical: 555.0, jitter: 8.0 },
        { parameter_id: "nitrogen_mg_kg", unit: "mg/kg", normal: 95.0, warning: 20.0, critical: 7.0, jitter: 3.0 },
        { parameter_id: "phosphorus_mg_kg", unit: "mg/kg", normal: 48.0, warning: 10.0, critical: 4.0, jitter: 1.5 },
        { parameter_id: "potassium_mg_kg", unit: "mg/kg", normal: 125.0, warning: 26.0, critical: 9.0, jitter: 4.0 },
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
      const nodeStatus = (hwStatus?.node_status || "").toUpperCase();
      if (hwStatus && hwStatus.is_streaming) {
        hwEl.textContent = "Hardware Live";
        hwEl.style.color = "var(--ok)";
        if (hwSubEl) hwSubEl.textContent = `ESP32 • ${hwStatus.com_port || "COM3"}`;
      } else if (nodeStatus === "STALE") {
        hwEl.textContent = "Hardware Stale";
        hwEl.style.color = "var(--warn)";
        if (hwSubEl) hwSubEl.textContent = "Last reading >180s ago";
      } else if (nodeStatus === "DISCONNECTED" || nodeStatus === "OFFLINE") {
        hwEl.textContent = "Hardware Offline";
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
