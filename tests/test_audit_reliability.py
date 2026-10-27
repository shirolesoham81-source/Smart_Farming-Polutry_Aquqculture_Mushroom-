"""
Phase 4.1 Regression & Audit Reliability Test Suite
Verifies data leakage safeguards, target circularity detection, missing sensor handling,
demonstration data isolation, and database connectivity resilience.
"""
import pytest
from pathlib import Path
import pandas as pd
from ai.prediction import PredictionEngine
from ai.preprocessing.aquaculture_preprocessor import load_and_preprocess_tilapia_data, load_and_preprocess_fishpond_data
from ai.preprocessing.poultry_preprocessor import compute_poultry_thi, classify_heat_stress
from backend.app.core.database import check_database_connection
from backend.app.repositories.telemetry_repository import TelemetryRepository


def test_audit_tilapia_target_leakage_detected():
    """
    Audit Test: Verify that the Tilapia dataset's target is deterministically
    tied to a single threshold on water temperature (> 28°C), proving target leakage.
    """
    X, y, meta = load_and_preprocess_tilapia_data()
    # Check that temperature > 28 matches y exactly
    temp = X["water_temperature"]
    rule_target = (temp > 28.0).astype(int)
    discrepancies = (rule_target != y).sum()
    assert discrepancies == 0, f"Tilapia target had {discrepancies} discrepancies with T > 28.0 rule!"


def test_audit_fishpond_turbidity_leakage_detected():
    """
    Audit Test: Verify that the Fishpond 2153 dataset's multiclass target is
    deterministically tied to turbidity thresholds, proving target leakage.
    """
    X, y, meta = load_and_preprocess_fishpond_data()
    turb = X["turbidity_NTU"]
    
    def rule_class(t):
        if t < 25.0:
            return "Normal"
        elif t < 50.0:
            return "Caution"
        elif t < 150.0:
            return "Warning"
        return "Severe"
        
    rule_labels = turb.apply(rule_class)
    discrepancies = (rule_labels != y).sum()
    assert discrepancies == 0, f"Fishpond target had {discrepancies} discrepancies with turbidity rule!"


def test_audit_broiler_circularity_verification():
    """
    Audit Test: Verify that the Broiler target is an analytical function of
    its own input features (indoor_temperature, relative_humidity, bird_age_days).
    """
    # 25°C, 60% RH at age 21 -> THI = 0.8*25 + 0.6*(25-14.4) + 46.4 = 20 + 6.36 + 46.4 = 72.76 -> Mild Stress
    label = classify_heat_stress(25.0, 60.0, 21.0)
    assert label == "Mild Stress"
    
    # 35°C, 75% RH at age 28 -> Severe Stress
    label_severe = classify_heat_stress(35.0, 75.0, 28.0)
    assert label_severe == "Severe Stress"


def test_audit_prediction_missing_sensors_handled_gracefully():
    """
    Audit Test: Verify that when only base ESP32 hardware sensors (DS18B20 water temperature)
    are available, the engine returns 'insufficient_features' rather than fabricating a prediction.
    """
    engine = PredictionEngine()
    result = engine.evaluate(
        domain="aquaculture",
        species_id="tilapia",
        features={"water_temperature": 27.5},  # Only water temperature from DS18B20
    )
    assert result["evaluation_type"] == "insufficient_features"
    assert "dissolved_oxygen" in result["missing_features"]
    assert "turbidity_ntu" in result["missing_features"]
    assert result["prediction_label"] is None


def test_audit_demonstration_data_flag_preserved():
    """
    Audit Test: Verify that evaluating prediction on simulated telemetry
    marks is_demonstration_data=True, preventing simulated data from posing as real.
    """
    engine = PredictionEngine()
    result = engine.evaluate(
        domain="aquaculture",
        species_id="tilapia",
        features={
            "water_temperature": 27.0,
            "dissolved_oxygen": 6.5,
            "ph_level": 7.5,
            "turbidity_ntu": 4.0,
        },
        is_simulated=True,
    )
    assert result["is_demonstration_data"] is True


def test_audit_unsupported_species_isolation():
    """
    Audit Test: Verify that poultry species lacking empirical datasets
    (Desi chicken, Turkey, Layer chicken) return 'model_unavailable'.
    """
    engine = PredictionEngine()
    for unsupported in ["desi_chicken", "turkey", "layer_chicken"]:
        result = engine.evaluate(
            domain="poultry",
            species_id=unsupported,
            features={"indoor_temperature": 28.0, "relative_humidity": 65.0},
        )
        assert result["evaluation_type"] == "model_unavailable"
        assert unsupported in result["status_message"]


def test_audit_database_connection_safety_and_memory_fallback():
    """
    Audit Test: Verify that check_database_connection() safely reports connectivity
    status without crashing or leaking passwords, and that repository functions in fallback mode.
    """
    is_connected, msg = check_database_connection()
    assert isinstance(is_connected, bool)
    assert isinstance(msg, str)
    # Password should never be present in returned message
    assert "SmartFarm@2026Secure" not in msg
    assert "password" not in msg.lower() or "using password" in msg.lower() or "check credentials" in msg.lower()

    # Verify repository fallback persists in memory
    repo = TelemetryRepository(db=None)
    records = [{
        "farm_unit_id": 1,
        "species_id": "tilapia",
        "recorded_at": "2026-10-13T12:00:00Z",
        "parameter_id": "water_temperature",
        "numeric_value": 26.8,
        "unit": "°C",
        "source_type": "manual",
        "is_simulated": False,
    }]
    saved = repo.save_readings(records)
    assert len(saved) == 1
    assert saved[0].numeric_value == 26.8
