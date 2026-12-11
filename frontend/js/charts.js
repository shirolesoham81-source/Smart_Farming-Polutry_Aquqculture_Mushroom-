/**
 * ==============================================================================
 * FarmCharts - Chart.js Timeseries Visualizer for Agricultural Microclimates
 * ==============================================================================
 * Monochrome Instrument Design Language (v2 Rebuild)
 * - Restrained palette: CSS tokens (--accent, #3B82F6, #F59E0B, #A855F7)
 * - 1.5px lines, zero point markers except hover, no decorative fills
 * - Horizontal gridlines only (1px var(--border)), tabular-num axes
 * - spanGaps: false; hardware segments solid, simulated dashed
 * - Accessible "View as table" toggle alternative
 * - Instant theme re-render on 'themechange' without reload
 * ==============================================================================
 */

class FarmChartsManager {
  constructor() {
    this.instances = {};
    this.buffer = {};
    this.maxBufferSize = 30;
    this.lastRenderOptions = {};
    this.tableViews = {};

    // Re-theme active charts on theme toggle without page reload
    if (typeof window !== "undefined") {
      window.addEventListener("themechange", () => {
        Object.keys(this.lastRenderOptions).forEach((canvasId) => {
          const opt = this.lastRenderOptions[canvasId];
          if (opt) {
            if (opt.isDomainAvailability) {
              this.renderDomainAvailabilityChart(canvasId, opt.domains, opt.emptyContainerId);
            } else if (opt.isHistorical) {
              this.renderHistoricalTimeseries(canvasId, opt);
            } else {
              this.renderTimeSeries(canvasId, opt);
            }
          }
        });
      });
    }
  }

  _parseTs(ts) {
    if (!ts) return new Date();
    if (window.FarmAPI && typeof window.FarmAPI.parseUtcDate === "function") {
      const parsed = window.FarmAPI.parseUtcDate(ts);
      if (parsed && !isNaN(parsed.getTime())) return parsed;
    }
    return new Date(ts);
  }

  getThemeTokens() {
    if (typeof document === "undefined") {
      return {
        accent: "#047857",
        border: "#E6E6E9",
        text: "#0A0A0B",
        text2: "#52525B",
        text3: "#71717A",
        surface: "#FFFFFF",
        subtle: "#F7F7F8",
        blue: "#3B82F6",
        amber: "#F59E0B",
        purple: "#A855F7",
      };
    }
    const cs = getComputedStyle(document.documentElement);
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    return {
      accent: cs.getPropertyValue("--accent").trim() || (isDark ? "#34D399" : "#047857"),
      border: cs.getPropertyValue("--border").trim() || (isDark ? "#232326" : "#E6E6E9"),
      text: cs.getPropertyValue("--text").trim() || (isDark ? "#ECECEE" : "#0A0A0B"),
      text2: cs.getPropertyValue("--text-2").trim() || (isDark ? "#A1A1AA" : "#52525B"),
      text3: cs.getPropertyValue("--text-3").trim() || (isDark ? "#8B8B94" : "#71717A"),
      surface: cs.getPropertyValue("--surface").trim() || (isDark ? "#111113" : "#FFFFFF"),
      subtle: cs.getPropertyValue("--subtle").trim() || (isDark ? "#18181B" : "#F7F7F8"),
      blue: "#3B82F6",
      amber: isDark ? "#FBBF24" : "#F59E0B",
      purple: isDark ? "#C084FC" : "#A855F7",
    };
  }

  /**
   * Return verified provenance label for a timeseries.
   * Strictly avoids labeling unverified data as 'Hardware'.
   */
  getSeriesProvenanceLabel(series) {
    if (!series || series.length === 0) return "Recorded";
    const hasHardware = series.some((p) => (p.source || "").toLowerCase() === "hardware" && !p.is_sim);
    const hasSim = series.some((p) => p.is_sim || (p.source || "").toLowerCase() === "simulation");
    if (hasHardware && hasSim) return "Hardware & Simulation";
    if (hasHardware) return "Hardware";
    if (hasSim) return "Simulated";
    const isImport = series.some((p) => (p.source || "").toLowerCase() === "dataset_import");
    if (isImport) return "Dataset Import";
    return "Recorded";
  }

