"""
Centralized Prototype Simulation & Hardware Priority Service
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Implements:
1. Centralized Prototype Demonstration Mode with documented starting values.
2. Dynamic bounded drift simulation (smooth random walk with mean-reversion).
3. Hardware-First Data Priority:
   - Valid fresh physical hardware reading takes absolute precedence.
   - If physical reading is absent and Demo Mode is ON, provide simulated reading.
   - If physical reading is absent and Demo Mode is OFF, mark reading as unavailable.
4. Strict scientific provenance: source_type='simulation', is_simulated=True.
"""
import time
import math
import random
from collections import deque
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Tuple

from backend.app.schemas.telemetry import LatestTelemetryItem
from backend.app.repositories.species_repository import (
    DOMAIN_STANDARDIZED_PARAMETERS,
    STATIC_SPECIES_REGISTRY
)

# ------------------------------------------------------------------------------
# MANDATORY PROTOTYPE DEMONSTRATION STARTING BASELINES
# ------------------------------------------------------------------------------
PROTOTYPE_DEMO_BASELINES: Dict[str, Dict[str, Dict[str, Any]]] = {
    "aquaculture": {
        "water_temperature": {"base": 27.5, "unit": "°C", "drift_step": 0.08, "min": 24.0, "max": 31.0},
        "dissolved_oxygen": {"base": 6.2, "unit": "mg/L", "drift_step": 0.05, "min": 4.5, "max": 8.0},
        "ph_level": {"base": 7.4, "unit": "pH", "drift_step": 0.03, "min": 6.8, "max": 8.2},
        "turbidity_ntu": {"base": 18.0, "unit": "NTU", "drift_step": 0.4, "min": 10.0, "max": 32.0},
        "ammonia_mg_l": {"base": 0.15, "unit": "mg/L", "drift_step": 0.005, "min": 0.02, "max": 0.25},
    },
    "poultry": {
        "indoor_temperature": {"base": 28.0, "unit": "°C", "drift_step": 0.10, "min": 22.0, "max": 33.0},
        "relative_humidity": {"base": 65.0, "unit": "%", "drift_step": 0.35, "min": 52.0, "max": 75.0},
        "ammonia_ppm": {"base": 12.0, "unit": "ppm", "drift_step": 0.25, "min": 4.0, "max": 22.0},
        "air_quality_index": {"base": 165.0, "unit": "index", "drift_step": 4.0, "min": 125.0, "max": 310.0},
    },
    "mushroom": {
        "indoor_temperature": {"base": 24.0, "unit": "°C", "drift_step": 0.08, "min": 18.0, "max": 27.0},
        "relative_humidity": {"base": 88.0, "unit": "%", "drift_step": 0.30, "min": 80.0, "max": 96.0},
        "substrate_moisture_index": {"base": 72.0, "unit": "index", "drift_step": 0.30, "min": 60.0, "max": 85.0},
        "air_quality_index": {"base": 165.0, "unit": "index", "drift_step": 4.0, "min": 125.0, "max": 310.0},
        "nitrogen_mg_kg": {"base": 110.0, "unit": "mg/kg", "drift_step": 2.0, "min": 60.0, "max": 180.0},
        "phosphorus_mg_kg": {"base": 55.0, "unit": "mg/kg", "drift_step": 1.2, "min": 30.0, "max": 95.0},
        "potassium_mg_kg": {"base": 140.0, "unit": "mg/kg", "drift_step": 2.5, "min": 80.0, "max": 220.0},
    },
}

# Domain mapping for species
SPECIES_TO_DOMAIN: Dict[str, str] = {
    "tilapia": "aquaculture",
    "rohu": "aquaculture",
    "catla": "aquaculture",
    "common_carp": "aquaculture",
    "broiler_chicken": "poultry",
    "layer_chicken": "poultry",
    "country_chicken_desi": "poultry",
    "turkey": "poultry",
    "oyster_mushroom": "mushroom",
    "button_mushroom": "mushroom",
    "milky_mushroom": "mushroom",
    "shiitake": "mushroom",
}

DEFAULT_FARM_UNITS: Dict[str, int] = {
    "aquaculture": 1,
    "poultry": 2,
    "mushroom": 3,
}


