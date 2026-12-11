"""
Phase 9 AI/ML Validation and Prediction Improvements Test Suite
Project: AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming
"""
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ai.prediction import prediction_engine
from ai.preprocessing.poultry_preprocessor import compute_poultry_thi, classify_heat_stress
from ai.preprocessing.aquaculture_preprocessor import (
    load_and_preprocess_tilapia_data,
    load_and_preprocess_fishpond_data,
)
from ai.preprocessing.mushroom_suitability import evaluate_mushroom_suitability
import json

client = TestClient(app)


# -----------------------------------------------------------------------------
# 1. Dataset Schema & Target Leakage Audits
# -----------------------------------------------------------------------------

def test_tilapia_dataset_schema_and_target_leakage():
    """Verify Tilapia dataset schema and verify 100% threshold leakage in source labels."""
    X, y, meta = load_and_preprocess_tilapia_data()
    assert len(X) == 4383
    assert set(X.columns) == {"water_temperature", "dissolved_oxygen", "ph_level", "turbidity_ntu"}
    assert set(y.unique()) == {0, 1}

    # Verify 100% concordance between water_temperature > 28.0 and At Risk (y == 1)
    t_gt_28 = X["water_temperature"] > 28.0
    discrepancies = (t_gt_28 != (y == 1)).sum()
    assert discrepancies == 0, f"Expected 0 discrepancies; found {discrepancies}"


def test_fishpond_dataset_schema_and_turbidity_intervals():
    """Verify Fishpond 2153 dataset and verify turbidity threshold intervals."""
    X, y, meta = load_and_preprocess_fishpond_data()
    assert len(X) == 2153
    assert set(y.unique()) == {"Normal", "Caution", "Warning", "Severe"}

    # Turbidity bounds per class have zero overlap
    assert X[y == "Normal"]["turbidity_NTU"].max() < 25.0
    assert X[y == "Caution"]["turbidity_NTU"].min() >= 25.0
    assert X[y == "Caution"]["turbidity_NTU"].max() < 50.0
    assert X[y == "Warning"]["turbidity_NTU"].min() >= 50.0
    assert X[y == "Warning"]["turbidity_NTU"].max() < 150.0
    assert X[y == "Severe"]["turbidity_NTU"].min() > 150.0


# -----------------------------------------------------------------------------
# 2. Transparent Method Typing & Honest Evaluation Status
# -----------------------------------------------------------------------------

def test_tilapia_method_type_is_threshold_demo():
    """Verify that Tilapia prediction is explicitly typed as threshold_demo."""
    res = client.post("/api/v1/predictions/evaluate", json={
        "domain": "aquaculture",
        "species_id": "tilapia",
        "farm_unit_id": 1,
        "features": {
            "water_temperature": 29.5,
            "dissolved_oxygen": 5.5,
            "ph_level": 7.4,
            "turbidity_ntu": 18.0,
        },
    })
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["evaluation_type"] == "ml_model"
    assert data["method_type"] == "threshold_demo"
    assert data["evaluation_status"] == "demonstration_only"
    assert data["is_demonstration_data"] is True
    assert "water_temperature" in data["parameters_used"]
    assert "threshold" in data["limitations"].lower()


def test_fishpond_no_fabricated_defaults_for_missing_sensors():
    """Verify that missing TDS, EC, or ORP returns insufficient_features rather than fabricating values."""
    # Providing only 4 features without TDS, EC, ORP
    res = client.post("/api/v1/predictions/evaluate", json={
        "domain": "aquaculture",
        "species_id": "rohu",
        "farm_unit_id": 1,
        "features": {
            "water_temperature": 28.0,
            "dissolved_oxygen": 6.0,
            "ph_level": 7.5,
            "turbidity_ntu": 15.0,
        },
    })
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["evaluation_type"] == "insufficient_features"
    assert data["method_type"] == "threshold_demo"
    assert data["evaluation_status"] == "insufficient_features"
    assert "tds_mgL" in data["missing_features"] or "total_dissolved_solids" in data["missing_features"]
    assert "Cannot be fabricated" in data["limitations"] or "Values cannot be fabricated" in data["limitations"]


def test_fishpond_evaluation_with_all_sensors_provided():
    """Verify that fishpond degradation runs as threshold_demo when all 7 sensors are provided."""
    res = client.post("/api/v1/predictions/evaluate", json={
        "domain": "aquaculture",
        "species_id": "rohu",
        "farm_unit_id": 1,
        "features": {
            "water_temperature": 28.0,
            "dissolved_oxygen": 6.0,
            "ph_level": 7.5,
            "turbidity_ntu": 15.0,
            "total_dissolved_solids": 350.0,
            "electrical_conductivity": 450.0,
            "oxidation_reduction_potential": 320.0,
        },
    })
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["evaluation_type"] == "ml_model"
    assert data["method_type"] == "threshold_demo"
    assert data["evaluation_status"] == "demonstration_only"
    assert len(data["parameters_used"]) == 7