  clearSpeciesBuffer(speciesId) {
    if (speciesId && this.buffer[speciesId]) {
      delete this.buffer[speciesId];
    }
  }

  recordReading(speciesId, item) {
    if (!speciesId || !item || !item.parameter_id) return;
    if (!this.buffer[speciesId]) {
      this.buffer[speciesId] = {};
    }
    const pid = item.parameter_id;
    if (!this.buffer[speciesId][pid]) {
      this.buffer[speciesId][pid] = [];
    }

    const series = this.buffer[speciesId][pid];
    const timestamp = item.recorded_at ? this._parseTs(item.recorded_at) : new Date();

    const lastEntry = series[series.length - 1];
    if (lastEntry && Math.abs(lastEntry.t.getTime() - timestamp.getTime()) < 500) {
      lastEntry.val = item.numeric_value;
      return;
    }

    series.push({
      t: timestamp,
      val: item.numeric_value,
      unit: item.unit,
      source: item.source_type,
      is_sim: item.is_simulated,
    });

    if (series.length > this.maxBufferSize) {
      series.shift();
    }
  }

  destroy(canvasId) {
    if (this.instances[canvasId]) {
      try {
        this.instances[canvasId].destroy();
      } catch (e) {
        console.warn(`Chart cleanup warning on ${canvasId}:`, e);
      }
      delete this.instances[canvasId];
    }
  }

  /**
   * Toggle between Canvas chart and tabular view
   */
  toggleTableView(canvasId, tableContainerId) {
    const canvas = document.getElementById(canvasId);
    const tableCont = document.getElementById(tableContainerId);
    if (!canvas || !tableCont) return;

    this.tableViews[canvasId] = !this.tableViews[canvasId];
    const isTable = this.tableViews[canvasId];

    if (isTable) {
      canvas.style.display = "none";
      tableCont.style.display = "block";
      this.renderTableForChart(canvasId, tableCont);
    } else {
      canvas.style.display = "block";
      tableCont.style.display = "none";
    }
  }

  renderTableForChart(canvasId, tableCont) {
    const opt = this.lastRenderOptions[canvasId];
    if (!opt || !opt.readings || !opt.readings.length) {
      tableCont.innerHTML = `<div style="padding: 16px; color: var(--text-3); font-size: 13px; text-align: center;">No data available for tabular view.</div>`;
      return;
    }

    const filteredRows = opt.domain === "mushroom"
      ? opt.readings.filter((r) => r.parameter_id !== "co2_ppm" && r.parameter_id !== "substrate_temperature")
      : opt.readings;

    const rows = filteredRows
      .slice(0, 50)
      .map((r) => {
        const d = this._parseTs(r.recorded_at);
        const timeStr = isNaN(d.getTime()) ? r.recorded_at : d.toLocaleString();
        const prov = r.is_simulated ? "Simulated" : (r.source_type === "hardware" ? "Hardware" : "Recorded");
        return `
          <tr>
            <td class="num">${timeStr}</td>
            <td>${r.parameter_id.replace(/_/g, " ")}</td>
            <td class="num" style="font-weight: 600;">${r.numeric_value !== null ? r.numeric_value : "—"}</td>
            <td>${r.unit || ""}</td>
            <td><span class="badge-prov ${r.is_simulated ? "simulated" : "hardware"}">${prov}</span></td>
          </tr>
        `;
      })
      .join("");

    tableCont.innerHTML = `
      <div class="table-wrapper" style="max-height: 260px; overflow-y: auto;">
        <table>
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Parameter</th>
              <th>Reading</th>
              <th>Unit</th>
              <th>Provenance</th>
            </tr>
          </thead>
          <tbody>
            ${rows}
          </tbody>
        </table>
      </div>
    `;
  }

