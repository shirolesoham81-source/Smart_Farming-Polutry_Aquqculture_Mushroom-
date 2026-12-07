"""
Mushroom Environmental Suitability & Bioclimatic Engine
Provides deterministic, explainable microclimate suitability evaluations for all 4 registered mushroom species:
- Oyster Mushroom (Pleurotus ostreatus)
- Button Mushroom (Agaricus bisporus)
- Milky Mushroom (Calocybe indica)
- Shiitake (Lentinula edodes)

STANDARDS: ICAR-Directorate of Mushroom Research (DMR), Solan, Himachal Pradesh.
"""
from typing import Dict, Any, List, Optional


MUSHROOM_BIOCLIMATIC_PROFILES: Dict[str, Dict[str, Any]] = {
    "oyster_mushroom": {
        "common_name": "Oyster Mushroom",
        "scientific_name": "Pleurotus ostreatus",
        "stages": {
            "spawn_running": {
                "temp_opt": (22.0, 26.0),
                "temp_crit": (18.0, 30.0),
                "rh_opt": (70.0, 80.0),
                "rh_crit": (60.0, 90.0),
                "co2_opt": (2000.0, 5000.0),  # High CO2 tolerated/favored during vegetative mycelium
                "co2_crit": (0.0, 10000.0),
                "substrate_temp_opt": (22.0, 26.0),
            },
            "fruiting": {
                "temp_opt": (18.0, 24.0),
                "temp_crit": (14.0, 28.0),
                "rh_opt": (82.0, 92.0),
                "rh_crit": (75.0, 98.0),
                "co2_opt": (400.0, 1000.0),  # Fresh air required for cap expansion
                "co2_crit": (0.0, 1800.0),
                "substrate_temp_opt": (19.0, 24.0),
            },
        },
        "citation": "ICAR-DMR Solan / FAO Fungal Cultivation Norms",
    },
    "button_mushroom": {
        "common_name": "Button Mushroom",
        "scientific_name": "Agaricus bisporus",
        "stages": {
            "spawn_running": {
                "temp_opt": (22.0, 25.0),
                "temp_crit": (18.0, 28.0),
                "rh_opt": (75.0, 85.0),
                "rh_crit": (65.0, 92.0),
                "co2_opt": (3000.0, 8000.0),
                "co2_crit": (0.0, 15000.0),
                "substrate_temp_opt": (23.0, 26.0),
            },
            "fruiting": {
                "temp_opt": (14.0, 18.0),
                "temp_crit": (12.0, 21.0),
                "rh_opt": (85.0, 90.0),
                "rh_crit": (78.0, 95.0),
                "co2_opt": (400.0, 900.0),
                "co2_crit": (0.0, 1500.0),
                "substrate_temp_opt": (15.0, 19.0),
            },
        },
        "citation": "ICAR-DMR Solan Standard Crop Production Guides",
    },
    "milky_mushroom": {
        "common_name": "Milky Mushroom",
        "scientific_name": "Calocybe indica",
        "stages": {
            "spawn_running": {
                "temp_opt": (28.0, 35.0),
                "temp_crit": (24.0, 38.0),
                "rh_opt": (75.0, 85.0),
                "rh_crit": (65.0, 90.0),
                "co2_opt": (1500.0, 4000.0),
                "co2_crit": (0.0, 8000.0),
                "substrate_temp_opt": (28.0, 34.0),
            },
            "fruiting": {
                "temp_opt": (30.0, 35.0),
                "temp_crit": (26.0, 38.0),
                "rh_opt": (80.0, 88.0),
                "rh_crit": (72.0, 95.0),
                "co2_opt": (400.0, 1200.0),
                "co2_crit": (0.0, 2000.0),
                "substrate_temp_opt": (29.0, 34.0),
            },
        },
        "citation": "ICAR-IIHR Bangalore / TNAU Tropical Mushroom Norms",
    },
    "shiitake": {
        "common_name": "Shiitake",
        "scientific_name": "Lentinula edodes",
        "stages": {
            "spawn_running": {
                "temp_opt": (22.0, 26.0),
                "temp_crit": (18.0, 28.0),
                "rh_opt": (65.0, 75.0),
                "rh_crit": (55.0, 85.0),
                "co2_opt": (1000.0, 3000.0),
                "co2_crit": (0.0, 6000.0),
                "substrate_temp_opt": (21.0, 25.0),
            },
            "fruiting": {
                "temp_opt": (15.0, 20.0),
                "temp_crit": (10.0, 24.0),
                "rh_opt": (80.0, 90.0),
                "rh_crit": (70.0, 95.0),
                "co2_opt": (400.0, 1000.0),
                "co2_crit": (0.0, 1800.0),
                "substrate_temp_opt": (15.0, 21.0),
            },
        },
        "citation": "ICAR-DMR Solan Shiitake Cultivation Norms",
    },
}


