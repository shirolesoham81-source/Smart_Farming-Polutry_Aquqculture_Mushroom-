/**
 * ==============================================================================
 * FarmCharts - Chart.js Timeseries Visualizer for Agricultural Microclimates
 * ==============================================================================
 * Renders parameter-centric timeseries charts with:
 * - Proper Chart.js lifecycle management (destroy before recreation)
 * - Explicit physical units on Y-axis and hover tooltips
 * - Distinct visual styling for Hardware vs Simulated vs Imported telemetry
 * - Empty state rendering when telemetry history is awaiting data
 * - Client-side in-memory buffering for streaming telemetry observations
 */

class FarmChartsManager {
  constructor() {
    this.instances = {};
    // In-memory buffer: speciesId -> { parameter_id: [ { t, val, unit, source, is_sim } ] }
    this.buffer = {};
    this.maxBufferSize = 30;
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
    if (hasSim) return "Simulation";
    const isImport = series.some((p) => (p.source || "").toLowerCase() === "dataset_import");
    if (isImport) return "Dataset Import";
    return "Recorded";
  }

  /**
   * Reset buffer for a given species
   */
  clearSpeciesBuffer(speciesId) {
    if (speciesId && this.buffer[speciesId]) {
      delete this.buffer[speciesId];
    }
  }

  /**
   * Append a telemetry reading to the in-memory streaming buffer
   */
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
    const timestamp = item.recorded_at ? new Date(item.recorded_at) : new Date();

    // Check if this exact timestamp already exists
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