  /**
   * Render real-time buffered timeseries
   */
  renderTimeSeries(canvasId, options = {}) {
    this.lastRenderOptions[canvasId] = { ...options, isHistorical: false };
    const {
      speciesId,
      primaryParam,
      secondaryParam = null,
      primaryLabel = null,
      secondaryLabel = null,
      emptyContainerId = null,
    } = options;

    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    if (typeof Chart === "undefined") {
      console.warn("Chart.js is not loaded.");
      return;
    }

    const tokens = this.getThemeTokens();
    const speciesData = this.buffer[speciesId] || {};
    const primarySeries = speciesData[primaryParam] || [];
    const secondarySeries = secondaryParam ? speciesData[secondaryParam] || [] : [];
    const hasData = primarySeries.length > 0 || secondarySeries.length > 0;

    if (emptyContainerId) {
      const emptyEl = document.getElementById(emptyContainerId);
      if (emptyEl) emptyEl.style.display = hasData ? "none" : "flex";
    }

    if (!hasData) {
      this.destroy(canvasId);
      return;
    }

    const allTimestamps = [
      ...primarySeries.map((d) => d.t),
      ...secondarySeries.map((d) => d.t),
    ].sort((a, b) => a.getTime() - b.getTime());

    const uniqueTimestamps = [];
    allTimestamps.forEach((t) => {
      if (
        !uniqueTimestamps.length ||
        Math.abs(uniqueTimestamps[uniqueTimestamps.length - 1].getTime() - t.getTime()) > 500
      ) {
        uniqueTimestamps.push(t);
      }
    });

    const xLabels = uniqueTimestamps.map((t) =>
      t.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })
    );

    const primaryUnit = primarySeries[0]?.unit || "";
    const primarySourceName = this.getSeriesProvenanceLabel(primarySeries);
    const isPrimarySim = primarySourceName === "Simulated";

    const datasets = [
      {
        label: `${primaryLabel || primaryParam} (${primaryUnit})`,
        data: uniqueTimestamps.map((t) => {
          const match = primarySeries.find((p) => Math.abs(p.t.getTime() - t.getTime()) < 1000);
          return match ? match.val : null;
        }),
        borderColor: tokens.accent,
        backgroundColor: "transparent",
        borderWidth: 1.5,
        borderDash: isPrimarySim ? [4, 4] : [],
        tension: 0.2,
        pointRadius: 0,
        pointHoverRadius: 4,
        pointBackgroundColor: tokens.accent,
        spanGaps: false,
        yAxisID: "yPrimary",
      },
    ];

    let hasSecondaryAxis = false;
    if (secondaryParam && secondarySeries.length > 0) {
      hasSecondaryAxis = true;
      const secondaryUnit = secondarySeries[0]?.unit || "";
      const secSourceName = this.getSeriesProvenanceLabel(secondarySeries);
      const isSecSim = secSourceName === "Simulated";

      datasets.push({
        label: `${secondaryLabel || secondaryParam} (${secondaryUnit})`,
        data: uniqueTimestamps.map((t) => {
          const match = secondarySeries.find((p) => Math.abs(p.t.getTime() - t.getTime()) < 1000);
          return match ? match.val : null;
        }),
        borderColor: tokens.blue,
        backgroundColor: "transparent",
        borderWidth: 1.5,
        borderDash: isSecSim ? [4, 4] : [],
        tension: 0.2,
        pointRadius: 0,
        pointHoverRadius: 4,
        pointBackgroundColor: tokens.blue,
        spanGaps: false,
        yAxisID: "ySecondary",
      });
    }

    const chartConfig = {
      type: "line",
      data: {
        labels: xLabels,
        datasets: datasets,
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 250 },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: {
            position: "top",
            align: "end",
            labels: {
              color: tokens.text2,
              font: { family: "Inter", size: 11, weight: "500" },
              boxWidth: 12,
              boxHeight: 12,
              usePointStyle: false,
            },
          },
          tooltip: {
            backgroundColor: tokens.surface,
            titleColor: tokens.text,
            bodyColor: tokens.text2,
            borderColor: tokens.border,
            borderWidth: 1,
            padding: 10,
            displayColors: true,
            boxPadding: 4,
            callbacks: {
              label: (context) => {
                const label = context.dataset.label || "";
                const val = context.parsed.y;
                return `${label}: ${val !== null ? val : "—"}`;
              },
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: {
              color: tokens.text3,
              font: { family: "Inter", size: 11 },
              maxTicksLimit: 8,
            },
          },
          yPrimary: {
            type: "linear",
            position: "left",
            grid: { color: tokens.border, drawBorder: false },
            ticks: {
              color: tokens.text3,
              font: { family: "Inter", size: 11 },
              callback: (val) => `${val} ${primaryUnit}`,
            },
          },
        },
      },
    };

    if (hasSecondaryAxis) {
      chartConfig.options.scales.ySecondary = {
        type: "linear",
        position: "right",
        grid: { drawOnChartArea: false },
        ticks: {
          color: tokens.text3,
          font: { family: "Inter", size: 11 },
          callback: (val) => `${val} ${secondarySeries[0]?.unit || ""}`,
        },
      };
    }

    this.destroy(canvasId);
    const ctx = canvas.getContext("2d");
    this.instances[canvasId] = new Chart(ctx, chartConfig);
  }

  /**
   * Render historical timeseries retrieved from API
   */
  renderHistoricalTimeseries(canvasId, options = {}) {
    this.lastRenderOptions[canvasId] = { ...options, isHistorical: true };
    const {
      domain = "aquaculture",
      speciesId = "rohu",
      readings = [],
      rangeKey = "24h",
      emptyContainerId = "chartEmptyState",
      emptyMessage = null,
      filterParam = null,
    } = options;

    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    if (typeof Chart === "undefined") {
      console.warn("Chart.js is not loaded.");
      return;
    }

    const emptyEl = emptyContainerId ? document.getElementById(emptyContainerId) : null;
    const tokens = this.getThemeTokens();

    if (this.tableViews[canvasId] && options.tableContainerId) {
      const tableCont = document.getElementById(options.tableContainerId);
      if (tableCont) this.renderTableForChart(canvasId, tableCont);
    }

    if (!readings || readings.length === 0) {
      if (emptyEl) {
        emptyEl.style.display = "flex";
        const p = emptyEl.querySelector("p");
        if (p) {
          p.innerHTML = emptyMessage || `No historical data available yet for <b>${speciesId.replace(/_/g, " ")}</b> within <b>${rangeKey.toUpperCase()}</b>.`;
        }
      }
      this.destroy(canvasId);
      return;
    }

    if (emptyEl) emptyEl.style.display = "none";

    // Organize records by parameter
    const paramSeriesMap = {};
    const timestampSet = new Set();

    readings.forEach((r) => {
      if (domain === "mushroom" && (r.parameter_id === "co2_ppm" || r.parameter_id === "substrate_temperature")) {
        return;
      }
      if (filterParam && filterParam !== "all" && r.parameter_id !== filterParam) {
        return;
      }
      const pid = r.parameter_id;
      if (!paramSeriesMap[pid]) paramSeriesMap[pid] = [];
      const d = this._parseTs(r.recorded_at);
      if (isNaN(d.getTime())) return;
      const tsMs = d.getTime();
      timestampSet.add(tsMs);

      paramSeriesMap[pid].push({
        t: d,
        tsMs: tsMs,
        val: r.numeric_value,
        unit: r.unit,
        source: r.source_type,
        is_sim: r.is_simulated,
      });
    });

    const sortedTsMs = Array.from(timestampSet).sort((a, b) => a - b);
    if (sortedTsMs.length === 0) {
      if (emptyEl) emptyEl.style.display = "flex";
      this.destroy(canvasId);
      return;
    }

    const isMultiDay = rangeKey === "7d" || rangeKey === "30d";
    const xLabels = sortedTsMs.map((ms) => {
      const d = new Date(ms);
      if (isMultiDay) {
        return d.toLocaleDateString([], { month: "short", day: "numeric" }) + " " +
               d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      }
      return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: rangeKey === "1h" ? "2-digit" : undefined });
    });

    const datasets = [];
    let primaryUnit = "";
    let secondaryUnit = "";
    let hasSecondaryAxis = false;

    if (domain === "aquaculture") {
      primaryUnit = "°C";
      secondaryUnit = "mg/L";

      const tempSeries = paramSeriesMap["water_temperature"] || [];
      const doSeries = paramSeriesMap["dissolved_oxygen"] || [];
      const phSeries = paramSeriesMap["ph_level"] || [];

      if (tempSeries.length > 0) {
        const isSim = this.getSeriesProvenanceLabel(tempSeries) === "Simulated";
        datasets.push({
          label: "Water Temperature (°C)",
          data: sortedTsMs.map((ms) => {
            const m = tempSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: tokens.accent,
          backgroundColor: "transparent",
          borderWidth: 1.5,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.2,
          pointRadius: 0,
          pointHoverRadius: 4,
          pointBackgroundColor: tokens.accent,
          spanGaps: false,
          yAxisID: "yPrimary",
        });
      }

      const hasTemp = tempSeries.length > 0;
      if (!hasTemp) primaryUnit = "mg/L";
      if (doSeries.length > 0) {
        hasSecondaryAxis = tempSeries.length > 0;
        const isSim = this.getSeriesProvenanceLabel(doSeries) === "Simulated";
        datasets.push({
          label: "Dissolved Oxygen (mg/L)",
          data: sortedTsMs.map((ms) => {
            const m = doSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: tokens.blue,
          backgroundColor: "transparent",
          borderWidth: 1.5,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.2,
          pointRadius: 0,
          pointHoverRadius: 4,
          pointBackgroundColor: tokens.blue,
          spanGaps: false,
          yAxisID: hasSecondaryAxis ? "ySecondary" : "yPrimary",
        });
      }

      if (phSeries.length > 0 && datasets.length < 2) {
        const isSim = this.getSeriesProvenanceLabel(phSeries) === "Simulated";
        datasets.push({
          label: "pH Level",
          data: sortedTsMs.map((ms) => {
            const m = phSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: tokens.amber,
          backgroundColor: "transparent",
          borderWidth: 1.5,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.2,
          pointRadius: 0,
          pointHoverRadius: 4,
          pointBackgroundColor: tokens.amber,
          spanGaps: false,
          yAxisID: "yPrimary",
        });
      }
    } else if (domain === "poultry") {
      const seriesMode = options.poultrySeries || "all";
      primaryUnit = "°C";
      secondaryUnit = "%";

      const tempSeries = paramSeriesMap["indoor_temperature"] || [];
      const rhSeries = paramSeriesMap["relative_humidity"] || [];
      const aqiSeries = paramSeriesMap["air_quality_index"] || [];
      const includeClimate = seriesMode === "all" || seriesMode === "climate";
      const includeAqi = seriesMode === "all" || seriesMode === "aqi";

      if (includeClimate && tempSeries.length > 0) {
        const isSim = this.getSeriesProvenanceLabel(tempSeries) === "Simulated";
        datasets.push({
          label: "Shed Temperature (°C)",
          data: sortedTsMs.map((ms) => {
            const m = tempSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: tokens.accent,
          backgroundColor: "transparent",
          borderWidth: 1.5,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.2,
          pointRadius: 0,
          pointHoverRadius: 4,
          pointBackgroundColor: tokens.accent,
          spanGaps: false,
          yAxisID: "yPrimary",
        });
      }

      const hasTemp = includeClimate && tempSeries.length > 0;
      if (!hasTemp) primaryUnit = "%";
      if (includeClimate && rhSeries.length > 0) {
        hasSecondaryAxis = hasTemp;
        const isSim = this.getSeriesProvenanceLabel(rhSeries) === "Simulated";
        datasets.push({
          label: "Relative Humidity (%)",
          data: sortedTsMs.map((ms) => {
            const m = rhSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: tokens.blue,
          backgroundColor: "transparent",
          borderWidth: 1.5,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.2,
          pointRadius: 0,
          pointHoverRadius: 4,
          pointBackgroundColor: tokens.blue,
          spanGaps: false,
          yAxisID: hasSecondaryAxis ? "ySecondary" : "yPrimary",
        });
      }

      if (includeAqi && aqiSeries.length > 0) {
        const isSim = this.getSeriesProvenanceLabel(aqiSeries) === "Simulated";
        const useSecondary = hasTemp && !hasSecondaryAxis;
        if (!hasTemp && (!includeClimate || rhSeries.length === 0)) {
          primaryUnit = "idx";
        } else if (hasTemp && !hasSecondaryAxis) {
          hasSecondaryAxis = true;
          secondaryUnit = "idx";
        }
        datasets.push({
          label: "MQ-135 Air Quality Index [Prototype idx]",
          data: sortedTsMs.map((ms) => {
            const m = aqiSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            if (!m || m.val === null || m.val === undefined) return null;
            // Convert raw ADC (120 baseline, 600 span) consistently to Prototype AQI (0-500 idx)
            return Math.round(Math.max(0, Math.min(500, ((Number(m.val) - 120) / 600) * 100)) * 10) / 10;
          }),
          borderColor: tokens.purple,
          backgroundColor: "transparent",
          borderWidth: 1.5,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.2,
          pointRadius: 0,
          pointHoverRadius: 4,
          pointBackgroundColor: tokens.purple,
          spanGaps: false,
          yAxisID: (seriesMode === "aqi" || (!hasTemp && (!includeClimate || rhSeries.length === 0))) ? "yPrimary" : "ySecondary",
        });
      }
    } else if (domain === "mushroom") {
      primaryUnit = "°C";
      secondaryUnit = "%";

      const tempSeries = paramSeriesMap["indoor_temperature"] || [];
      const rhSeries = paramSeriesMap["relative_humidity"] || [];
      const moistSeries = paramSeriesMap["substrate_moisture_index"] || [];
      const aqiSeries = paramSeriesMap["air_quality_index"] || [];
      const nSeries = paramSeriesMap["nitrogen_mg_kg"] || [];
      const pSeries = paramSeriesMap["phosphorus_mg_kg"] || [];
      const kSeries = paramSeriesMap["potassium_mg_kg"] || [];

      // Check if this chart is specifically for indexes & substrate NPK nutrients
      if (options.chartType === "indexes") {
        const mMode = options.mushroomSeries || "all";
        const showIndexes = mMode === "all" || mMode === "indexes";
        const showNpk = mMode === "all" || mMode === "npk";

        primaryUnit = showIndexes ? "idx" : "mg/kg";
        let addedIndexCount = 0;

        if (showIndexes && moistSeries.length > 0) {
          const isSim = this.getSeriesProvenanceLabel(moistSeries) === "Simulated";
          addedIndexCount += 1;
          datasets.push({
            label: "Substrate Moisture (idx) [Uncalibrated] Substrate Moisture [Relative Index 0-100]",
            data: sortedTsMs.map((ms) => {
              const m = moistSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
              return m ? m.val : null;
            }),
            borderColor: tokens.amber,
            backgroundColor: "transparent",
            borderWidth: 1.5,
            borderDash: isSim ? [4, 4] : [],
            tension: 0.2,
            pointRadius: 0,
            pointHoverRadius: 4,
            pointBackgroundColor: tokens.amber,
            spanGaps: false,
            yAxisID: "yPrimary",
          });
        }
        if (showIndexes && aqiSeries.length > 0) {
          const isSim = this.getSeriesProvenanceLabel(aqiSeries) === "Simulated";
          addedIndexCount += 1;
          // Label format: Air Quality [Raw MQ-135 Index]
          datasets.push({
            label: "Air Quality MQ-135 (idx) [Uncalibrated] Air Quality [Raw MQ-135 Index]",
            data: sortedTsMs.map((ms) => {
              const m = aqiSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
              if (!m || m.val === null || m.val === undefined) return null;
              return Math.round(Math.max(0, Math.min(500, ((Number(m.val) - 120) / 600) * 100)) * 10) / 10;
            }),
            borderColor: tokens.purple,
            backgroundColor: "transparent",
            borderWidth: 1.5,
            borderDash: isSim ? [4, 4] : [],
            tension: 0.2,
            pointRadius: 0,
            pointHoverRadius: 4,
            pointBackgroundColor: tokens.purple,
            spanGaps: false,
            yAxisID: "yPrimary",
          });
        }

        if (showNpk) {
          const npkDefs = [
            { series: nSeries, label: "Nitrogen (N) (mg/kg)", color: tokens.accent },
            { series: pSeries, label: "Phosphorus (P) (mg/kg)", color: tokens.blue },
            { series: kSeries, label: "Potassium (K) (mg/kg)", color: tokens.red || "#ef4444" },
          ];
          const npkAxis = addedIndexCount > 0 ? "ySecondary" : "yPrimary";
          npkDefs.forEach((cfg) => {
            if (!cfg.series.length) return;
            if (npkAxis === "ySecondary") {
              hasSecondaryAxis = true;
              secondaryUnit = "mg/kg";
            } else {
              primaryUnit = "mg/kg";
            }
            const isSim = this.getSeriesProvenanceLabel(cfg.series) === "Simulated";
            datasets.push({
              label: cfg.label,
              data: sortedTsMs.map((ms) => {
                const m = cfg.series.find((p) => Math.abs(p.tsMs - ms) < 1500);
                return m ? m.val : null;
              }),
              borderColor: cfg.color,
              backgroundColor: "transparent",
              borderWidth: 1.5,
              borderDash: isSim ? [4, 4] : [],
              tension: 0.2,
              pointRadius: 0,
              pointHoverRadius: 4,
              pointBackgroundColor: cfg.color,
              spanGaps: false,
              yAxisID: npkAxis,
            });
          });
        }
      } else {
        // Temperature & Humidity chart
        if (tempSeries.length > 0) {
          const isSim = this.getSeriesProvenanceLabel(tempSeries) === "Simulated";
          datasets.push({
            label: "Room Temperature (°C)",
            data: sortedTsMs.map((ms) => {
              const m = tempSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
              return m ? m.val : null;
            }),
            borderColor: tokens.accent,
            backgroundColor: "transparent",
            borderWidth: 1.5,
            borderDash: isSim ? [4, 4] : [],
            tension: 0.2,
            pointRadius: 0,
            pointHoverRadius: 4,
            pointBackgroundColor: tokens.accent,
            spanGaps: false,
            yAxisID: "yPrimary",
          });
        }
        if (rhSeries.length > 0) {
          hasSecondaryAxis = tempSeries.length > 0;
          if (!tempSeries.length) primaryUnit = "%";
          const isSim = this.getSeriesProvenanceLabel(rhSeries) === "Simulated";
          datasets.push({
            label: "Relative Humidity (%)",
            data: sortedTsMs.map((ms) => {
              const m = rhSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
              return m ? m.val : null;
            }),
            borderColor: tokens.blue,
            backgroundColor: "transparent",
            borderWidth: 1.5,
            borderDash: isSim ? [4, 4] : [],
            tension: 0.2,
            pointRadius: 0,
            pointHoverRadius: 4,
            pointBackgroundColor: tokens.blue,
            spanGaps: false,
            yAxisID: hasSecondaryAxis ? "ySecondary" : "yPrimary",
          });
        }
      }
    }

    if (datasets.length === 0) {
      if (emptyEl) emptyEl.style.display = "flex";
      this.destroy(canvasId);
      return;
    }

    if (sortedTsMs.length === 1) {
      datasets.forEach((ds) => {
        ds.pointRadius = 4;
      });
    }

    const chartConfig = {
      type: "line",
      data: {
        labels: xLabels,
        datasets: datasets,
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 250 },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: {
            position: "top",
            align: "end",
            labels: {
              color: tokens.text2,
              font: { family: "Inter", size: 11, weight: "500" },
              boxWidth: 12,
              boxHeight: 12,
              usePointStyle: false,
            },
          },
          tooltip: {
            backgroundColor: tokens.surface,
            titleColor: tokens.text,
            bodyColor: tokens.text2,
            borderColor: tokens.border,
            borderWidth: 1,
            padding: 10,
            boxPadding: 4,
            displayColors: true,
            callbacks: {
              label: (context) => {
                const label = context.dataset.label || "";
                const val = context.parsed.y;
                return `${label}: ${val !== null ? val : "—"}`;
              },
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: {
              color: tokens.text3,
              font: { family: "Inter", size: 11 },
              maxTicksLimit: 8,
            },
          },
          yPrimary: {
            type: "linear",
            position: "left",
            grid: { color: tokens.border, drawBorder: false },
            ticks: {
              color: tokens.text3,
              font: { family: "Inter", size: 11 },
              callback: (val) => `${val} ${primaryUnit}`,
            },
          },
        },
      },
    };

    if (hasSecondaryAxis) {
      chartConfig.options.scales.ySecondary = {
        type: "linear",
        position: "right",
        grid: { drawOnChartArea: false },
        ticks: {
          color: tokens.text3,
          font: { family: "Inter", size: 11 },
          callback: (val) => `${val} ${secondaryUnit}`,
        },
      };
    }

    this.destroy(canvasId);
    const ctx = canvas.getContext("2d");
    this.instances[canvasId] = new Chart(ctx, chartConfig);
  }

  /**
   * Render compact Domain-wise Parameter Availability Chart (Hardware/Proxy vs Prototype vs Unavailable)
   */
  renderDomainAvailabilityChart(canvasId, domains = [], emptyContainerId = "availChartEmptyState") {
    this.lastRenderOptions[canvasId] = { isDomainAvailability: true, domains, emptyContainerId };
    const canvas = document.getElementById(canvasId);
    if (!canvas || typeof Chart === "undefined") return;

    const emptyEl = emptyContainerId ? document.getElementById(emptyContainerId) : null;
    if (!domains || domains.length === 0) {
      if (emptyEl) emptyEl.style.display = "flex";
      this.destroy(canvasId);
      return;
    }
    if (emptyEl) emptyEl.style.display = "none";

    const tokens = this.getThemeTokens();
    const labels = domains.map((d) => d.label);
    const hwData = domains.map((d) => d.hwCount || 0);
    const simData = domains.map((d) => d.simCount || 0);
    const unavailData = domains.map((d) => d.unavailCount || 0);

    this.destroy(canvasId);
    const ctx = canvas.getContext("2d");
    this.instances[canvasId] = new Chart(ctx, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Hardware / Proxy",
            data: hwData,
            backgroundColor: "rgba(4, 120, 87, 0.85)",
            borderRadius: 3,
            maxBarThickness: 32,
          },
          {
            label: "Prototype Data",
            data: simData,
            backgroundColor: "rgba(59, 130, 246, 0.72)",
            borderRadius: 3,
            maxBarThickness: 32,
          },
          {
            label: "Unavailable",
            data: unavailData,
            backgroundColor: "rgba(180, 83, 9, 0.55)",
            borderRadius: 3,
            maxBarThickness: 32,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 200 },
        plugins: {
          legend: {
            position: "top",
            align: "end",
            labels: {
              color: tokens.text2,
              font: { family: "Inter", size: 11, weight: "500" },
              boxWidth: 10,
              boxHeight: 10,
            },
          },
          tooltip: {
            backgroundColor: tokens.surface,
            titleColor: tokens.text,
            bodyColor: tokens.text2,
            borderColor: tokens.border,
            borderWidth: 1,
            padding: 10,
          },
        },
        scales: {
          x: {
            stacked: true,
            grid: { display: false },
            ticks: { color: tokens.text2, font: { family: "Inter", size: 12, weight: "500" } },
          },
          y: {
            stacked: true,
            beginAtZero: true,
            suggestedMax: 6,
            grid: { color: tokens.border, drawBorder: false },
            ticks: {
              stepSize: 1,
              precision: 0,
              color: tokens.text3,
              font: { family: "Inter", size: 11 },
            },
          },
        },
      },
    });
  }
}

// Global Singleton
window.FarmCharts = new FarmChartsManager();
