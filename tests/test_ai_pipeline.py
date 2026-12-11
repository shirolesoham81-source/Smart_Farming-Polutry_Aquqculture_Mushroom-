"""
Tests for AI Machine Learning Preprocessing, Models and Inference Engine
"""
import pytest
from ai.preprocessing.aquaculture_preprocessor import (
    load_and_preprocess_tilapia_data,
    load_and_preprocess_fishpond_data,
)
from ai.preprocessing.poultry_preprocessor import (
    load_and_preprocess_broiler_data,
    compute_poultry_thi,
    classify_heat_stress,
)
from ai.preprocessing.mushroom_suitability import evaluate_mushroom_suitability
from ai.prediction import prediction_engine


def test_tilapia_preprocessing():
    X, y, meta = load_and_preprocess_tilapia_data()
    assert len(X) == 4383
    assert len(y) == 4383
    assert set(meta["features"]) == {"water_temperature", "dissolved_oxygen", "ph_level", "turbidity_ntu"}
    assert meta["species"] == "tilapia"
    # Ensure binary classes (0: Stable, 1: At Risk)
    assert set(y.unique()).issubset({0, 1})


def test_fishpond_preprocessing():
    X, y, meta = load_and_preprocess_fishpond_data()
    assert len(X) == 2153
    assert len(y) == 2153
    assert "temp_C" in meta["features"]
    assert "do_mgL" in meta["features"]
    assert set(y.unique()) == {"Normal", "Caution", "Warning", "Severe"}


def test_broiler_preprocessing_and_thi():
    # Test THI formula
    thi_val = compute_poultry_thi(30.0, 60.0)
    assert 70.0 < thi_val < 85.0

    # Test age-dependent heat stress categories
    assert classify_heat_stress(32.0, 50.0, age_days=3) == "Comfort"  # Brooding needs warm temp
    assert classify_heat_stress(34.0, 75.0, age_days=28) == "Severe Stress"  # Market age broiler severe distress

    X, y, meta = load_and_preprocess_broiler_data()
    assert len(X) == 1920
    assert "indoor_temperature" in meta["features"]
    assert "Ammonia (ppm)" not in meta["features"]  # Column was properly renamed to ammonia_ppm
    assert "ammonia_ppm" in meta["features"]


def test_mushroom_bioclimatic_engine():
    # Test optimal fruiting conditions for Oyster mushroom (7-param structure without CO2/DS18B20)
    res_opt = evaluate_mushroom_suitability(
        species_id="oyster_mushroom",
        stage_code="fruiting",
        indoor_temperature=20.0,
        relative_humidity=88.0,
        substrate_moisture_index=68.0,
        air_quality_index=165.0,
        nitrogen_mg_kg=110.0,
        phosphorus_mg_kg=55.0,
        potassium_mg_kg=140.0,
    )
    assert res_opt["overall_status"] == "Optimal"
    assert res_opt["suitability_score"] >= 85.0
    assert len(res_opt["warnings"]) == 0
    assert res_opt["is_ml_model"] is False

    # Test critical air quality, heat, and desiccation stress
    res_crit = evaluate_mushroom_suitability(
        species_id="oyster_mushroom",
        stage_code="fruiting",
        indoor_temperature=32.0,  # Extreme heat
        relative_humidity=50.0,   # Severe dryout
        air_quality_index=620.0,  # Poor MQ-135 relative index
    )
    assert res_crit["overall_status"] == "Critical Environmental Stress"
    assert res_crit["suitability_score"] < 50.0
    assert len(res_crit["warnings"]) >= 2


def test_prediction_engine_tilapia_inference():
    res = prediction_engine.evaluate(
        domain="aquaculture",
        species_id="tilapia",
        features={
            "water_temperature": 27.5,
            "dissolved_oxygen": 6.2,
            "ph_level": 7.4,
            "turbidity_ntu": 12.0,
        },
    )
    assert res["evaluation_type"] == "ml_model"
    assert res["model_id"] == "aqua_tilapia_health_risk"
    assert res["prediction_label"] in ["Stable", "At Risk"]


def test_prediction_engine_broiler_inference():
    res = prediction_engine.evaluate(
        domain="poultry",
        species_id="broiler_chicken",
        features={
            "indoor_temperature": 33.0,
            "relative_humidity": 75.0,
            "bird_age_days": 28.0,
            "ammonia_ppm": 12.0,
            "co2_ppm": 1400.0,
        },
    )
    assert res["evaluation_type"] == "ml_model"
    assert res["model_id"] == "poultry_broiler_heat_stress"
    assert res["prediction_label"] in ["Comfort", "Mild Stress", "Moderate Stress", "Severe Stress"]


def test_prediction_engine_unsupported_species():
    res = prediction_engine.evaluate(
        domain="poultry",
        species_id="country_chicken_desi",
        features={"indoor_temperature": 25.0, "relative_humidity": 55.0},
    )
    assert res["evaluation_type"] == "model_unavailable"
    assert "unsupported" in res["status_message"].lower()