  /**
   * Safely destroy an existing Chart instance
   */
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
   * Render or update a multi-metric or single-metric timeseries chart
   */
  renderTimeSeries(canvasId, options = {}) {
    const {
      speciesId,
      primaryParam,
      secondaryParam = null,
      primaryLabel = null,
      secondaryLabel = null,
      thresholds = [],
      emptyContainerId = null,
    } = options;

    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    if (typeof Chart === "undefined") {
      console.warn("Chart.js is not loaded. Skipping chart render.");
      return;
    }

    const speciesData = this.buffer[speciesId] || {};
    const primarySeries = speciesData[primaryParam] || [];
    const secondarySeries = secondaryParam ? speciesData[secondaryParam] || [] : [];

    const hasData = primarySeries.length > 0 || secondarySeries.length > 0;

    // Handle empty state display
    if (emptyContainerId) {
      const emptyEl = document.getElementById(emptyContainerId);
      if (emptyEl) {
        emptyEl.style.display = hasData ? "none" : "flex";
      }
    }

    if (!hasData) {
      this.destroy(canvasId);
      return;
    }

    // Prepare unified labels (timestamps)
    const allTimestamps = [
      ...primarySeries.map((d) => d.t),
      ...secondarySeries.map((d) => d.t),
    ].sort((a, b) => a.getTime() - b.getTime());

    // Deduplicate timestamps for X axis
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

    // Build Primary Dataset
    const primaryUnit = primarySeries[0]?.unit || "";
    const primarySourceName = this.getSeriesProvenanceLabel(primarySeries);
    const isPrimarySim = primarySourceName === "Simulation";

    const datasets = [
      {
        label: `${primaryLabel || primaryParam} (${primaryUnit}) [${primarySourceName}]`,
        data: uniqueTimestamps.map((t) => {
          const match = primarySeries.find((p) => Math.abs(p.t.getTime() - t.getTime()) < 1000);
          return match ? match.val : null;
        }),
        borderColor: isPrimarySim ? "#60a5fa" : "#3b82f6",
        backgroundColor: isPrimarySim ? "rgba(96, 165, 250, 0.12)" : "rgba(59, 130, 246, 0.12)",
        borderWidth: 2,
        borderDash: isPrimarySim ? [4, 4] : [],
        tension: 0.35,
        pointRadius: 3,
        pointHoverRadius: 6,
        pointBackgroundColor: isPrimarySim ? "#60a5fa" : "#3b82f6",
        yAxisID: "yPrimary",
        fill: true,
      },
    ];

    // Build Secondary Dataset if configured
    let hasSecondaryAxis = false;
    if (secondaryParam && secondarySeries.length > 0) {
      hasSecondaryAxis = true;
      const secondaryUnit = secondarySeries[0]?.unit || "";
      const secSourceName = this.getSeriesProvenanceLabel(secondarySeries);
      const isSecSim = secSourceName === "Simulation";

      datasets.push({
        label: `${secondaryLabel || secondaryParam} (${secondaryUnit}) [${secSourceName}]`,
        data: uniqueTimestamps.map((t) => {
          const match = secondarySeries.find((p) => Math.abs(p.t.getTime() - t.getTime()) < 1000);
          return match ? match.val : null;
        }),
        borderColor: "#fbbf24",
        backgroundColor: "rgba(251, 191, 36, 0.08)",
        borderWidth: 2,
        borderDash: isSecSim ? [4, 4] : [],
        tension: 0.35,
        pointRadius: 3,
        pointHoverRadius: 6,
        pointBackgroundColor: "#fbbf24",
        yAxisID: "ySecondary",
        fill: false,
      });
    }

    // Chart Configuration
    const chartConfig = {
      type: "line",
      data: {
        labels: xLabels,
        datasets: datasets,
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: {
          duration: 350,
        },
        interaction: {
          mode: "index",
          intersect: false,
        },
        plugins: {
          legend: {
            position: "top",
            labels: {
              color: "#a9bcd3",
              font: { family: "system-ui", size: 11, weight: "600" },
              boxWidth: 14,
              boxHeight: 14,
              usePointStyle: false,
            },
          },
          tooltip: {
            backgroundColor: "#0b1f3a",
            titleColor: "#f1f5f9",
            bodyColor: "#a9bcd3",
            borderColor: "#27415f",
            borderWidth: 1,
            padding: 10,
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
            grid: { color: "rgba(96, 165, 250, 0.08)" },
            ticks: {
              color: "#a9bcd3",
              font: { size: 10 },
              maxTicksLimit: 8,
            },
          },
          yPrimary: {
            type: "linear",
            position: "left",
            grid: { color: "rgba(96, 165, 250, 0.08)" },
            ticks: {
              color: "#a9bcd3",
              font: { size: 10 },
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
          color: "#f59e0b",
          font: { size: 10 },
          callback: (val) => `${val} ${secondarySeries[0]?.unit || ""}`,
        },
      };
    }

    // Reuse or recreate chart
    this.destroy(canvasId);
    const ctx = canvas.getContext("2d");
    this.instances[canvasId] = new Chart(ctx, chartConfig);
  }

  /**
   * Render historical timeseries retrieved from persistent API storage
   * GET /api/v1/telemetry/history
   */
  renderHistoricalTimeseries(canvasId, options = {}) {
    const {
      domain = "aquaculture",
      speciesId = "rohu",
      readings = [],
      rangeKey = "24h",
      emptyContainerId = "chartEmptyState",
      emptyMessage = null,
    } = options;

    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    if (typeof Chart === "undefined") {
      console.warn("Chart.js is not loaded. Skipping historical chart render.");
      return;
    }

    const emptyEl = emptyContainerId ? document.getElementById(emptyContainerId) : null;

    if (!readings || readings.length === 0) {
      if (emptyEl) {
        emptyEl.style.display = "flex";
        const p = emptyEl.querySelector("p");
        if (p) {
          p.innerHTML = emptyMessage || `No historical telemetry recorded for <b>${speciesId.replace(/_/g, " ")}</b> within the selected time window (<b>${rangeKey.toUpperCase()}</b>).<br>Click "Simulate Sensor" above to generate test observations.`;
        }
      }
      this.destroy(canvasId);
      return;
    }

    if (emptyEl) {
      emptyEl.style.display = "none";
    }

    // Organize records by parameter and collect unique chronological timestamps
    const paramSeriesMap = {};
    const timestampSet = new Set();
    const tsMetaMap = {}; // ts_ms -> { is_simulated, source_type }

    readings.forEach((r) => {
      const pid = r.parameter_id;
      if (!paramSeriesMap[pid]) {
        paramSeriesMap[pid] = [];
      }
      const d = new Date(r.recorded_at);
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

      if (!tsMetaMap[tsMs]) {
        tsMetaMap[tsMs] = { is_sim: r.is_simulated, source: r.source_type };
      }
    });

    const sortedTsMs = Array.from(timestampSet).sort((a, b) => a - b);
    if (sortedTsMs.length === 0) {
      if (emptyEl) emptyEl.style.display = "flex";
      this.destroy(canvasId);
      return;
    }

    // Format X axis labels based on selected range
    const isMultiDay = rangeKey === "7d" || rangeKey === "30d";
    const xLabels = sortedTsMs.map((ms) => {
      const d = new Date(ms);
      if (isMultiDay) {
        return d.toLocaleDateString([], { month: "short", day: "numeric" }) + " " +
               d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      }
      return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: rangeKey === "1h" ? "2-digit" : undefined });
    });

    // Configure Domain-Specific Series & Axis Units
    const datasets = [];
    let primaryUnit = "°C";
    let secondaryUnit = "%";
    let hasSecondaryAxis = false;

    if (domain === "aquaculture") {
      primaryUnit = "°C";
      secondaryUnit = "mg/L";

      // Water Temperature
      const tempSeries = paramSeriesMap["water_temperature"] || [];
      const doSeries = paramSeriesMap["dissolved_oxygen"] || [];
      const hasTemp = tempSeries.length > 0;

      if (hasTemp) {
        const tempProv = this.getSeriesProvenanceLabel(tempSeries);
        const isSim = tempProv === "Simulation";
        datasets.push({
          label: `Water Temperature (°C) [${tempProv}]`,
          data: sortedTsMs.map((ms) => {
            const m = tempSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: isSim ? "#38bdf8" : "#0284c7",
          backgroundColor: isSim ? "rgba(56, 189, 248, 0.08)" : "rgba(2, 132, 199, 0.08)",
          borderWidth: 2,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.3,
          pointRadius: sortedTsMs.length > 60 ? 1 : 3,
          pointHoverRadius: 6,
          yAxisID: "yPrimary",
          fill: true,
        });
      }

      // Dissolved Oxygen (if available in historical data)
      if (doSeries.length > 0) {
        const useSec = hasTemp;
        if (!hasTemp) primaryUnit = "mg/L";
        hasSecondaryAxis = useSec;
        const doProv = this.getSeriesProvenanceLabel(doSeries);
        const isSim = doProv === "Simulation";
        datasets.push({
          label: `Dissolved Oxygen (mg/L) [${doProv}]`,
          data: sortedTsMs.map((ms) => {
            const m = doSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: "#10b981",
          backgroundColor: "rgba(16, 185, 129, 0.05)",
          borderWidth: 2,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.3,
          pointRadius: sortedTsMs.length > 60 ? 1 : 3,
          pointHoverRadius: 6,
          yAxisID: useSec ? "ySecondary" : "yPrimary",
          fill: false,
        });
      }
    } else if (domain === "poultry") {
      primaryUnit = "°C";
      secondaryUnit = "%";

      const tempSeries = paramSeriesMap["indoor_temperature"] || [];
      const rhSeries = paramSeriesMap["relative_humidity"] || [];
      const hasTemp = tempSeries.length > 0;

      // Air Temperature
      if (hasTemp) {
        const tempProv = this.getSeriesProvenanceLabel(tempSeries);
        const isSim = tempProv === "Simulation";
        datasets.push({
          label: `Shed Temperature (°C) [${tempProv}]`,
          data: sortedTsMs.map((ms) => {
            const m = tempSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: isSim ? "#f87171" : "#ef4444",
          backgroundColor: "rgba(239, 68, 68, 0.08)",
          borderWidth: 2,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.3,
          pointRadius: sortedTsMs.length > 60 ? 1 : 3,
          pointHoverRadius: 6,
          yAxisID: "yPrimary",
          fill: true,
        });
      }

      // Relative Humidity
      if (rhSeries.length > 0) {
        const useSec = hasTemp;
        if (!hasTemp) primaryUnit = "%";
        hasSecondaryAxis = useSec;
        const rhProv = this.getSeriesProvenanceLabel(rhSeries);
        const isSim = rhProv === "Simulation";
        datasets.push({
          label: `Relative Humidity (%) [${rhProv}]`,
          data: sortedTsMs.map((ms) => {
            const m = rhSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: "#06b6d4",
          backgroundColor: "rgba(6, 182, 212, 0.05)",
          borderWidth: 2,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.3,
          pointRadius: sortedTsMs.length > 60 ? 1 : 3,
          pointHoverRadius: 6,
          yAxisID: useSec ? "ySecondary" : "yPrimary",
          fill: false,
        });
      }

      // Calculated Temperature-Humidity Index (THI)
      // Plotted separately using NRC analytical equation: THI = 0.8*T + (RH/100)*(T - 14.4) + 46.4
      if (tempSeries.length > 0 && rhSeries.length > 0) {
        hasSecondaryAxis = true;
        const thiData = sortedTsMs.map((ms) => {
          const tItem = tempSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
          const rhItem = rhSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
          if (tItem && rhItem && tItem.val !== null && rhItem.val !== null) {
            const t = tItem.val;
            const rh = rhItem.val;
            const thi = 0.8 * t + (rh / 100.0) * (t - 14.4) + 46.4;
            return Math.round(thi * 10) / 10;
          }
          return null;
        });

        if (thiData.some((v) => v !== null)) {
          datasets.push({
            label: "Calculated THI [NRC Formula]",
            data: thiData,
            borderColor: "#c084fc",
            borderDash: [6, 4],
            borderWidth: 2,
            pointRadius: sortedTsMs.length > 60 ? 1 : 3,
            pointHoverRadius: 6,
            pointBackgroundColor: "#c084fc",
            yAxisID: "ySecondary",
            fill: false,
          });
        }
      }
    } else if (domain === "mushroom") {
      primaryUnit = "°C";
      secondaryUnit = "%";

      const tempSeries = paramSeriesMap["indoor_temperature"] || [];
      const rhSeries = paramSeriesMap["relative_humidity"] || [];
      const moistSeries = paramSeriesMap["substrate_moisture_index"] || [];
      const aqiSeries = paramSeriesMap["air_quality_index"] || [];
      const hasTemp = tempSeries.length > 0;

      // Adjust secondary axis label if multiple distinct metrics share it
      if (rhSeries.length > 0 && (moistSeries.length > 0 || aqiSeries.length > 0)) {
        secondaryUnit = "% / idx";
      } else if (rhSeries.length === 0 && (moistSeries.length > 0 || aqiSeries.length > 0)) {
        secondaryUnit = "index";
      }

      // Room Temperature
      if (hasTemp) {
        const tempProv = this.getSeriesProvenanceLabel(tempSeries);
        const isSim = tempProv === "Simulation";
        datasets.push({
          label: `Room Temperature (°C) [${tempProv}]`,
          data: sortedTsMs.map((ms) => {
            const m = tempSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: isSim ? "#34d399" : "#10b981",
          backgroundColor: "rgba(16, 185, 129, 0.08)",
          borderWidth: 2,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.3,
          pointRadius: sortedTsMs.length > 60 ? 1 : 3,
          pointHoverRadius: 6,
          yAxisID: "yPrimary",
          fill: true,
        });
      }

      // Relative Humidity
      if (rhSeries.length > 0) {
        const useSec = hasTemp;
        if (!hasTemp) primaryUnit = "%";
        hasSecondaryAxis = hasSecondaryAxis || useSec;
        const rhProv = this.getSeriesProvenanceLabel(rhSeries);
        const isSim = rhProv === "Simulation";
        datasets.push({
          label: `Relative Humidity (%) [${rhProv}]`,
          data: sortedTsMs.map((ms) => {
            const m = rhSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: "#38bdf8",
          backgroundColor: "rgba(56, 189, 248, 0.05)",
          borderWidth: 2,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.3,
          pointRadius: sortedTsMs.length > 60 ? 1 : 3,
          pointHoverRadius: 6,
          yAxisID: useSec ? "ySecondary" : "yPrimary",
          fill: false,
        });
      }

      // Substrate Moisture Index (explicitly labeled as relative 0-100 index)
      if (moistSeries.length > 0) {
        const useSec = hasTemp || rhSeries.length > 0;
        if (!useSec) primaryUnit = "index";
        hasSecondaryAxis = hasSecondaryAxis || useSec;
        const moistProv = this.getSeriesProvenanceLabel(moistSeries);
        const isSim = moistProv === "Simulation";
        datasets.push({
          label: `Substrate Moisture [Relative Index 0-100] [${moistProv}]`,
          data: sortedTsMs.map((ms) => {
            const m = moistSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: "#f59e0b",
          borderDash: isSim ? [5, 4] : [],
          borderWidth: 2,
          pointRadius: sortedTsMs.length > 60 ? 1 : 3,
          pointHoverRadius: 6,
          pointBackgroundColor: "#f59e0b",
          yAxisID: useSec ? "ySecondary" : "yPrimary",
          fill: false,
        });
      }

      // Air Quality Index (MQ-135 raw/uncalibrated analog index)
      if (aqiSeries.length > 0) {
        const useSec = hasTemp || rhSeries.length > 0 || moistSeries.length > 0;
        if (!useSec) primaryUnit = "index";
        hasSecondaryAxis = hasSecondaryAxis || useSec;
        const aqiProv = this.getSeriesProvenanceLabel(aqiSeries);
        const isSim = aqiProv === "Simulation";
        datasets.push({
          label: `Air Quality [Raw MQ-135 Index] [${aqiProv}]`,
          data: sortedTsMs.map((ms) => {
            const m = aqiSeries.find((p) => Math.abs(p.tsMs - ms) < 1500);
            return m ? m.val : null;
          }),
          borderColor: isSim ? "#c084fc" : "#a855f7",
          backgroundColor: isSim ? "rgba(192, 132, 252, 0.05)" : "rgba(168, 85, 247, 0.05)",
          borderWidth: 2,
          borderDash: isSim ? [4, 4] : [],
          tension: 0.3,
          pointRadius: sortedTsMs.length > 60 ? 1 : 3,
          pointHoverRadius: 6,
          pointBackgroundColor: isSim ? "#c084fc" : "#a855f7",
          yAxisID: useSec ? "ySecondary" : "yPrimary",
          fill: false,
        });
      }
    }

    if (datasets.length === 0) {
      if (emptyEl) emptyEl.style.display = "flex";
      this.destroy(canvasId);
      return;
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
        animation: { duration: 300 },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: {
            position: "top",
            labels: {
              color: "#a9bcd3",
              font: { family: "system-ui", size: 11, weight: "600" },
              boxWidth: 14,
              boxHeight: 14,
              usePointStyle: false,
            },
          },
          tooltip: {
            backgroundColor: "#0b1f3a",
            titleColor: "#f1f5f9",
            bodyColor: "#a9bcd3",
            borderColor: "#27415f",
            borderWidth: 1,
            padding: 10,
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
            grid: { color: "rgba(96, 165, 250, 0.08)" },
            ticks: {
              color: "#a9bcd3",
              font: { size: 10 },
              maxTicksLimit: 8,
            },
          },
          yPrimary: {
            type: "linear",
            position: "left",
            grid: { color: "rgba(96, 165, 250, 0.08)" },
            ticks: {
              color: "#a9bcd3",
              font: { size: 10 },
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
          color: "#a9bcd3",
          font: { size: 10 },
          callback: (val) => `${val} ${secondaryUnit}`,
        },
      };
    }

    this.destroy(canvasId);
    const ctx = canvas.getContext("2d");
    this.instances[canvasId] = new Chart(ctx, chartConfig);
  }
}

// Global Singleton
window.FarmCharts = new FarmChartsManager();