# -----------------------------------------------------------------------------
# 3. Poultry THI Direct Analytical Formula & Bioclimatic Screening
# -----------------------------------------------------------------------------

def test_poultry_thi_formula_precision():
    """Verify exact numerical precision of NRC (1971) formula."""
    # T = 30.0, RH = 70.0
    # THI = 0.8 * 30.0 + 0.7 * (30.0 - 14.4) + 46.4 = 24.0 + 10.92 + 46.4 = 81.32
    thi = compute_poultry_thi(30.0, 70.0)
    assert round(thi, 2) == 81.32


def test_poultry_age_dependent_heat_stress_classification():
    """Verify brooding (<7d) vs market age (>7d) thermal stress classification."""
    # 32°C at 55% RH (THI ~81.7) is Comfort for day-old brooding chick (<7d)
    assert classify_heat_stress(32.0, 55.0, age_days=3.0) == "Comfort"

    # Same 32°C at 55% RH (THI ~81.7) is Severe Stress for market-age broiler (>21d)
    assert classify_heat_stress(32.0, 55.0, age_days=35.0) == "Severe Stress"


def test_broiler_prediction_method_is_direct_formula():
    """Verify that broiler heat stress evaluation reports direct_formula method_type."""
    res = client.post("/api/v1/predictions/evaluate", json={
        "domain": "poultry",
        "species_id": "broiler_chicken",
        "farm_unit_id": 2,
        "features": {
            "indoor_temperature": 32.0,
            "relative_humidity": 65.0,
            "bird_age_days": 28.0,
        },
    })
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["evaluation_type"] == "ml_model"
    assert data["method_type"] == "direct_formula"
    assert data["evaluation_status"] == "evaluated"
    assert "indoor_temperature" in data["parameters_used"]
    assert "relative_humidity" in data["parameters_used"]
    assert "NOT veterinary diagnosis" in data["limitations"] or "not a clinical" in data["limitations"]


# -----------------------------------------------------------------------------
# 4. Mushroom Bioclimatic Rule Engine & Missing Parameter Tracking
# -----------------------------------------------------------------------------

def test_mushroom_rule_based_method_type_and_parameter_tracking():
    """Verify mushroom evaluation method_type is rule_based and tracks omitted optional parameters."""
    res = client.post("/api/v1/predictions/evaluate", json={
        "domain": "mushroom",
        "species_id": "oyster_mushroom",
        "farm_unit_id": 3,
        "features": {
            "indoor_temperature": 22.0,
            "relative_humidity": 88.0,
            "growth_stage": "fruiting",
            # Omitting substrate_moisture_index, air_quality_index, and NPK nutrients
        },
    })
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["evaluation_type"] == "rule_engine"
    assert data["method_type"] == "rule_based"
    assert data["evaluation_status"] == "evaluated"
    assert "indoor_temperature" in data["parameters_used"]
    assert "relative_humidity" in data["parameters_used"]
    assert "substrate_temperature" not in data["missing_features"]
    assert "co2_ppm" not in data["missing_features"]
    assert "substrate_moisture_index" in data["missing_features"]
    assert "nitrogen_mg_kg" in data["missing_features"]
    assert "MQ-135" in data["limitations"]


# -----------------------------------------------------------------------------
# 5. Unsupported Species & Model Registry Consistency
# -----------------------------------------------------------------------------

def test_unsupported_poultry_species_returns_model_unavailable():
    """Verify that species without empirical ML datasets cleanly return model_unavailable."""
    unsupported_poultry = ["layer_chicken", "country_chicken_desi", "turkey"]
    for sp in unsupported_poultry:
        res = client.post("/api/v1/predictions/evaluate", json={
            "domain": "poultry",
            "species_id": sp,
            "features": {"indoor_temperature": 28.0, "relative_humidity": 60.0},
        })
        assert res.status_code == 200
        data = res.json()["data"]
        assert data["evaluation_type"] == "model_unavailable"
        assert data["method_type"] == "unavailable"
        assert data["evaluation_status"] == "unavailable"
        assert "unsupported" in data["status_message"].lower()


def test_model_registry_json_consistency():
    """Verify registry.json contains updated Phase 9 version and metadata."""
    with open("ai/models/registry.json", "r", encoding="utf-8") as f:
        reg = json.load(f)

    assert reg["registry_version"] == "1.1.0"
    for m in reg["models"]:
        assert "method_type" in m
        assert "evaluation_status" in m
        assert m["method_type"] in ["trained_ml", "direct_formula", "threshold_demo", "rule_based"]
        assert m["evaluation_status"] in ["evaluated", "demonstration_only", "provisional"]

    for r in reg["rule_engines"]:
        assert r["method_type"] == "rule_based"
        assert r["evaluation_status"] == "evaluated"
