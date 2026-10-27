import pytest
from simulation.telemetry_generator import TelemetrySimulator, SPECIES_SIMULATION_PROFILES


def test_simulator_generates_all_12_species():
    sim = TelemetrySimulator()
    assert len(SPECIES_SIMULATION_PROFILES) == 12

    for sp_id in SPECIES_SIMULATION_PROFILES.keys():
        payload = sim.generate_payload(species_id=sp_id)
        assert payload["species_id"] == sp_id
        assert payload["is_simulated"] is True
        assert payload["source_type"] == "simulation"
        assert len(payload["readings"]) > 0

        # Check every reading has parameter_id, numeric_value, and unit
        for r in payload["readings"]:
            assert "parameter_id" in r
            assert "numeric_value" in r
            assert "unit" in r
            assert isinstance(r["numeric_value"], (int, float))
            assert len(r["unit"]) > 0


def test_simulator_rejects_unknown_species():
    sim = TelemetrySimulator()
    with pytest.raises(ValueError) as exc:
        sim.generate_payload(species_id="alien_species")
    assert "unknown species" in str(exc.value).lower()
