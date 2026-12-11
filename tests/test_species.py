import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

EXPECTED_12_SPECIES = [
    "tilapia", "rohu", "catla", "common_carp",
    "broiler_chicken", "layer_chicken", "country_chicken_desi", "turkey",
    "oyster_mushroom", "button_mushroom", "milky_mushroom", "shiitake"
]


def test_list_all_12_species():
    response = client.get("/api/v1/species")
    assert response.status_code == 200
    res = response.json()
    assert res["success"] is True
    species_list = res["data"]
    assert len(species_list) == 12
    ids = [s["id"] for s in species_list]
    for expected in EXPECTED_12_SPECIES:
        assert expected in ids


def test_filter_species_by_domain():
    # Aquaculture filter -> 4 species
    res_aqua = client.get("/api/v1/species?domain=aquaculture").json()
    assert len(res_aqua["data"]) == 4
    for sp in res_aqua["data"]:
        assert sp["domain_code"] == "aquaculture"

    # Poultry filter -> 4 species
    res_poultry = client.get("/api/v1/species?domain=poultry").json()
    assert len(res_poultry["data"]) == 4
    for sp in res_poultry["data"]:
        assert sp["domain_code"] == "poultry"

    # Mushroom filter -> 4 species
    res_mushroom = client.get("/api/v1/species?domain=mushroom").json()
    assert len(res_mushroom["data"]) == 4
    for sp in res_mushroom["data"]:
        assert sp["domain_code"] == "mushroom"


def test_species_detail_valid():
    response = client.get("/api/v1/species/rohu")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["id"] == "rohu"
    assert data["scientific_name"] == "Labeo rohita"
    assert len(data["growth_stages"]) > 0
    assert len(data["available_parameters"]) > 0
    assert data["data_availability_status"] is not None


def test_species_detail_not_found():
    response = client.get("/api/v1/species/non_existent_species_xyz")
    assert response.status_code == 404
    err = response.json()
    assert "not found" in err["detail"].lower()
