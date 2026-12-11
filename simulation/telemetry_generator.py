"""
Multi-Species Sensor Telemetry Generator
Generates realistic, physically bounded synthetic sensor readings for all 12 registered species.

Integrates with Phase 1 parameter and species catalogues.
STRICT ETHICAL & SCIENTIFIC BOUNDARIES:
- Every record is explicitly marked: is_simulated = True, source_type = 'simulation'.
- Never claims synthetic records are genuine empirical observations.
- Uses documented reference ranges from docs/species_catalogue.md.
- Does not fabricate disease labels or claims of predictive accuracy.
- Can optionally stream readings directly to the FastAPI /api/v1/telemetry endpoint.
"""
import sys
import os
import time
import math
import random
import json
import argparse
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

try:
    import requests
except ImportError:
    requests = None

# Base biological profiles compiled from Phase 1 catalogues and reference standards
SPECIES_SIMULATION_PROFILES: Dict[str, Dict[str, Any]] = {
    # --------------------------------------------------------------------------
    # AQUACULTURE
    # --------------------------------------------------------------------------
    "tilapia": {
        "domain": "aquaculture",
        "domain_id": 1,
        "default_farm_unit_id": 1,
        "provenance_category": "calibrated_distribution_from_colombia_tilapia_2024",
        "parameters": {
            "water_temperature": {"base": 27.5, "noise_std": 0.4, "unit": "°C", "min": 22.0, "max": 33.0},
            "dissolved_oxygen": {"base": 5.8, "noise_std": 0.5, "unit": "mg/L", "min": 2.0, "max": 9.5},
            "ph_level": {"base": 7.4, "noise_std": 0.15, "unit": "pH", "min": 6.2, "max": 8.6},
            "turbidity_ntu": {"base": 14.5, "noise_std": 2.0, "unit": "NTU", "min": 3.0, "max": 45.0},
            "ammonia_mg_l": {"base": 0.025, "noise_std": 0.005, "unit": "mg/L", "min": 0.005, "max": 0.15},
        },
    },
    "rohu": {
        "domain": "aquaculture",
        "domain_id": 1,
        "default_farm_unit_id": 1,
        "provenance_category": "calibrated_distribution_from_fwi_farm_data_india",
        "parameters": {
            "water_temperature": {"base": 28.2, "noise_std": 0.5, "unit": "°C", "min": 20.0, "max": 34.0},
            "dissolved_oxygen": {"base": 6.2, "noise_std": 0.7, "unit": "mg/L", "min": 2.2, "max": 10.5},
            "ph_level": {"base": 7.8, "noise_std": 0.2, "unit": "pH", "min": 6.5, "max": 8.8},
            "turbidity_ntu": {"base": 18.0, "noise_std": 2.5, "unit": "NTU", "min": 5.0, "max": 45.0},
            "ammonia_mg_l": {"base": 0.018, "noise_std": 0.004, "unit": "mg/L", "min": 0.005, "max": 0.08},
        },
    },
    "catla": {
        "domain": "aquaculture",
        "domain_id": 1,
        "default_farm_unit_id": 1,
        "provenance_category": "calibrated_distribution_from_fwi_farm_data_india",
        "parameters": {
            "water_temperature": {"base": 28.5, "noise_std": 0.5, "unit": "°C", "min": 21.0, "max": 34.0},
            "dissolved_oxygen": {"base": 6.5, "noise_std": 0.6, "unit": "mg/L", "min": 3.0, "max": 11.0},
            "ph_level": {"base": 7.9, "noise_std": 0.2, "unit": "pH", "min": 6.8, "max": 8.9},
            "turbidity_ntu": {"base": 16.0, "noise_std": 2.0, "unit": "NTU", "min": 4.0, "max": 40.0},
            "ammonia_mg_l": {"base": 0.015, "noise_std": 0.003, "unit": "mg/L", "min": 0.004, "max": 0.08},
        },
    },
    "common_carp": {
        "domain": "aquaculture",
        "domain_id": 1,
        "default_farm_unit_id": 1,
        "provenance_category": "demonstration_profile_based_on_zenodo_multisensor_2153",
        "parameters": {
            "water_temperature": {"base": 23.5, "noise_std": 0.6, "unit": "°C", "min": 16.0, "max": 30.0},
            "dissolved_oxygen": {"base": 5.4, "noise_std": 0.6, "unit": "mg/L", "min": 2.0, "max": 9.0},
            "ph_level": {"base": 7.3, "noise_std": 0.2, "unit": "pH", "min": 6.2, "max": 8.4},
            "turbidity_ntu": {"base": 24.0, "noise_std": 4.0, "unit": "NTU", "min": 5.0, "max": 65.0},
            "ammonia_mg_l": {"base": 0.030, "noise_std": 0.006, "unit": "mg/L", "min": 0.005, "max": 0.12},
        },
    },

    # --------------------------------------------------------------------------
    # POULTRY
    # --------------------------------------------------------------------------
    "broiler_chicken": {
        "domain": "poultry",
        "domain_id": 2,
        "default_farm_unit_id": 2,
        "provenance_category": "calibrated_distribution_from_mendeley_broiler_m9nsjhtsph",
        "parameters": {
            "indoor_temperature": {"base": 22.5, "noise_std": 0.6, "unit": "°C", "min": 16.0, "max": 32.0},
            "relative_humidity": {"base": 62.0, "noise_std": 2.5, "unit": "%", "min": 40.0, "max": 82.0},
            "ammonia_ppm": {"base": 8.5, "noise_std": 1.2, "unit": "ppm", "min": 1.0, "max": 24.0},
        },
    },
    "layer_chicken": {
        "domain": "poultry",
        "domain_id": 2,
        "default_farm_unit_id": 2,
        "provenance_category": "calibrated_distribution_from_layer_egg_production_dataset",
        "parameters": {
            "indoor_temperature": {"base": 21.0, "noise_std": 0.5, "unit": "°C", "min": 15.0, "max": 29.0},
            "relative_humidity": {"base": 58.0, "noise_std": 2.0, "unit": "%", "min": 42.0, "max": 75.0},
            "ammonia_ppm": {"base": 11.2, "noise_std": 1.5, "unit": "ppm", "min": 3.0, "max": 22.0},
        },
    },
    "country_chicken_desi": {
        "domain": "poultry",
        "domain_id": 2,
        "default_farm_unit_id": 2,
        "provenance_category": "demonstration_profile_based_on_icar_dpr_reference_norms",
        "parameters": {
            "indoor_temperature": {"base": 25.0, "noise_std": 1.2, "unit": "°C", "min": 15.0, "max": 36.0},
            "relative_humidity": {"base": 55.0, "noise_std": 4.0, "unit": "%", "min": 35.0, "max": 80.0},
            "ammonia_ppm": {"base": 6.5, "noise_std": 1.0, "unit": "ppm", "min": 1.0, "max": 18.0},
        },
    },
    "turkey": {
        "domain": "poultry",
        "domain_id": 2,
        "default_farm_unit_id": 2,
        "provenance_category": "demonstration_profile_based_on_icar_cari_reference_norms",
        "parameters": {
            "indoor_temperature": {"base": 19.5, "noise_std": 0.7, "unit": "°C", "min": 14.0, "max": 28.0},
            "relative_humidity": {"base": 59.0, "noise_std": 3.0, "unit": "%", "min": 45.0, "max": 75.0},
            "ammonia_ppm": {"base": 9.0, "noise_std": 1.2, "unit": "ppm", "min": 2.0, "max": 22.0},
        },
    },

    # --------------------------------------------------------------------------
    # MUSHROOM FARMING
    # --------------------------------------------------------------------------
    "oyster_mushroom": {
        "domain": "mushroom",
        "domain_id": 3,
        "default_farm_unit_id": 3,
        "provenance_category": "calibrated_distribution_from_mendeley_hf55tkx489_smart_system",
        "parameters": {
            "indoor_temperature": {"base": 20.5, "noise_std": 0.4, "unit": "°C", "min": 16.0, "max": 25.0},
            "relative_humidity": {"base": 88.5, "noise_std": 1.8, "unit": "%", "min": 78.0, "max": 96.0},
            "substrate_moisture_index": {"base": 72.0, "noise_std": 1.5, "unit": "index", "min": 55.0, "max": 85.0},
            "air_quality_index": {"base": 165.0, "noise_std": 8.0, "unit": "index", "min": 120.0, "max": 350.0},
            "nitrogen_mg_kg": {"base": 110.0, "noise_std": 4.0, "unit": "mg/kg", "min": 60.0, "max": 180.0},
            "phosphorus_mg_kg": {"base": 55.0, "noise_std": 2.5, "unit": "mg/kg", "min": 30.0, "max": 95.0},
            "potassium_mg_kg": {"base": 140.0, "noise_std": 5.0, "unit": "mg/kg", "min": 80.0, "max": 220.0},
        },
    },
    "button_mushroom": {
        "domain": "mushroom",
        "domain_id": 3,
        "default_farm_unit_id": 3,
        "provenance_category": "demonstration_profile_based_on_icar_dmr_reference_norms",
        "parameters": {
            "indoor_temperature": {"base": 16.5, "noise_std": 0.3, "unit": "°C", "min": 13.5, "max": 18.5},
            "relative_humidity": {"base": 87.0, "noise_std": 1.2, "unit": "%", "min": 80.0, "max": 94.0},
            "substrate_moisture_index": {"base": 66.0, "noise_std": 1.2, "unit": "index", "min": 55.0, "max": 78.0},
            "air_quality_index": {"base": 155.0, "noise_std": 8.0, "unit": "index", "min": 120.0, "max": 330.0},
            "nitrogen_mg_kg": {"base": 120.0, "noise_std": 4.0, "unit": "mg/kg", "min": 65.0, "max": 195.0},
            "phosphorus_mg_kg": {"base": 60.0, "noise_std": 2.5, "unit": "mg/kg", "min": 35.0, "max": 100.0},
            "potassium_mg_kg": {"base": 150.0, "noise_std": 5.0, "unit": "mg/kg", "min": 85.0, "max": 230.0},
        },
    },
    "milky_mushroom": {
        "domain": "mushroom",
        "domain_id": 3,
        "default_farm_unit_id": 3,
        "provenance_category": "demonstration_profile_based_on_icar_dmr_reference_norms",
        "parameters": {
            "indoor_temperature": {"base": 31.5, "noise_std": 0.6, "unit": "°C", "min": 26.0, "max": 36.0},
            "relative_humidity": {"base": 82.5, "noise_std": 1.5, "unit": "%", "min": 75.0, "max": 90.0},
            "substrate_moisture_index": {"base": 64.0, "noise_std": 1.5, "unit": "index", "min": 52.0, "max": 76.0},
            "air_quality_index": {"base": 160.0, "noise_std": 8.0, "unit": "index", "min": 120.0, "max": 340.0},
            "nitrogen_mg_kg": {"base": 105.0, "noise_std": 4.0, "unit": "mg/kg", "min": 55.0, "max": 175.0},
            "phosphorus_mg_kg": {"base": 52.0, "noise_std": 2.5, "unit": "mg/kg", "min": 28.0, "max": 90.0},
            "potassium_mg_kg": {"base": 135.0, "noise_std": 5.0, "unit": "mg/kg", "min": 75.0, "max": 210.0},
        },
    },
    "shiitake": {
        "domain": "mushroom",
        "domain_id": 3,
        "default_farm_unit_id": 3,
        "provenance_category": "demonstration_profile_based_on_icar_dmr_reference_norms",
        "parameters": {
            "indoor_temperature": {"base": 18.0, "noise_std": 0.4, "unit": "°C", "min": 14.0, "max": 22.0},
            "relative_humidity": {"base": 84.0, "noise_std": 1.5, "unit": "%", "min": 75.0, "max": 92.0},
            "substrate_moisture_index": {"base": 62.0, "noise_std": 1.2, "unit": "index", "min": 50.0, "max": 74.0},
            "air_quality_index": {"base": 150.0, "noise_std": 8.0, "unit": "index", "min": 120.0, "max": 325.0},
            "nitrogen_mg_kg": {"base": 95.0, "noise_std": 4.0, "unit": "mg/kg", "min": 50.0, "max": 160.0},
            "phosphorus_mg_kg": {"base": 48.0, "noise_std": 2.2, "unit": "mg/kg", "min": 25.0, "max": 85.0},
            "potassium_mg_kg": {"base": 125.0, "noise_std": 4.5, "unit": "mg/kg", "min": 70.0, "max": 200.0},
        },
    },
}