def evaluate_mushroom_suitability(
    species_id: str,
    stage_code: str = "fruiting",
    indoor_temperature: Optional[float] = None,
    relative_humidity: Optional[float] = None,
    substrate_temperature: Optional[float] = None,
    co2_ppm: Optional[float] = None,
    substrate_moisture_index: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Evaluates microclimate parameters against verified ICAR-DMR envelopes.
    Returns:
    - suitability_score (0.0 to 100.0)
    - overall_status (Optimal, Caution, Critical Stress)
    - specific parameter deviations and actionable advice
    """
    clean_species = species_id.strip().lower()
    if clean_species not in MUSHROOM_BIOCLIMATIC_PROFILES:
        return {
            "status": "unsupported",
            "message": f"Species '{species_id}' not found in mushroom profile registry.",
            "suitability_score": None,
            "warnings": [],
        }

    profile = MUSHROOM_BIOCLIMATIC_PROFILES[clean_species]
    stage_data = profile["stages"].get(stage_code, profile["stages"]["fruiting"])

    warnings: List[Dict[str, Any]] = []
    penalties = 0.0
    evaluated_count = 0

    # 1. Temperature Check
    if indoor_temperature is not None:
        evaluated_count += 1
        t_opt_min, t_opt_max = stage_data["temp_opt"]
        t_crit_min, t_crit_max = stage_data["temp_crit"]

        if indoor_temperature < t_crit_min or indoor_temperature > t_crit_max:
            penalties += 40.0
            warnings.append({
                "parameter": "indoor_temperature",
                "observed_value": indoor_temperature,
                "unit": "°C",
                "severity": "critical",
                "condition": "Temperature outside critical survival range",
                "recommended_range": f"{t_opt_min}–{t_opt_max} °C",
                "action": "Adjust climate cooling or heating immediately to prevent mycelial dormancy or thermal death.",
            })
        elif indoor_temperature < t_opt_min or indoor_temperature > t_opt_max:
            penalties += 15.0
            warnings.append({
                "parameter": "indoor_temperature",
                "observed_value": indoor_temperature,
                "unit": "°C",
                "severity": "caution",
                "condition": "Temperature sub-optimal",
                "recommended_range": f"{t_opt_min}–{t_opt_max} °C",
                "action": "Fine-tune thermostat to target optimal range.",
            })

    # 2. Relative Humidity Check
    if relative_humidity is not None:
        evaluated_count += 1
        rh_opt_min, rh_opt_max = stage_data["rh_opt"]
        rh_crit_min, rh_crit_max = stage_data["rh_crit"]

        if relative_humidity < rh_crit_min:
            penalties += 40.0
            warnings.append({
                "parameter": "relative_humidity",
                "observed_value": relative_humidity,
                "unit": "%",
                "severity": "critical",
                "condition": "Severe desiccation hazard (Pinhead abortion risk)",
                "recommended_range": f"{rh_opt_min}–{rh_opt_max} %",
                "action": "Activate ultrasonic foggers or humidification nozzles immediately.",
            })
        elif relative_humidity > rh_crit_max:
            penalties += 20.0
            warnings.append({
                "parameter": "relative_humidity",
                "observed_value": relative_humidity,
                "unit": "%",
                "severity": "caution",
                "condition": "Excessive condensation (Bacterial blotch risk)",
                "recommended_range": f"{rh_opt_min}–{rh_opt_max} %",
                "action": "Cycle fresh air ventilation to eliminate standing water droplets.",
            })
        elif relative_humidity < rh_opt_min:
            penalties += 12.0
            warnings.append({
                "parameter": "relative_humidity",
                "observed_value": relative_humidity,
                "unit": "%",
                "severity": "caution",
                "condition": "Humidity below optimal fruiting threshold",
                "recommended_range": f"{rh_opt_min}–{rh_opt_max} %",
                "action": "Increase misting frequency.",
            })

    # 3. Carbon Dioxide (CO2) Check
    if co2_ppm is not None:
        evaluated_count += 1
        co2_opt_min, co2_opt_max = stage_data["co2_opt"]
        co2_crit_min, co2_crit_max = stage_data["co2_crit"]

        if co2_ppm > co2_crit_max:
            penalties += 35.0
            warnings.append({
                "parameter": "co2_ppm",
                "observed_value": co2_ppm,
                "unit": "ppm",
                "severity": "critical",
                "condition": "CO2 toxicity / asphyxiation (Stipe elongation & deformed caps)",
                "recommended_range": f"<{co2_opt_max} ppm",
                "action": "Engage fresh air exchange dampers at maximum speed to exhaust carbon dioxide.",
            })
        elif co2_ppm > co2_opt_max:
            penalties += 15.0
            warnings.append({
                "parameter": "co2_ppm",
                "observed_value": co2_ppm,
                "unit": "ppm",
                "severity": "caution",
                "condition": "Elevated CO2 buildup",
                "recommended_range": f"<{co2_opt_max} ppm",
                "action": "Increase ventilation blower cycle frequency.",
            })

    # 4. Substrate Moisture Index Check
    if substrate_moisture_index is not None:
        evaluated_count += 1
        if substrate_moisture_index < 50.0:
            penalties += 25.0
            warnings.append({
                "parameter": "substrate_moisture_index",
                "observed_value": substrate_moisture_index,
                "unit": "%",
                "severity": "caution",
                "condition": "Substrate dryout",
                "recommended_range": "60–72 % relative moisture index",
                "action": "Light misting of substrate surface required.",
            })
        elif substrate_moisture_index > 80.0:
            penalties += 25.0
            warnings.append({
                "parameter": "substrate_moisture_index",
                "observed_value": substrate_moisture_index,
                "unit": "%",
                "severity": "caution",
                "condition": "Substrate waterlogging (Anaerobic fermentation hazard)",
                "recommended_range": "60–72 % relative moisture index",
                "action": "Reduce misting and improve drainage.",
            })

    score = max(0.0, min(100.0, 100.0 - penalties))

    for w in warnings:
        if "provenance" not in w:
            w["provenance"] = profile.get("citation", "ICAR-Directorate of Mushroom Research (DMR), Solan, Himachal Pradesh")

    if score >= 85.0:
        overall_status = "Optimal"
        risk_level = "low"
    elif score >= 60.0:
        overall_status = "Sub-Optimal / Caution"
        risk_level = "medium"
    else:
        overall_status = "Critical Environmental Stress"
        risk_level = "high"

    return {
        "engine_type": "rule_based_bioclimatic",
        "species_id": clean_species,
        "species_name": profile["common_name"],
        "stage_evaluated": stage_code,
        "suitability_score": round(score, 1),
        "overall_status": overall_status,
        "risk_level": risk_level,
        "evaluated_parameters_count": evaluated_count,
        "warnings": warnings,
        "provenance": profile["citation"],
        "is_ml_model": False,
    }
