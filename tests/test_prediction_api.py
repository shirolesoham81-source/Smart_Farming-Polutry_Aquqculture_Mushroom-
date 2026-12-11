"""
Tests for Prediction Evaluation API Endpoint
POST /api/v1/predictions/evaluate
"""
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_prediction_tilapia_evaluation():
    payload = {
        "domain": "aquaculture",
        "species_id": "tilapia",
        "farm_unit_id": 1,
        "is_simulated": True,
        "features": {
            "water_temperature": 28.0,
            "dissolved_oxygen": 6.5,
            "ph_level": 7.5,
            "turbidity_ntu": 15.0,
        },
    }
    response = client.post("/api/v1/predictions/evaluate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    res_data = data["data"]
    assert res_data["evaluation_type"] == "ml_model"
    assert res_data["model_id"] == "aqua_tilapia_health_risk"
    assert res_data["prediction_label"] in ["Stable", "At Risk"]
    assert res_data["is_demonstration_data"] is True


def test_prediction_fishpond_degradation_evaluation():
    payload = {
        "domain": "aquaculture",
        "species_id": "rohu",
        "farm_unit_id": 1,
        "features": {
            "water_temperature": 29.0,
            "dissolved_oxygen": 2.1,  # Critical low DO
            "ph_level": 9.2,          # High pH
            "turbidity_ntu": 45.0,
            "total_dissolved_solids": 800.0,
            "electrical_conductivity": 1200.0,
            "oxidation_reduction_potential": 180.0,
        },
    }
    response = client.post("/api/v1/predictions/evaluate", json=payload)
    assert response.status_code == 200
    res_data = response.json()["data"]
    assert res_data["evaluation_type"] == "ml_model"
    assert res_data["model_id"] == "aqua_fishpond_degradation"
    assert res_data["prediction_label"] in ["Normal", "Caution", "Warning", "Severe"]


def test_prediction_broiler_heat_stress_evaluation():
    payload = {
        "domain": "poultry",
        "species_id": "broiler_chicken",
        "farm_unit_id": 2,
        "features": {
            "indoor_temperature": 34.5,
            "relative_humidity": 72.0,
            "bird_age_days": 30.0,
            "ammonia_ppm": 14.0,
            "co2_ppm": 1500.0,
        },
    }
    response = client.post("/api/v1/predictions/evaluate", json=payload)
    assert response.status_code == 200
    res_data = response.json()["data"]
    assert res_data["evaluation_type"] == "ml_model"
    assert res_data["model_id"] == "poultry_broiler_heat_stress"
    assert res_data["prediction_label"] in ["Comfort", "Mild Stress", "Moderate Stress", "Severe Stress"]


def test_prediction_mushroom_rule_engine_evaluation():
    payload = {
        "domain": "mushroom",
        "species_id": "oyster_mushroom",
        "farm_unit_id": 3,
        "features": {
            "growth_stage": "fruiting",
            "indoor_temperature": 21.0,
            "relative_humidity": 89.0,
            "substrate_moisture_index": 68.0,
            "air_quality_index": 165.0,
            "nitrogen_mg_kg": 110.0,
            "phosphorus_mg_kg": 55.0,
            "potassium_mg_kg": 140.0,
        },
    }
    response = client.post("/api/v1/predictions/evaluate", json=payload)
    assert response.status_code == 200
    res_data = response.json()["data"]
    assert res_data["evaluation_type"] == "rule_engine"
    assert res_data["model_id"] == "mushroom_environmental_suitability"
    assert res_data["prediction_label"] == "Optimal"
    assert res_data["evaluation_score"] >= 80.0


def test_prediction_unsupported_species():
    payload = {
        "domain": "poultry",
        "species_id": "turkey",
        "features": {
            "indoor_temperature": 20.0,
            "relative_humidity": 60.0,
        },
    }
    response = client.post("/api/v1/predictions/evaluate", json=payload)
    assert response.status_code == 200
    res_data = response.json()["data"]
    assert res_data["evaluation_type"] == "model_unavailable"
    assert "unsupported" in res_data["status_message"].lower()


def test_prediction_invalid_domain_rejected():
    payload = {
        "domain": "dairy_cattle",
        "species_id": "holstein",
        "features": {"temperature": 20.0},
    }
    response = client.post("/api/v1/predictions/evaluate", json=payload)
    assert response.status_code == 422