# Hardware capability mapping: indicates which parameters are physically measurable
# by the basic ESP32 kit (DHT11/22, DS18B20, capacitive substrate moisture) vs
# parameters requiring specialized scientific/chemical probes (DO, pH, optical turbidity, gas spectroscopy)
PHYSICAL_HARDWARE_CAPABLE_PARAMETERS = {
    "indoor_temperature",
    "relative_humidity",
    "water_temperature",
    "substrate_moisture_index",
    "air_quality_index",  # raw MQ-135 analog voltage index
    "nitrogen_mg_kg",
    "phosphorus_mg_kg",
    "potassium_mg_kg",
}

# Reproducible scenario adjustments to test alerting thresholds
SCENARIO_ADJUSTMENTS = {
    "normal": {},
    "warning": {
        "water_temperature": 3.2,
        "dissolved_oxygen": -1.8,
        "ph_level": 0.8,
        "turbidity_ntu": 18.0,
        "indoor_temperature": 5.0,
        "relative_humidity": -15.0,
        "substrate_moisture_index": -14.0,
        "nitrogen_mg_kg": -85.0,
        "phosphorus_mg_kg": -45.0,
        "potassium_mg_kg": -110.0,
        "ammonia_ppm": 6.5,
    },
    "critical": {
        "water_temperature": 6.0,
        "dissolved_oxygen": -3.5,
        "ph_level": 1.5,
        "turbidity_ntu": 45.0,
        "indoor_temperature": 11.0,
        "relative_humidity": 20.0,
        "substrate_moisture_index": -28.0,
        "nitrogen_mg_kg": -102.0,
        "phosphorus_mg_kg": -52.0,
        "potassium_mg_kg": -130.0,
        "ammonia_ppm": 18.0,
    },
}