class PrototypeSimulationManager:
    """
    Centralized singleton managing demo mode state, dynamic drift evolution,
    and the hardware-first data priority pipeline.
    """
    def __init__(self):
        # Demo mode is ON by default for prototype evaluation
        self._demo_mode_enabled: bool = True
        # Track continuous dynamic value state: key = (farm_unit_id, species_id, parameter_id)
        self._current_values: Dict[Tuple[int, str, str], float] = {}
        self._last_step_time: float = time.time()
        self._staleness_window_seconds: int = 180
        self._activity_events: deque = deque(maxlen=40)
        self.record_event(
            category="prototype_mode",
            title="Prototype Demonstration Mode Enabled",
            detail="System initialized with Prototype Mode ON for uninstalled probes.",
            severity="info",
        )

    def record_event(
        self,
        category: str,
        title: str,
        detail: str,
        severity: str = "info",
        timestamp: Optional[datetime] = None,
    ) -> None:
        ts = timestamp or datetime.now(timezone.utc)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        self._activity_events.appendleft({
            "category": category,
            "title": title,
            "detail": detail,
            "severity": severity,
            "timestamp": ts.isoformat(),
        })

    def get_recent_events(self, limit: int = 10) -> List[Dict[str, Any]]:
        return list(self._activity_events)[:limit]

    def is_demo_mode(self) -> bool:
        return self._demo_mode_enabled

    def set_demo_mode(self, enabled: bool) -> bool:
        next_val = bool(enabled)
        if next_val != self._demo_mode_enabled:
            self._demo_mode_enabled = next_val
            self.record_event(
                category="prototype_mode",
                title=f"Prototype Mode {'Enabled' if next_val else 'Disabled'}",
                detail=(
                    "Uninstalled physical probes are populated via bounded dynamic simulation."
                    if next_val
                    else "Strict hardware-only mode active; uninstalled probes show Unavailable."
                ),
                severity="info" if next_val else "warning",
            )
        else:
            self._demo_mode_enabled = next_val
        return self._demo_mode_enabled

    def get_domain_for_species(self, species_id: Optional[str]) -> Optional[str]:
        if not species_id:
            return None
        clean = species_id.strip().lower()
        if clean in SPECIES_TO_DOMAIN:
            return SPECIES_TO_DOMAIN[clean]
        static_info = STATIC_SPECIES_REGISTRY.get(clean)
        if static_info and "domain_code" in static_info:
            return static_info["domain_code"]
        return None

    def get_current_simulated_value(
        self, farm_unit_id: int, species_id: str, parameter_id: str, domain_code: str
    ) -> float:
        """
        Advances the dynamic simulation value by a small, gradual drift step
        with mean-reverting behavior towards the configured starting baseline.
        """
        domain_baseline = PROTOTYPE_DEMO_BASELINES.get(domain_code, {})
        param_cfg = domain_baseline.get(parameter_id)
        if not param_cfg:
            return 0.0

        key = (farm_unit_id, species_id, parameter_id)
        base = param_cfg["base"]
        drift_step = param_cfg["drift_step"]
        val_min = param_cfg["min"]
        val_max = param_cfg["max"]

        if key not in self._current_values:
            # Initialize with small initial jitter around base
            initial_val = base + (random.random() - 0.5) * drift_step * 2.0
            self._current_values[key] = round(max(val_min, min(val_max, initial_val)), 4)

        current = self._current_values[key]
        # Mean reversion pull: 10% pull towards base
        mean_reversion = (base - current) * 0.10
        # Stochastic random step
        step = (random.random() - 0.5) * 2.0 * drift_step + mean_reversion
        new_val = current + step

        # Clamp within physiological simulation boundaries
        clamped_val = max(val_min, min(val_max, new_val))
        
        # Proper precision rounding based on magnitude
        if abs(clamped_val) < 1.0:
            rounded = round(clamped_val, 4)
        elif abs(clamped_val) < 20.0:
            rounded = round(clamped_val, 2)
        elif abs(clamped_val) < 100.0:
            rounded = round(clamped_val, 1)
        else:
            rounded = round(clamped_val, 0)

        self._current_values[key] = rounded
        return rounded

    def get_demonstration_readings(
        self, farm_unit_id: int, species_id: str, domain_code: Optional[str] = None
    ) -> List[LatestTelemetryItem]:
        """
        Generates the complete set of standardized prototype demonstration readings
        for the given species and domain.
        """
        if not domain_code:
            domain_code = self.get_domain_for_species(species_id) or "aquaculture"

        standard_params = DOMAIN_STANDARDIZED_PARAMETERS.get(domain_code, [])
        domain_baseline = PROTOTYPE_DEMO_BASELINES.get(domain_code, {})
        now = datetime.now(timezone.utc)

        items: List[LatestTelemetryItem] = []
        for pid in standard_params:
            cfg = domain_baseline.get(pid, {"unit": "", "base": 0.0})
            val = self.get_current_simulated_value(farm_unit_id, species_id, pid, domain_code)
            items.append(
                LatestTelemetryItem(
                    farm_unit_id=farm_unit_id,
                    species_id=species_id,
                    parameter_id=pid,
                    numeric_value=val,
                    unit=cfg["unit"],
                    recorded_at=now,
                    source_type="simulation",
                    is_simulated=True,
                    data_quality="good",
                )
            )
        return items

    def apply_hardware_first_priority(
        self,
        raw_readings: List[LatestTelemetryItem],
        farm_unit_id: Optional[int] = None,
        species_id: Optional[str] = None,
        ambient_proxy_temp: Optional[LatestTelemetryItem] = None,
    ) -> List[LatestTelemetryItem]:
        """
        Enforces the mandatory hardware-first priority contract:
        1. Valid physical hardware reading (< staleness window, !is_simulated) takes PRIORITY.
        1b. For Aquaculture water_temperature when DS18B20 is unavailable and Demo Mode is ON:
            if a fresh physical DHT11 reading exists, serve it explicitly as Ambient Temperature Proxy.
        2. If physical reading is absent/stale and Demo Mode is ON: fill with simulated reading.
        3. If physical reading is absent/stale and Demo Mode is OFF: parameter displays as unavailable.
        """
        domain_code = self.get_domain_for_species(species_id)
        if not domain_code and farm_unit_id:
            for d, uid in DEFAULT_FARM_UNITS.items():
                if uid == farm_unit_id:
                    domain_code = d
                    break
        if not domain_code:
            domain_code = "aquaculture"

        effective_farm_unit_id = farm_unit_id or DEFAULT_FARM_UNITS.get(domain_code, 1)
        effective_species_id = (species_id or ("rohu" if domain_code == "aquaculture" else "broiler_chicken" if domain_code == "poultry" else "oyster_mushroom")).strip().lower()

        standard_params = DOMAIN_STANDARDIZED_PARAMETERS.get(domain_code, [])
        domain_baseline = PROTOTYPE_DEMO_BASELINES.get(domain_code, {})

        # Map available raw readings
        raw_map: Dict[str, LatestTelemetryItem] = {
            r.parameter_id: r for r in raw_readings if r.numeric_value is not None
        }

        now = datetime.now(timezone.utc)
        final_readings: List[LatestTelemetryItem] = []

        for param_id in standard_params:
            cfg = domain_baseline.get(param_id, {"unit": "", "base": 0.0})
            raw_item = raw_map.get(param_id)

            # Check if raw item is a fresh hardware reading
            is_valid_fresh_hardware = False
            if raw_item and not raw_item.is_simulated and (raw_item.source_type or "").lower() == "hardware":
                # Check age
                rec_dt = raw_item.recorded_at
                if rec_dt.tzinfo is None:
                    rec_dt = rec_dt.replace(tzinfo=timezone.utc)
                age_sec = (now - rec_dt).total_seconds()
                if age_sec <= self._staleness_window_seconds:
                    is_valid_fresh_hardware = True

            # Tier 1: Fresh hardware reading always wins
            if is_valid_fresh_hardware:
                raw_item.is_stale = False
                raw_item.connection_status = "STREAMING"
                raw_item.farm_unit_id = effective_farm_unit_id
                raw_item.species_id = effective_species_id
                final_readings.append(raw_item)
                continue

            # Tier 1b: Aquaculture water_temperature Ambient Temperature Proxy from live DHT11
            if (
                domain_code == "aquaculture"
                and param_id == "water_temperature"
                and self._demo_mode_enabled
                and ambient_proxy_temp is not None
                and not ambient_proxy_temp.is_simulated
                and (ambient_proxy_temp.source_type or "").lower() == "hardware"
                and ambient_proxy_temp.numeric_value is not None
            ):
                proxy_dt = ambient_proxy_temp.recorded_at
                if proxy_dt.tzinfo is None:
                    proxy_dt = proxy_dt.replace(tzinfo=timezone.utc)
                if (now - proxy_dt).total_seconds() <= self._staleness_window_seconds:
                    final_readings.append(
                        LatestTelemetryItem(
                            farm_unit_id=effective_farm_unit_id,
                            species_id=effective_species_id,
                            parameter_id="water_temperature",
                            numeric_value=float(ambient_proxy_temp.numeric_value),
                            unit="°C",
                            recorded_at=ambient_proxy_temp.recorded_at,
                            source_type="ambient_proxy",
                            is_simulated=False,
                            data_quality="good",
                            is_stale=False,
                            is_unavailable=False,
                            is_proxy=True,
                            proxy_label="Ambient Temperature Proxy",
                            sensor_note="DS18B20 (GPIO 18) Not Connected · Using live DHT11 (GPIO 4) as Ambient Temperature Proxy",
                            connection_status="AMBIENT_PROXY",
                        )
                    )
                    continue

            # Tier 2: Physical reading missing/stale AND Demo Mode is ON -> use dynamic simulated reading
            if self._demo_mode_enabled:
                sim_val = self.get_current_simulated_value(
                    effective_farm_unit_id, effective_species_id, param_id, domain_code
                )
                final_readings.append(
                    LatestTelemetryItem(
                        farm_unit_id=effective_farm_unit_id,
                        species_id=effective_species_id,
                        parameter_id=param_id,
                        numeric_value=sim_val,
                        unit=cfg["unit"],
                        recorded_at=now,
                        source_type="simulation",
                        is_simulated=True,
                        data_quality="good",
                        is_stale=False,
                        is_unavailable=False,
                        connection_status="SIMULATED",
                    )
                )
                continue

            # Tier 3: Physical reading missing/stale AND Demo Mode is OFF -> parameter is Unavailable
            # In Demo Mode OFF, we either keep existing raw hardware readings (marked as stale/historical)
            # or return an explicit Unavailable item (never fabricate 0.0 or simulated values)
            if raw_item and not raw_item.is_simulated and (raw_item.source_type or "").lower() == "hardware":
                # Stale hardware reading retained as historical
                raw_item.is_stale = True
                raw_item.connection_status = "STALE"
                final_readings.append(raw_item)
            else:
                # Sensor not present physically - return explicit unavailable placeholder
                conn_st = "NOT CONNECTED" if param_id == "water_temperature" else "UNAVAILABLE"
                final_readings.append(
                    LatestTelemetryItem(
                        farm_unit_id=effective_farm_unit_id,
                        species_id=effective_species_id,
                        parameter_id=param_id,
                        numeric_value=None,
                        unit=cfg.get("unit", ""),
                        recorded_at=now,
                        source_type="unconnected" if conn_st == "NOT CONNECTED" else "none",
                        is_simulated=False,
                        data_quality="error",
                        is_stale=True,
                        is_unavailable=True,
                        connection_status=conn_st,
                    )
                )

        # Preserve any additional telemetry parameter ingested for this asset/species
        # (omit stale/old simulated extras when Demo Mode is OFF, and strip removed legacy Mushroom keys)
        for pid, r in raw_map.items():
            if domain_code == "mushroom" and pid in ("co2_ppm", "substrate_temperature"):
                continue
            if pid not in standard_params and r not in final_readings:
                if not self._demo_mode_enabled and (r.is_simulated or (r.source_type or "").lower() == "simulation"):
                    continue
                final_readings.append(r)

        # Enrich air_quality_index telemetry with derived MQ-135 Prototype AQI metadata
        from backend.app.services.telemetry_service import compute_mq135_aqi_metrics
        for item in final_readings:
            if item.parameter_id == "air_quality_index":
                if item.numeric_value is not None and not item.is_unavailable:
                    aqi_meta = compute_mq135_aqi_metrics(item.numeric_value)
                    item.raw_adc = aqi_meta["raw_adc"]
                    item.derived_index = aqi_meta["derived_index"]
                    item.aqi_category = aqi_meta["aqi_category"]
                    item.aqi_label = aqi_meta["aqi_label"]
                    item.calibration_note = aqi_meta["calibration_note"]
                else:
                    item.aqi_category = "Unavailable"
                    item.aqi_label = "MQ-135 Air Quality Index (Prototype)"

        return final_readings


# Singleton instance accessible across backend services
prototype_simulation_service = PrototypeSimulationManager()
