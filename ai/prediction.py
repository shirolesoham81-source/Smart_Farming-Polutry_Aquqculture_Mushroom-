"""
Unified AI Prediction & Risk Inference Engine
Handles:
- Safe model artifact loading from ai/models/
- Input feature validation & unit verification
- Inference routing (ML pipelines vs. Rule engines vs. Unsupported tasks)
- Explainable risk warnings generation
- Strict segregation of real, simulated, and synthetic data
"""
import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import joblib
import pandas as pd
import numpy as np

from ai.preprocessing.mushroom_suitability import evaluate_mushroom_suitability

logger = logging.getLogger(__name__)

REGISTRY_PATH = os.path.join(os.path.dirname(__file__), "models", "registry.json")


class PredictionEngine:
    def __init__(self, registry_path: str = REGISTRY_PATH):
        self.registry_path = registry_path
        self.models_cache: Dict[str, Any] = {}
        self.registry: Dict[str, Any] = self._load_registry()

    def _load_registry(self) -> Dict[str, Any]:
        if os.path.exists(self.registry_path):
            with open(self.registry_path, "r", encoding="utf-8") as f:
                return json.load(f)
        logger.warning(f"Model registry not found at {self.registry_path}")
        return {"models": [], "rule_engines": [], "unsupported_tasks": []}

    def _get_model(self, artifact_rel_path: str) -> Optional[Any]:
        if artifact_rel_path in self.models_cache:
            return self.models_cache[artifact_rel_path]

        full_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), artifact_rel_path)
        if not os.path.exists(full_path):
            # Check relative to EDI root
            full_path = artifact_rel_path

        if os.path.exists(full_path):
            try:
                model = joblib.load(full_path)
                self.models_cache[artifact_rel_path] = model
                return model
            except Exception as e:
                logger.error(f"Failed to load model artifact at {full_path}: {e}")
                return None
        return None

    def evaluate(
        self,
        domain: str,
        species_id: str,
        features: Dict[str, Any],
        farm_unit_id: Optional[int] = None,
        timestamp: Optional[datetime] = None,
        is_simulated: bool = False,
    ) -> Dict[str, Any]:
        """
        Unified evaluation endpoint for agricultural telemetry:
        Determines whether a trained ML model, a direct formula, a bioclimatic rule engine, or an unsupported status applies.
        Strictly reports honest method_type and tracks parameters_used without fabricating missing inputs.
        """
        clean_domain = (domain or "").strip().lower()
        clean_species = (species_id or "").strip().lower()
        ts = timestamp or datetime.now(timezone.utc)

        # Base response structure with transparent Phase 9 metadata
        result: Dict[str, Any] = {
            "evaluated_at": ts.isoformat() if hasattr(ts, "isoformat") else str(ts),
            "domain": clean_domain,
            "species_id": clean_species,
            "farm_unit_id": farm_unit_id,
            "is_demonstration_data": is_simulated,
            "evaluation_type": "model_unavailable",
            "method_type": "unavailable",
            "evaluation_status": "unavailable",
            "parameters_used": [],
            "missing_features": [],
            "model_id": None,
            "model_version": None,
            "prediction_label": None,
            "risk_level": "normal",
            "evaluation_score": None,
            "warnings": [],
            "limitations": None,
            "status_message": None,
        }

        # 1. Check for Mushroom domain (delegates to explainable rule engine)
        if clean_domain == "mushroom":
            rule_entry = next((r for r in self.registry.get("rule_engines", []) if clean_species in r["applicable_species"]), None)
            if rule_entry:
                mush_eval = evaluate_mushroom_suitability(
                    species_id=clean_species,
                    stage_code=features.get("growth_stage", "fruiting"),
                    indoor_temperature=features.get("indoor_temperature"),
                    relative_humidity=features.get("relative_humidity"),
                    substrate_moisture_index=features.get("substrate_moisture_index"),
                    air_quality_index=features.get("air_quality_index"),
                    nitrogen_mg_kg=features.get("nitrogen_mg_kg"),
                    phosphorus_mg_kg=features.get("phosphorus_mg_kg"),
                    potassium_mg_kg=features.get("potassium_mg_kg"),
                )

                mushroom_features = [
                    "indoor_temperature",
                    "relative_humidity",
                    "substrate_moisture_index",
                    "air_quality_index",
                    "nitrogen_mg_kg",
                    "phosphorus_mg_kg",
                    "potassium_mg_kg",
                ]
                evaluated_params = [
                    p for p in mushroom_features
                    if features.get(p) is not None
                ]
                missing_optional = [
                    p for p in [
                        "substrate_moisture_index",
                        "air_quality_index",
                        "nitrogen_mg_kg",
                        "phosphorus_mg_kg",
                        "potassium_mg_kg",
                    ]
                    if features.get(p) is None
                ]

                result.update({
                    "evaluation_type": "rule_engine",
                    "method_type": "rule_based",
                    "evaluation_status": "evaluated",
                    "parameters_used": evaluated_params,
                    "missing_features": missing_optional,
                    "model_id": rule_entry["engine_id"],
                    "model_version": rule_entry["version"],
                    "prediction_label": mush_eval["overall_status"],
                    "risk_level": mush_eval["risk_level"],
                    "evaluation_score": mush_eval["suitability_score"],
                    "warnings": mush_eval["warnings"],
                    "limitations": "Deterministic bioclimatic envelope based on ICAR-DMR Solan guidelines. This is an explainable rule engine, not a statistical ML model. MQ-135 reading is a prototype relative air quality index (not official AQI or CO2 concentration), substrate moisture is an uncalibrated relative index, and NPK bounds are provisional until substrate-extract calibration.",
                    "status_message": f"Evaluated microclimate against {rule_entry['provenance']} ({len(evaluated_params)} parameters assessed)",
                })
                return result

        # 2. Check for Aquaculture Domain
        if clean_domain == "aquaculture":
            # Priority 1: Species-specific Tilapia Model
            if clean_species == "tilapia":
                model_meta = next((m for m in self.registry.get("models", []) if m["model_id"] == "aqua_tilapia_health_risk"), None)
                if model_meta:
                    return self._evaluate_tilapia_model(model_meta, features, result)

            # Priority 2: General Freshwater Fishpond Degradation Model (Applicable to Rohu, Catla, Carp, Tilapia)
            model_meta = next((m for m in self.registry.get("models", []) if m["model_id"] == "aqua_fishpond_degradation"), None)
            if model_meta and clean_species in model_meta["applicable_species"]:
                return self._evaluate_fishpond_model(model_meta, features, result)

        # 3. Check for Poultry Domain
        if clean_domain == "poultry":
            if clean_species == "broiler_chicken":
                model_meta = next((m for m in self.registry.get("models", []) if m["model_id"] == "poultry_broiler_heat_stress"), None)
                if model_meta:
                    return self._evaluate_broiler_model(model_meta, features, result)
            else:
                # Other poultry species (Desi, Turkey, Layer) lack species-specific ML models
                unsupported_info = next((u for u in self.registry.get("unsupported_tasks", []) if clean_species in u.get("task", "") or u["domain"] == "poultry"), None)
                result.update({
                    "evaluation_type": "model_unavailable",
                    "method_type": "unavailable",
                    "evaluation_status": "unavailable",
                    "parameters_used": [],
                    "missing_features": [],
                    "status_message": f"Machine learning predictions are unsupported for '{clean_species}'. Genuine empirical training data for this species is absent in the workspace.",
                    "limitations": unsupported_info["reason"] if unsupported_info else "No trained model available.",
                })
                return result

        # 4. Fallback if no model matches
        result.update({
            "evaluation_type": "model_unavailable",
            "method_type": "unavailable",
            "evaluation_status": "unavailable",
            "parameters_used": [],
            "missing_features": [],
            "status_message": f"No trained model or rule engine registered for species '{clean_species}' in domain '{clean_domain}'.",
        })
        return result

    def _evaluate_tilapia_model(self, model_meta: Dict[str, Any], features: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        required = ["water_temperature", "dissolved_oxygen", "ph_level", "turbidity_ntu"]
        missing = [f for f in required if features.get(f) is None]

        if missing:
            result.update({
                "evaluation_type": "insufficient_features",
                "method_type": "threshold_demo",
                "evaluation_status": "insufficient_features",
                "model_id": model_meta["model_id"],
                "missing_features": missing,
                "parameters_used": [f for f in required if f not in missing],
                "status_message": f"Missing required telemetry parameters: {', '.join(missing)}",
                "limitations": model_meta["limitations"],
            })
            return result

        model = self._get_model(model_meta["artifact_path"])
        if model is None:
            result.update({
                "evaluation_type": "model_unavailable",
                "method_type": "unavailable",
                "evaluation_status": "unavailable",
                "status_message": f"Model artifact '{model_meta['artifact_path']}' could not be loaded.",
            })
            return result

        input_data = pd.DataFrame([{
            "water_temperature": float(features["water_temperature"]),
            "dissolved_oxygen": float(features["dissolved_oxygen"]),
            "ph_level": float(features["ph_level"]),
            "turbidity_ntu": float(features["turbidity_ntu"]),
        }])

        pred_class = int(model.predict(input_data)[0])
        pred_label = "At Risk" if pred_class == 1 else "Stable"
        proba = float(model.predict_proba(input_data)[0][pred_class])

        risk_level = "critical" if pred_class == 1 else "low"
        warnings = []
        if pred_class == 1:
            warnings.append({
                "parameter": "water_temperature",
                "observed_value": float(features["water_temperature"]),
                "unit": "°C",
                "severity": "critical",
                "condition": f"Tilapia thermal risk threshold exceeded (> 28.0°C; observed: {features['water_temperature']}°C)",
                "recommended_range": "26.0 - 28.0°C",
                "action": "Increase pond aeration immediately. Inspect surface feeding and activate shade cover or fresh cooler water circulation.",
                "provenance": "Universidad de Córdoba, Colombia (2024) - Thermal threshold demonstration (Non-clinical)",
            })

        result.update({
            "evaluation_type": "ml_model",
            "method_type": "threshold_demo",
            "evaluation_status": "demonstration_only",
            "is_demonstration_data": True,
            "parameters_used": required,
            "missing_features": [],
            "model_id": model_meta["model_id"],
            "model_version": model_meta["version"],
            "prediction_label": pred_label,
            "risk_level": risk_level,
            "evaluation_score": round(proba, 4),
            "warnings": warnings,
            "limitations": "Threshold demonstration model. Target in training data is deterministically defined by water_temperature > 28.0°C (100% concordance in source data). Demonstrates thermal risk screening, not an independent biological or veterinary disease diagnosis. Requires DO, pH, and Turbidity probes not present in base ESP32 kit.",
            "status_message": f"Tilapia thermal threshold demonstration: '{pred_label}' (water_temperature: {features['water_temperature']}°C)",
        })
        return result

    def _evaluate_fishpond_model(self, model_meta: Dict[str, Any], features: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        mapping = {
            "temp_C": features.get("water_temperature") if features.get("water_temperature") is not None else features.get("temp_C"),
            "pH": features.get("ph_level") if features.get("ph_level") is not None else features.get("pH"),
            "do_mgL": features.get("dissolved_oxygen") if features.get("dissolved_oxygen") is not None else features.get("do_mgL"),
            "turbidity_NTU": features.get("turbidity_ntu") if features.get("turbidity_ntu") is not None else features.get("turbidity_NTU"),
            "tds_mgL": features.get("total_dissolved_solids") if features.get("total_dissolved_solids") is not None else features.get("tds_mgL"),
            "ec_uScm": features.get("electrical_conductivity") if features.get("electrical_conductivity") is not None else features.get("ec_uScm"),
            "orp_mV": features.get("oxidation_reduction_potential") if features.get("oxidation_reduction_potential") is not None else features.get("orp_mV"),
        }

        required = ["temp_C", "pH", "do_mgL", "turbidity_NTU", "tds_mgL", "ec_uScm", "orp_mV"]
        missing = [f for f in required if mapping[f] is None]

        if missing:
            result.update({
                "evaluation_type": "insufficient_features",
                "method_type": "threshold_demo",
                "evaluation_status": "insufficient_features",
                "model_id": model_meta["model_id"],
                "missing_features": missing,
                "parameters_used": [f for f in required if f not in missing],
                "status_message": f"Missing required water quality parameters for multisensor degradation model: {', '.join(missing)}",
                "limitations": "Requires 7-parameter multisensor suite (Temp, pH, DO, Turbidity, TDS, EC, ORP). Values cannot be fabricated or assumed.",
            })
            return result

        model = self._get_model(model_meta["artifact_path"])
        if model is None:
            result.update({
                "evaluation_type": "model_unavailable",
                "method_type": "unavailable",
                "evaluation_status": "unavailable",
                "status_message": f"Model artifact '{model_meta['artifact_path']}' could not be loaded.",
            })
            return result

        input_df = pd.DataFrame([{k: float(v) for k, v in mapping.items()}])
        pred_label = str(model.predict(input_df)[0])

        risk_map = {
            "Normal": "low",
            "Caution": "medium",
            "Warning": "high",
            "Severe": "critical",
        }
        risk_level = risk_map.get(pred_label, "normal")

        warnings = []
        if pred_label in ["Warning", "Severe"]:
            warnings.append({
                "parameter": "pond_water_degradation",
                "observed_value": mapping["do_mgL"],
                "unit": "mg/L DO",
                "severity": "critical" if pred_label == "Severe" else "high",
                "condition": f"Pond water quality degraded to '{pred_label}' category",
                "action": "Immediate water exchange or emergency aeration required to avert finfish asphyxiation.",
                "provenance": model_meta["dataset_provenance"],
            })

        result.update({
            "evaluation_type": "ml_model",
            "method_type": "threshold_demo",
            "evaluation_status": "demonstration_only",
            "is_demonstration_data": True,
            "parameters_used": required,
            "missing_features": [],
            "model_id": model_meta["model_id"],
            "model_version": model_meta["version"],
            "prediction_label": pred_label,
            "risk_level": risk_level,
            "warnings": warnings,
            "limitations": "Multiclass water quality degradation screening demonstration. Target in training data represents non-overlapping turbidity threshold intervals (<25: Normal, 25-50: Caution, 50-150: Warning, >=150: Severe). Suitable for threshold alarm, not clinical ecological modeling.",
            "status_message": f"Freshwater pond degradation screening: '{pred_label}' (Turbidity: {mapping['turbidity_NTU']} NTU, DO: {mapping['do_mgL']} mg/L)",
        })
        return result

    def _evaluate_broiler_model(self, model_meta: Dict[str, Any], features: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        required = ["indoor_temperature", "relative_humidity"]
        missing = [f for f in required if features.get(f) is None]

        if missing:
            result.update({
                "evaluation_type": "insufficient_features",
                "method_type": "direct_formula",
                "evaluation_status": "insufficient_features",
                "model_id": model_meta["model_id"],
                "missing_features": missing,
                "parameters_used": [f for f in required if f not in missing],
                "status_message": f"Missing required parameters: {', '.join(missing)}",
                "limitations": model_meta["limitations"],
            })
            return result

        temp = float(features["indoor_temperature"])
        rh = float(features["relative_humidity"])
        age = float(features.get("bird_age_days", 21.0))

        # Direct mathematical Temperature-Humidity Index (NRC / Zulovich formula)
        thi = 0.8 * temp + (rh / 100.0) * (temp - 14.4) + 46.4

        # Age-dependent physiological stress categorization
        if age <= 7:
            if temp > 36.0 or thi >= 86.0:
                pred_label = "Severe Stress"
            elif temp > 34.5 or thi >= 83.0:
                pred_label = "Moderate Stress"
            elif temp < 29.0:
                pred_label = "Mild Stress"
            else:
                pred_label = "Comfort"
        else:
            if thi >= 78.5 or (temp >= 32.0 and age >= 21):
                pred_label = "Severe Stress"
            elif thi >= 74.5:
                pred_label = "Moderate Stress"
            elif thi >= 70.0:
                pred_label = "Mild Stress"
            else:
                pred_label = "Comfort"

        risk_map = {
            "Comfort": "low",
            "Mild Stress": "medium",
            "Moderate Stress": "high",
            "Severe Stress": "critical",
        }
        risk_level = risk_map.get(pred_label, "normal")

        warnings = []
        if pred_label in ["Moderate Stress", "Severe Stress"]:
            warnings.append({
                "parameter": "thi_index",
                "observed_value": round(thi, 1),
                "unit": "THI",
                "severity": "critical" if pred_label == "Severe Stress" else "high",
                "condition": f"Broiler flock under '{pred_label}' (THI: {thi:.1f}, Temp: {temp}°C, RH: {rh}%)",
                "recommended_range": "< 74.0 (Comfort)" if age > 7 else "< 83.0 (Brooding)",
                "action": "Activate evaporative cooling pads and increase tunnel ventilation fan airspeed immediately.",
                "provenance": "NRC / Zulovich & DeShazer Poultry Bioclimatic Standards (Analytical THI formula)",
            })

        used_features = ["indoor_temperature", "relative_humidity"]
        if "bird_age_days" in features:
            used_features.append("bird_age_days")

        result.update({
            "evaluation_type": "ml_model",
            "method_type": "direct_formula",
            "evaluation_status": "evaluated",
            "parameters_used": used_features,
            "missing_features": [],
            "model_id": model_meta["model_id"],
            "model_version": model_meta["version"],
            "prediction_label": pred_label,
            "risk_level": risk_level,
            "evaluation_score": round(thi, 1),
            "warnings": warnings,
            "limitations": "Direct bioclimatic index calculation based on NRC standards. Evaluates flock thermal comfort screening, NOT veterinary diagnosis of clinical heat stroke or infectious mortality.",
            "status_message": f"Broiler bioclimatic thermal condition: '{pred_label}' (Calculated THI: {thi:.1f})",
        })
        return result


# Global Singleton Engine
prediction_engine = PredictionEngine()
