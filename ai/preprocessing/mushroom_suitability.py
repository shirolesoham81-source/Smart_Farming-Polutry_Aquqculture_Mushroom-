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
from backend.app.core.config import settings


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
            },
            "fruiting": {
                "temp_opt": (18.0, 24.0),
                "temp_crit": (14.0, 28.0),
                "rh_opt": (82.0, 92.0),
                "rh_crit": (75.0, 98.0),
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
            },
            "fruiting": {
                "temp_opt": (14.0, 18.0),
                "temp_crit": (12.0, 21.0),
                "rh_opt": (85.0, 90.0),
                "rh_crit": (78.0, 95.0),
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
            },
            "fruiting": {
                "temp_opt": (30.0, 35.0),
                "temp_crit": (26.0, 38.0),
                "rh_opt": (80.0, 88.0),
                "rh_crit": (72.0, 95.0),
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
            },
            "fruiting": {
                "temp_opt": (15.0, 20.0),
                "temp_crit": (10.0, 24.0),
                "rh_opt": (80.0, 90.0),
                "rh_crit": (70.0, 95.0),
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
    substrate_moisture_index: Optional[float] = None,
    air_quality_index: Optional[float] = None,
    nitrogen_mg_kg: Optional[float] = None,
    phosphorus_mg_kg: Optional[float] = None,
    potassium_mg_kg: Optional[float] = None,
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

    # 3. MQ-135 Air Quality Index (Prototype Indicator) Check
    if air_quality_index is not None:
        evaluated_count += 1
        derived_idx = max(
            0.0,
            min(
                500.0,
                ((float(air_quality_index) - float(settings.MQ135_ADC_BASELINE_CLEAN))
                 / max(1.0, float(settings.MQ135_ADC_FULL_SPAN))) * 100.0,
            ),
        )
        if derived_idx >= float(settings.MQ135_AQI_MODERATE_MAX):
            penalties += 25.0
            warnings.append({
                "parameter": "air_quality_index",
                "observed_value": round(derived_idx, 1),
                "unit": "idx",
                "severity": "critical",
                "condition": "Poor MQ-135 relative air quality index",
                "recommended_range": f"< {settings.MQ135_AQI_GOOD_MAX:g} Prototype idx",
                "action": "Increase fresh air exhaust exchange and inspect substrate bags for sour anaerobic rot (uncalibrated MQ-135 indicator).",
            })
        elif derived_idx >= float(settings.MQ135_AQI_GOOD_MAX):
            penalties += 10.0
            warnings.append({
                "parameter": "air_quality_index",
                "observed_value": round(derived_idx, 1),
                "unit": "idx",
                "severity": "caution",
                "condition": "Moderate MQ-135 relative air quality elevation",
                "recommended_range": f"< {settings.MQ135_AQI_GOOD_MAX:g} Prototype idx",
                "action": "Increase cropping room air circulation slightly.",
            })

    # 4. Substrate Moisture Index Check (raw 12-bit ADC 0-4095 or normalized index 0-100)
    if substrate_moisture_index is not None:
        evaluated_count += 1
        # Only evaluate normalized 0-100 index bounds directly when <= 100
        if substrate_moisture_index <= 100.0:
            if substrate_moisture_index < 50.0:
                penalties += 25.0
                warnings.append({
                    "parameter": "substrate_moisture_index",
                    "observed_value": substrate_moisture_index,
                    "unit": "idx",
                    "severity": "caution",
                    "condition": "Substrate dryout",
                    "recommended_range": "60–80 relative moisture index",
                    "action": "Light misting of substrate surface required.",
                })
            elif substrate_moisture_index > 88.0:
                penalties += 25.0
                warnings.append({
                    "parameter": "substrate_moisture_index",
                    "observed_value": substrate_moisture_index,
                    "unit": "idx",
                    "severity": "caution",
                    "condition": "Substrate waterlogging (Anaerobic fermentation hazard)",
                    "recommended_range": "60–80 relative moisture index",
                    "action": "Reduce misting and improve drainage.",
                })

    # 5. Substrate NPK Nutrient Screen (Configurable mg/kg probe bounds)
    npk_specs = [
        ("nitrogen_mg_kg", "Nitrogen (N)", nitrogen_mg_kg, settings.NPK_N_WARNING_LOW, settings.NPK_N_WARNING_HIGH),
        ("phosphorus_mg_kg", "Phosphorus (P)", phosphorus_mg_kg, settings.NPK_P_WARNING_LOW, settings.NPK_P_WARNING_HIGH),
        ("potassium_mg_kg", "Potassium (K)", potassium_mg_kg, settings.NPK_K_WARNING_LOW, settings.NPK_K_WARNING_HIGH),
    ]
    for param_key, label, val, w_low, w_high in npk_specs:
        if val is not None:
            evaluated_count += 1
            if val < w_low or val > w_high:
                penalties += 8.0
                warnings.append({
                    "parameter": param_key,
                    "observed_value": val,
                    "unit": "mg/kg",
                    "severity": "caution",
                    "condition": f"{label} outside configurable probe bound",
                    "recommended_range": f"{w_low:g}–{w_high:g} mg/kg (provisional)",
                    "action": f"Verify substrate {label} reading across multiple sample zones; lab extract calibration recommended before supplementation.",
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
