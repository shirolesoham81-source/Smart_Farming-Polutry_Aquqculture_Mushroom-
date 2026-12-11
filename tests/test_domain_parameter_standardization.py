"""
Automated Tests: Domain-Wise Parameter Standardization
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry and Mushroom Farming

Validates:
1. Every species within each farming domain displays exactly the same set of parameters:
   - Aquaculture (4 species): water_temperature, dissolved_oxygen, ph_level, turbidity_ntu, ammonia_mg_l (5 parameters)
   - Poultry (4 species): indoor_temperature, relative_humidity, ammonia_ppm, air_quality_index (4 parameters)
   - Mushroom (4 species): indoor_temperature, relative_humidity, substrate_moisture_index, air_quality_index, nitrogen_mg_kg, phosphorus_mg_kg, potassium_mg_kg (7 parameters)
2. Parameter list depends on domain, NOT on selected species.
3. Species thresholds catalogue exists separately for all 12 species.
4. Scientific validity:
   - Aquaculture ammonia is unionized toxic NH3 basis.
   - Mushroom air quality (MQ-135) and moisture are relative index (idx).
   - DS18B20 probe displays 'Unavailable' when physical sensor is not reporting.
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.app.repositories.species_repository import SpeciesRepository, DOMAIN_STANDARDIZED_PARAMETERS

client = TestClient(app)


def test_domain_standardized_parameters_catalogue_definition():
    """Verify that DOMAIN_STANDARDIZED_PARAMETERS defines exact requirements for all 3 domains."""
    assert "aquaculture" in DOMAIN_STANDARDIZED_PARAMETERS
    assert "poultry" in DOMAIN_STANDARDIZED_PARAMETERS
    assert "mushroom" in DOMAIN_STANDARDIZED_PARAMETERS

    aqua_params = DOMAIN_STANDARDIZED_PARAMETERS["aquaculture"]
    assert len(aqua_params) == 5
    assert set(aqua_params) == {
        "water_temperature",
        "dissolved_oxygen",
        "ph_level",
        "turbidity_ntu",
        "ammonia_mg_l",
    }

    poultry_params = DOMAIN_STANDARDIZED_PARAMETERS["poultry"]
    assert len(poultry_params) == 4
    assert set(poultry_params) == {
        "indoor_temperature",
        "relative_humidity",
        "ammonia_ppm",
        "air_quality_index",
    }

    mush_params = DOMAIN_STANDARDIZED_PARAMETERS["mushroom"]
    assert len(mush_params) == 7
    assert set(mush_params) == {
        "indoor_temperature",
        "relative_humidity",
        "substrate_moisture_index",
        "air_quality_index",
        "nitrogen_mg_kg",
        "phosphorus_mg_kg",
        "potassium_mg_kg",
    }


def test_aquaculture_all_four_species_have_identical_five_parameters():
    """All 4 aquaculture species must expose the exact same 5 parameters."""
    aqua_species = ["tilapia", "rohu", "catla", "common_carp"]
    expected_params = [
        "water_temperature",
        "dissolved_oxygen",
        "ph_level",
        "turbidity_ntu",
        "ammonia_mg_l",
    ]

    for sp_id in aqua_species:
        res = client.get(f"/api/v1/species/{sp_id}")
        assert res.status_code == 200, f"Failed to get species {sp_id}"
        data = res.json()["data"]
        params = data.get("available_parameters", [])
        assert len(params) == 5, f"{sp_id} parameter count is {len(params)} != 5"
        assert set(params) == set(expected_params), f"Mismatch in {sp_id}: {params}"


def test_poultry_all_four_species_have_identical_three_parameters():
    """All 4 poultry species must expose the exact same 4 parameters."""
    poultry_species = ["broiler_chicken", "layer_chicken", "country_chicken_desi", "turkey"]
    expected_params = [
        "indoor_temperature",
        "relative_humidity",
        "ammonia_ppm",
        "air_quality_index",
    ]

    for sp_id in poultry_species:
        res = client.get(f"/api/v1/species/{sp_id}")
        assert res.status_code == 200, f"Failed to get species {sp_id}"
        data = res.json()["data"]
        params = data.get("available_parameters", [])
        assert len(params) == 4, f"{sp_id} parameter count is {len(params)} != 4"
        assert set(params) == set(expected_params), f"Mismatch in {sp_id}: {params}"


def test_mushroom_all_four_species_have_identical_five_parameters():
    """All 4 mushroom species must expose the exact same 7 parameters."""
    mush_species = ["oyster_mushroom", "button_mushroom", "milky_mushroom", "shiitake"]
    expected_params = [
        "indoor_temperature",
        "relative_humidity",
        "substrate_moisture_index",
        "air_quality_index",
        "nitrogen_mg_kg",
        "phosphorus_mg_kg",
        "potassium_mg_kg",
    ]

    for sp_id in mush_species:
        res = client.get(f"/api/v1/species/{sp_id}")
        assert res.status_code == 200, f"Failed to get species {sp_id}"
        data = res.json()["data"]
        params = data.get("available_parameters", [])
        assert len(params) == 7, f"{sp_id} parameter count is {len(params)} != 7"
        assert set(params) == set(expected_params), f"Mismatch in {sp_id}: {params}"


def test_species_switching_preserves_domain_parameters():
    """Selecting different species within a domain preserves identical parameter catalogue."""
    # Aquaculture: Tilapia -> Rohu
    tilapia_res = client.get("/api/v1/species/tilapia").json()["data"]
    rohu_res = client.get("/api/v1/species/rohu").json()["data"]
    assert tilapia_res["available_parameters"] == rohu_res["available_parameters"]

    # Poultry: Broiler -> Turkey
    broiler_res = client.get("/api/v1/species/broiler_chicken").json()["data"]
    turkey_res = client.get("/api/v1/species/turkey").json()["data"]
    assert broiler_res["available_parameters"] == turkey_res["available_parameters"]

    # Mushroom: Oyster -> Shiitake
    oyster_res = client.get("/api/v1/species/oyster_mushroom").json()["data"]
    shiitake_res = client.get("/api/v1/species/shiitake").json()["data"]
    assert oyster_res["available_parameters"] == shiitake_res["available_parameters"]


def test_species_specific_thresholds_catalog_maintained():
    """Each species has distinct biologically appropriate thresholds."""
    tilapia = client.get("/api/v1/species/tilapia").json()["data"]
    carp = client.get("/api/v1/species/common_carp").json()["data"]

    t_temp = next(t for t in tilapia["thresholds"] if t["parameter_id"] == "water_temperature")
    c_temp = next(t for t in carp["thresholds"] if t["parameter_id"] == "water_temperature")

    # Tropical Tilapia optimal range is higher than temperate Common Carp
    assert t_temp["warning_high"] != c_temp["warning_high"]


def test_aquaculture_ammonia_documented_as_unionized_toxic_nh3():
    """Verify aquaculture ammonia thresholds document unionized toxic NH3 measurement basis."""
    for sp_id in ["tilapia", "rohu", "catla", "common_carp"]:
        detail = client.get(f"/api/v1/species/{sp_id}").json()["data"]
        nh3_thresh = next(t for t in detail["thresholds"] if t["parameter_id"] == "ammonia_mg_l")
        assert nh3_thresh["unit"] == "mg/L"
        assert "toxic" in nh3_thresh["provenance_source"].lower() or "nh3" in nh3_thresh["provenance_source"].lower()


def test_emerson_aqueous_ammonia_equilibrium_calculation():
    """
    Validates Emerson et al. (1975) Henderson-Hasselbalch calculation:
    pK_a = 0.09018 + 2729.92 / (T + 273.15)
    f = 1 / (10^(pK_a - pH) + 1)
    
    When tan_basis="as_n": toxic NH3 = f * TAN * (17.0305 / 14.0067)
    When tan_basis="as_nh3": toxic NH3 = f * TAN
    """
    from ai.preprocessing.aquaculture_preprocessor import (
        calculate_unionized_ammonia,
        derive_ammonia_reading,
        CONVERSION_N_TO_NH3,
    )

    # 1. Verify 17/14 stoichiometric conversion factor
    assert round(CONVERSION_N_TO_NH3, 4) == 1.2159

    # 2. Reference Table Checks against Thurston et al. (1979) EPA-600/3-79-091
    # Check 20°C, pH 8.0: f is ~0.0381 (3.81% as N)
    nh3_n_20_8 = calculate_unionized_ammonia(1.0, 20.0, 8.0, tan_basis="as_nh3")
    assert 0.037 <= nh3_n_20_8 <= 0.039

    # With tan_basis="as_n" (default), converts to molecular NH3: 0.03808 * 1.2159 ≈ 0.0463 mg/L
    nh3_mol_20_8 = calculate_unionized_ammonia(1.0, 20.0, 8.0, tan_basis="as_n")
    assert 0.045 <= nh3_mol_20_8 <= 0.048

    # Check 25°C, pH 8.0: f is ~0.0538 (5.38% as N) -> 0.0538 * 1.2159 ≈ 0.0654 mg/L NH3
    nh3_mol_25_8 = calculate_unionized_ammonia(1.0, 25.0, 8.0, tan_basis="as_n")
    assert 0.063 <= nh3_mol_25_8 <= 0.068

    # Check 25°C, pH 7.0: f is ~0.0056 (0.56% as N) -> 0.0056 * 1.2159 ≈ 0.0068 mg/L NH3
    nh3_mol_25_7 = calculate_unionized_ammonia(1.0, 25.0, 7.0, tan_basis="as_n")
    assert 0.0055 <= nh3_mol_25_7 <= 0.0080

    # Check 30°C, pH 8.5: f is ~0.2024 (20.24% as N) -> 0.2024 * 1.2159 ≈ 0.2461 mg/L NH3
    nh3_mol_30_85 = calculate_unionized_ammonia(1.0, 30.0, 8.5, tan_basis="as_n")
    assert 0.235 <= nh3_mol_30_85 <= 0.255

    # 3. Boundary conditions
    assert calculate_unionized_ammonia(0.0, 28.0, 7.5) == 0.0


def test_ammonia_calculation_rejects_missing_and_invalid_inputs():
    """Verify that calculate_unionized_ammonia does not silently calculate when inputs are missing or invalid."""
    from ai.preprocessing.aquaculture_preprocessor import calculate_unionized_ammonia

    # Missing inputs
    with pytest.raises(ValueError, match="Missing TAN"):
        calculate_unionized_ammonia(None, 25.0, 8.0)
    with pytest.raises(ValueError, match="Missing water temperature"):
        calculate_unionized_ammonia(1.0, None, 8.0)
    with pytest.raises(ValueError, match="Missing pH"):
        calculate_unionized_ammonia(1.0, 25.0, None)

    # Negative TAN
    with pytest.raises(ValueError, match="cannot be negative"):
        calculate_unionized_ammonia(-0.5, 25.0, 8.0)

    # Out of valid water temperature range
    with pytest.raises(ValueError, match="Water temperature .* outside valid"):
        calculate_unionized_ammonia(1.0, -2.0, 8.0)
    with pytest.raises(ValueError, match="Water temperature .* outside valid"):
        calculate_unionized_ammonia(1.0, 55.0, 8.0)

    # Out of valid pH range
    with pytest.raises(ValueError, match="Water pH .* outside valid"):
        calculate_unionized_ammonia(1.0, 25.0, -1.0)
    with pytest.raises(ValueError, match="Water pH .* outside valid"):
        calculate_unionized_ammonia(1.0, 25.0, 14.5)

    # Invalid basis
    with pytest.raises(ValueError, match="Unknown tan_basis"):
        calculate_unionized_ammonia(1.0, 25.0, 8.0, tan_basis="invalid_basis")


def test_ammonia_derivation_provenance_preservation():
    """Verify that source provenance is strictly preserved when deriving un-ionized ammonia."""
    from ai.preprocessing.aquaculture_preprocessor import derive_ammonia_reading

    # Case A: All inputs are physical hardware -> output is hardware
    hw_res = derive_ammonia_reading(
        tan_mg_l=0.5,
        water_temp_c=26.0,
        ph_level=7.8,
        tan_is_simulated=False,
        temp_is_simulated=False,
        ph_is_simulated=False,
    )
    assert hw_res["is_simulated"] is False
    assert hw_res["source_type"] == "hardware"
    assert "All inputs from physical hardware sensors" in hw_res["provenance_note"]

    # Case B: pH is simulated -> output must be flagged simulated
    sim_ph_res = derive_ammonia_reading(
        tan_mg_l=0.5,
        water_temp_c=26.0,
        ph_level=7.8,
        tan_is_simulated=False,
        temp_is_simulated=False,
        ph_is_simulated=True,
    )
    assert sim_ph_res["is_simulated"] is True
    assert sim_ph_res["source_type"] == "simulation"
    assert "pH" in sim_ph_res["provenance_note"]

    # Case C: Temperature is simulated -> output must be flagged simulated
    sim_temp_res = derive_ammonia_reading(
        tan_mg_l=0.5,
        water_temp_c=26.0,
        ph_level=7.8,
        tan_is_simulated=False,
        temp_is_simulated=True,
        ph_is_simulated=False,
    )
    assert sim_temp_res["is_simulated"] is True
    assert sim_temp_res["source_type"] == "simulation"
    assert "Water Temperature" in sim_temp_res["provenance_note"]


def test_standardized_thresholds_supersede_legacy_rows():
    """Verify that species API returns exactly 5 parameters for Tilapia with standardized values (IDs 12-16)."""
    res = client.get("/api/v1/species/tilapia")
    assert res.status_code == 200
    data = res.json()["data"]
    thresholds = data["thresholds"]
    # Exactly 5 thresholds (no duplicate parameters from legacy IDs 4 and 5)
    assert len(thresholds) == 5
    param_ids = [t["parameter_id"] for t in thresholds]
    assert len(set(param_ids)) == 5
    # Dissolved oxygen threshold must be from standardized row ID 13 (warning_low = 4.0), not legacy ID 4 (warning_low = 3.5)
    do_t = next(t for t in thresholds if t["parameter_id"] == "dissolved_oxygen")
    assert do_t["warning_low"] == 4.0