class TelemetrySimulator:
    def __init__(self, noise_scale: float = 1.0):
        self.noise_scale = max(0.1, min(3.0, noise_scale))

    def generate_payload(
        self,
        species_id: str,
        farm_unit_id: Optional[int] = None,
        device_uuid: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        scenario: str = "normal",
    ) -> Dict[str, Any]:
        clean_species = species_id.strip().lower()
        if clean_species not in SPECIES_SIMULATION_PROFILES:
            raise ValueError(
                f"Unknown species '{species_id}'. Available: {list(SPECIES_SIMULATION_PROFILES.keys())}"
            )

        clean_scenario = scenario.lower() if scenario.lower() in SCENARIO_ADJUSTMENTS else "normal"
        adj_map = SCENARIO_ADJUSTMENTS[clean_scenario]

        profile = SPECIES_SIMULATION_PROFILES[clean_species]
        farm_id = farm_unit_id or profile["default_farm_unit_id"]
        ts = timestamp or datetime.now(timezone.utc)
        dev_uuid = device_uuid or f"sim-{clean_species}-node-{farm_id:02d}"

        readings_list: List[Dict[str, Any]] = []

        for param_id, cfg in profile["parameters"].items():
            base_val = cfg["base"] + adj_map.get(param_id, 0.0)
            std = cfg["noise_std"] * self.noise_scale
            # Sample from Gaussian distribution with boundary clamping
            noisy_val = random.gauss(base_val, std)
            # Expand min/max bounds if scenario induces extreme stress
            p_min = cfg["min"] - (5.0 if clean_scenario == "critical" else 0.0)
            p_max = cfg["max"] + (10.0 if clean_scenario == "critical" else 0.0)
            clamped_val = max(p_min, min(p_max, noisy_val))
            precision = 4 if base_val < 1.0 else 2
            val = round(clamped_val, precision)

            is_hw = param_id in PHYSICAL_HARDWARE_CAPABLE_PARAMETERS
            readings_list.append({
                "parameter_id": param_id,
                "numeric_value": val,
                "unit": cfg["unit"],
                "data_quality": "good" if clean_scenario == "normal" else "suspect",
                "hardware_capable": is_hw,
            })

        payload = {
            "device_uuid": dev_uuid,
            "farm_unit_id": farm_id,
            "species_id": clean_species,
            "recorded_at": ts.isoformat(),
            "source_type": "simulation",
            "is_simulated": True,
            "scenario": clean_scenario,
            "simulation_scenario": clean_scenario,
            "simulation_disclaimer": "SYNTHETIC DEMONSTRATION DATA. Not collected from physical biological organisms or calibrated sensors.",
            "source_dataset_ref": profile["provenance_category"],
            "readings": readings_list,
        }

        return payload

    def send_to_api(self, payload: Dict[str, Any], api_url: str) -> bool:
        if requests is None:
            print("ERROR: 'requests' module not available to post to API.")
            return False
        try:
            headers = {"Content-Type": "application/json"}
            res = requests.post(api_url, json=payload, headers=headers, timeout=5)
            if res.status_code == 201:
                return True
            else:
                print(f"API Returned HTTP {res.status_code}: {res.text}")
                return False
        except Exception as e:
            print(f"Failed to post to API ({api_url}): {e}")
            return False


def main():
    parser = argparse.ArgumentParser(
        description="Multi-Species Sensor Telemetry Simulator (Phase 2)"
    )
    parser.add_argument(
        "--species",
        type=str,
        default="rohu",
        help="Target species (rohu, tilapia, catla, common_carp, broiler_chicken, layer_chicken, country_chicken_desi, turkey, oyster_mushroom, button_mushroom, milky_mushroom, shiitake, or 'all')",
    )
    parser.add_argument(
        "--scenario",
        type=str,
        choices=["normal", "warning", "critical"],
        default="normal",
        help="Simulation stress scenario: normal (comfort), warning (moderate deviation), critical (emergency stress)",
    )
    parser.add_argument("--farm-unit-id", type=int, default=1, help="Farm Unit ID")
    parser.add_argument("--count", type=int, default=5, help="Number of payloads to generate per species")
    parser.add_argument("--interval", type=float, default=1.0, help="Interval in seconds between readings")
    parser.add_argument("--noise-scale", type=float, default=1.0, help="Noise standard deviation multiplier")
    parser.add_argument("--post-to-api", action="store_true", help="Post generated readings to the FastAPI backend")
    parser.add_argument("--api-url", type=str, default="http://127.0.0.1:8000/api/v1/telemetry", help="Ingestion API URL")
    parser.add_argument("--output-json", type=str, default=None, help="Optional file path to dump JSON readings")

    args = parser.parse_args()
    simulator = TelemetrySimulator(noise_scale=args.noise_scale)

    target_species = (
        list(SPECIES_SIMULATION_PROFILES.keys())
        if args.species.lower() == "all"
        else [args.species.lower()]
    )

    all_generated: List[Dict[str, Any]] = []

    print("=" * 70)
    print("AI-POWERED SMART MONITORING SYSTEM — SENSOR TELEMETRY SIMULATOR")
    print(f"Target Species: {', '.join(target_species)}")
    print(f"Scenario: {args.scenario.upper()} | Payloads per Species: {args.count} | Interval: {args.interval}s")
    print(f"Post to API: {args.post_to_api} -> {args.api_url}")
    print("NOTICE: All records are strictly flagged with is_simulated=true.")
    print("=" * 70)

    for sp in target_species:
        print(f"\n--- Simulating Species: {sp.upper()} (Scenario: {args.scenario}) ---")
        for i in range(args.count):
            payload = simulator.generate_payload(
                species_id=sp,
                farm_unit_id=args.farm_unit_id,
                scenario=args.scenario,
            )
            all_generated.append(payload)

            summary_metrics = ", ".join(
                [f"{r['parameter_id']}={r['numeric_value']}{r['unit']}" for r in payload["readings"][:3]]
            )
            print(f"[{payload['recorded_at']}] {sp} (Unit {payload['farm_unit_id']}): {summary_metrics}...")

            if args.post_to_api:
                ok = simulator.send_to_api(payload, args.api_url)
                print(f"  -> Ingestion API response: {'OK (201)' if ok else 'FAILED'}")

            if i < args.count - 1 and args.interval > 0:
                time.sleep(args.interval)

    if args.output_json:
        with open(args.output_json, "w", encoding="utf-8") as f:
            json.dump(all_generated, f, indent=2)
        print(f"\nSaved {len(all_generated)} payloads to {args.output_json}")

    print(f"\nSimulation complete. Total generated payloads: {len(all_generated)}.")


if __name__ == "__main__":
    main()
