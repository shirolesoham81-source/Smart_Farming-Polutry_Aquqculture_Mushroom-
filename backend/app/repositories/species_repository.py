"""
Species Repository
Data access layer for the 12 core species, biological growth stages, and reference thresholds.
Fully aligns with docs/species_catalogue.md and docs/parameter_catalogue.md.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.models.species import Species, SpeciesGrowthStage
from backend.app.models.alert import AlertThreshold
from backend.app.schemas.species import (
    SpeciesSummary, SpeciesDetailResponse, GrowthStageResponse, ThresholdResponse
)

# Standardized parameter definitions per domain (MANDATORY ARCHITECTURAL CONTRACT)
DOMAIN_STANDARDIZED_PARAMETERS: Dict[str, List[str]] = {
    "aquaculture": [
        "water_temperature",
        "dissolved_oxygen",
        "ph_level",
        "turbidity_ntu",
        "ammonia_mg_l",
    ],
    "poultry": [
        "indoor_temperature",
        "relative_humidity",
        "ammonia_ppm",
        "air_quality_index",
    ],
    "mushroom": [
        "indoor_temperature",
        "relative_humidity",
        "substrate_moisture_index",
        "air_quality_index",
        "nitrogen_mg_kg",
        "phosphorus_mg_kg",
        "potassium_mg_kg",
    ],
}


def get_domain_standardized_parameters(domain_code: str) -> List[str]:
    """Returns the immutable list of standard parameters for a given farming domain."""
    return list(DOMAIN_STANDARDIZED_PARAMETERS.get(domain_code.lower().strip(), []))


# Verified, authoritative seed registry compiled in Phase 1 and updated in Phase 5
STATIC_SPECIES_REGISTRY: Dict[str, Dict[str, Any]] = {
    # --------------------------------------------------------------------------
    # AQUACULTURE (Domain ID: 1, Code: 'aquaculture')
    # All 4 species share the exact 5 standardized parameters:
    # water_temperature, dissolved_oxygen, ph_level, turbidity_ntu, ammonia_mg_l
    # --------------------------------------------------------------------------
    "tilapia": {
        "id": "tilapia",
        "domain_id": 1,
        "domain_code": "aquaculture",
        "common_name": "Tilapia",
        "scientific_name": "Oreochromis niloticus",
        "primary_purpose": "Commercial freshwater finfish meat production",
        "is_core_species": True,
        "provenance_note": "FAO Fact Sheet; Validated by Universidad de Cordoba Colombia 2024 Dataset",
        "data_availability_status": "Genuine Species Observations (4,383 rows)",
        "verified_dataset_ref": "Mushroom_dataset/aqua_dataset/archive (1)/Data_Model_IoTMLCQ_2024.xlsx",
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["aquaculture"],
        "growth_stages": [
            {
                "stage_code": "fry_nursery",
                "stage_name": "Nursery Fry & Fingerling",
                "stage_order": 1,
                "duration_days_min": 14,
                "duration_days_max": 28,
                "temp_min_c": 26.0,
                "temp_optimal_c": 28.5,
                "temp_max_c": 31.0,
                "humidity_or_do_min": 4.0,
                "humidity_or_do_optimal": 6.0,
                "humidity_or_do_max": 9.0,
                "reference_provenance": "FAO Tilapia Fact Sheet",
                "notes": "DO in mg/L. Intensive nursery stage.",
            },
            {
                "stage_code": "grow_out",
                "stage_name": "Pond Grow-Out",
                "stage_order": 2,
                "duration_days_min": 90,
                "duration_days_max": 150,
                "temp_min_c": 25.0,
                "temp_optimal_c": 28.0,
                "temp_max_c": 31.5,
                "humidity_or_do_min": 3.5,
                "humidity_or_do_optimal": 5.5,
                "humidity_or_do_max": 8.5,
                "reference_provenance": "Universidad de Cordoba 2024 / FAO",
                "notes": "DO in mg/L. Target market weight 350-500g.",
            },
        ],
        "thresholds": [
            {"parameter_id": "water_temperature", "unit": "°C", "warning_low": 22.0, "critical_low": 18.0, "warning_high": 32.0, "critical_high": 36.0, "provenance_source": "FAO Cultured Aquatic Species Fact Sheet"},
            {"parameter_id": "dissolved_oxygen", "unit": "mg/L", "warning_low": 4.0, "critical_low": 2.0, "warning_high": None, "critical_high": None, "provenance_source": "FAO Tilapia Factsheet & Univ de Cordoba 2024"},
            {"parameter_id": "ph_level", "unit": "pH", "warning_low": 6.5, "critical_low": 5.5, "warning_high": 8.5, "critical_high": 9.5, "provenance_source": "FAO Tilapia Fact Sheet"},
            {"parameter_id": "turbidity_ntu", "unit": "NTU", "warning_low": None, "critical_low": None, "warning_high": 30.0, "critical_high": 50.0, "provenance_source": "FAO & Boyd (1998) Water Quality Standards"},
            {"parameter_id": "ammonia_mg_l", "unit": "mg/L", "warning_low": None, "critical_low": None, "warning_high": 0.05, "critical_high": 0.20, "provenance_source": "FAO Tilapia Standards (Unionized NH3 basis)"},
        ],
    },
    "rohu": {
        "id": "rohu",
        "domain_id": 1,
        "domain_code": "aquaculture",
        "common_name": "Rohu",
        "scientific_name": "Labeo rohita",
        "primary_purpose": "Major Indian freshwater food carp; column feeding in polyculture",
        "is_core_species": True,
        "provenance_note": "ICAR-CIFA Standards; Validated by FWI Farm Data India (13,567 observations)",
        "data_availability_status": "Genuine Species Observations (13,567 rows)",
        "verified_dataset_ref": "Mushroom_dataset/aqua_dataset/fwi-farm-data-india-main/data/water_quality.csv",
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["aquaculture"],
        "growth_stages": [
            {
                "stage_code": "fingerling_rearing",
                "stage_name": "Fingerling Rearing",
                "stage_order": 1,
                "duration_days_min": 30,
                "duration_days_max": 60,
                "temp_min_c": 24.0,
                "temp_optimal_c": 28.0,
                "temp_max_c": 31.0,
                "humidity_or_do_min": 4.5,
                "humidity_or_do_optimal": 6.5,
                "humidity_or_do_max": 8.5,
                "reference_provenance": "ICAR-CIFA Standards",
                "notes": "DO in mg/L. High sensitivity to oxygen crashes below 3.0 mg/L.",
            },
            {
                "stage_code": "grow_out",
                "stage_name": "Polyculture Grow-Out",
                "stage_order": 2,
                "duration_days_min": 180,
                "duration_days_max": 300,
                "temp_min_c": 24.0,
                "temp_optimal_c": 29.0,
                "temp_max_c": 31.5,
                "humidity_or_do_min": 4.0,
                "humidity_or_do_optimal": 6.0,
                "humidity_or_do_max": 8.5,
                "reference_provenance": "ICAR-CIFA / FWI India Dataset",
                "notes": "DO in mg/L. Column feeder in composite carp culture.",
            },
        ],
        "thresholds": [
            {"parameter_id": "water_temperature", "unit": "°C", "warning_low": 22.0, "critical_low": 18.0, "warning_high": 32.0, "critical_high": 35.0, "provenance_source": "ICAR-CIFA Standards"},
            {"parameter_id": "dissolved_oxygen", "unit": "mg/L", "warning_low": 4.5, "critical_low": 3.0, "warning_high": None, "critical_high": None, "provenance_source": "ICAR-CIFA Standards & FWI India"},
            {"parameter_id": "ph_level", "unit": "pH", "warning_low": 6.8, "critical_low": 6.2, "warning_high": 8.5, "critical_high": 9.2, "provenance_source": "ICAR-CIFA Standards"},
            {"parameter_id": "turbidity_ntu", "unit": "NTU", "warning_low": None, "critical_low": None, "warning_high": 25.0, "critical_high": 45.0, "provenance_source": "ICAR-CIFA Freshwater Aquaculture Manual"},
            {"parameter_id": "ammonia_mg_l", "unit": "mg/L", "warning_low": None, "critical_low": None, "warning_high": 0.02, "critical_high": 0.10, "provenance_source": "ICAR-CIFA Carp Standards (Unionized NH3 basis)"},
        ],
    },
    "catla": {
        "id": "catla",
        "domain_id": 1,
        "domain_code": "aquaculture",
        "common_name": "Catla",
        "scientific_name": "Catla catla",
        "primary_purpose": "Fast-growing major Indian surface-feeding food carp",
        "is_core_species": True,
        "provenance_note": "ICAR-CIFA Standards; Validated by FWI Farm Data India",
        "data_availability_status": "Genuine Species Observations (Joint polyculture records)",
        "verified_dataset_ref": "Mushroom_dataset/aqua_dataset/fwi-farm-data-india-main/data/water_quality.csv",
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["aquaculture"],
        "growth_stages": [
            {
                "stage_code": "fingerling_rearing",
                "stage_name": "Fingerling Rearing",
                "stage_order": 1,
                "duration_days_min": 30,
                "duration_days_max": 60,
                "temp_min_c": 25.0,
                "temp_optimal_c": 29.0,
                "temp_max_c": 32.0,
                "humidity_or_do_min": 5.0,
                "humidity_or_do_optimal": 7.0,
                "humidity_or_do_max": 9.0,
                "reference_provenance": "ICAR-CIFA Standards",
                "notes": "DO in mg/L. Surface planktivore.",
            },
            {
                "stage_code": "grow_out",
                "stage_name": "Polyculture Grow-Out",
                "stage_order": 2,
                "duration_days_min": 180,
                "duration_days_max": 270,
                "temp_min_c": 25.0,
                "temp_optimal_c": 29.5,
                "temp_max_c": 32.0,
                "humidity_or_do_min": 4.5,
                "humidity_or_do_optimal": 6.5,
                "humidity_or_do_max": 9.0,
                "reference_provenance": "ICAR-CIFA / FWI India Dataset",
                "notes": "DO in mg/L. High oxygen demand; sensitive to asphyxiation below 3.5 mg/L.",
            },
        ],
        "thresholds": [
            {"parameter_id": "water_temperature", "unit": "°C", "warning_low": 24.0, "critical_low": 20.0, "warning_high": 32.0, "critical_high": 35.0, "provenance_source": "ICAR-CIFA Standards"},
            {"parameter_id": "dissolved_oxygen", "unit": "mg/L", "warning_low": 5.0, "critical_low": 3.5, "warning_high": None, "critical_high": None, "provenance_source": "ICAR-CIFA Standards (Surface Feeder High DO Demand)"},
            {"parameter_id": "ph_level", "unit": "pH", "warning_low": 7.0, "critical_low": 6.5, "warning_high": 8.5, "critical_high": 9.2, "provenance_source": "ICAR-CIFA Standards"},
            {"parameter_id": "turbidity_ntu", "unit": "NTU", "warning_low": None, "critical_low": None, "warning_high": 25.0, "critical_high": 40.0, "provenance_source": "ICAR-CIFA Surface Plankton Feeder Standards"},
            {"parameter_id": "ammonia_mg_l", "unit": "mg/L", "warning_low": None, "critical_low": None, "warning_high": 0.02, "critical_high": 0.10, "provenance_source": "ICAR-CIFA Standards (Unionized NH3 basis)"},
        ],
    },
    "common_carp": {
        "id": "common_carp",
        "domain_id": 1,
        "domain_code": "aquaculture",
        "common_name": "Common Carp",
        "scientific_name": "Cyprinus carpio",
        "primary_purpose": "Benthic bottom-foraging resilient freshwater food fish",
        "is_core_species": True,
        "provenance_note": "FAO Species Profile; Freshwater Fishpond Multisensor Dataset (Zenodo 19210095)",
        "data_availability_status": "Broader Fish Class / Reference Norms",
        "verified_dataset_ref": "Mushroom_dataset/aqua_dataset/fishpond_dataset_multiclass_2153.csv",
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["aquaculture"],
        "growth_stages": [
            {
                "stage_code": "grow_out",
                "stage_name": "Freshwater Grow-Out",
                "stage_order": 1,
                "duration_days_min": 120,
                "duration_days_max": 240,
                "temp_min_c": 20.0,
                "temp_optimal_c": 25.0,
                "temp_max_c": 28.0,
                "humidity_or_do_min": 3.0,
                "humidity_or_do_optimal": 5.5,
                "humidity_or_do_max": 8.0,
                "reference_provenance": "FAO Fisheries Fact Sheet",
                "notes": "DO in mg/L. Tolerant benthic species.",
            }
        ],
        "thresholds": [
            {"parameter_id": "water_temperature", "unit": "°C", "warning_low": 18.0, "critical_low": 12.0, "warning_high": 28.0, "critical_high": 32.0, "provenance_source": "FAO Species Catalogue (Benthic Feeder)"},
            {"parameter_id": "dissolved_oxygen", "unit": "mg/L", "warning_low": 4.0, "critical_low": 2.0, "warning_high": None, "critical_high": None, "provenance_source": "FAO Common Carp Standards"},
            {"parameter_id": "ph_level", "unit": "pH", "warning_low": 6.8, "critical_low": 6.0, "warning_high": 8.2, "critical_high": 9.0, "provenance_source": "FAO Standards"},
            {"parameter_id": "turbidity_ntu", "unit": "NTU", "warning_low": None, "critical_low": None, "warning_high": 35.0, "critical_high": 60.0, "provenance_source": "FAO (Benthic Foraging Tolerance)"},
            {"parameter_id": "ammonia_mg_l", "unit": "mg/L", "warning_low": None, "critical_low": None, "warning_high": 0.05, "critical_high": 0.15, "provenance_source": "FAO Fisheries Technical Paper (Unionized NH3 basis)"},
        ],
    },

    # --------------------------------------------------------------------------
    # POULTRY (Domain ID: 2, Code: 'poultry')
    # --------------------------------------------------------------------------
    "broiler_chicken": {
        "id": "broiler_chicken",
        "domain_id": 2,
        "domain_code": "poultry",
        "common_name": "Broiler Chicken",
        "scientific_name": "Gallus gallus domesticus",
        "primary_purpose": "Rapid commercial meat production (Cobb 500, Ross 308, ICAR PB-1/PB-2)",
        "is_core_species": True,
        "provenance_note": "ICAR Directorate of Poultry Research; Validated by Mendeley Broiler Dataset m9nsjhtsph/1",
        "data_availability_status": "Genuine Species Observations (1,920 hourly logs)",
        "verified_dataset_ref": "Datasets/Polutry_dataset/Environmental Monitoring Dataset for Broiler Chickens...xlsx",
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["poultry"],
        "growth_stages": [
            {
                "stage_code": "brooding_starter",
                "stage_name": "Brooding Starter (Day 0-7)",
                "stage_order": 1,
                "duration_days_min": 0,
                "duration_days_max": 7,
                "temp_min_c": 31.0,
                "temp_optimal_c": 33.0,
                "temp_max_c": 34.5,
                "humidity_or_do_min": 55.0,
                "humidity_or_do_optimal": 65.0,
                "humidity_or_do_max": 70.0,
                "reference_provenance": "Cobb 500 / ICAR-DPR Standards",
                "notes": "RH in %. Requires warm brooding to prevent chilling.",
            },
            {
                "stage_code": "growing",
                "stage_name": "Grower Phase (Day 8-21)",
                "stage_order": 2,
                "duration_days_min": 8,
                "duration_days_max": 21,
                "temp_min_c": 24.0,
                "temp_optimal_c": 27.0,
                "temp_max_c": 29.0,
                "humidity_or_do_min": 50.0,
                "humidity_or_do_optimal": 60.0,
                "humidity_or_do_max": 70.0,
                "reference_provenance": "Cobb 500 / Mendeley m9nsjhtsph",
                "notes": "RH in %. Rapid feathering and skeletal frame growth.",
            },
            {
                "stage_code": "finishing",
                "stage_name": "Finisher Phase (Day 22-42)",
                "stage_order": 3,
                "duration_days_min": 22,
                "duration_days_max": 42,
                "temp_min_c": 18.0,
                "temp_optimal_c": 21.0,
                "temp_max_c": 24.0,
                "humidity_or_do_min": 50.0,
                "humidity_or_do_optimal": 60.0,
                "humidity_or_do_max": 70.0,
                "reference_provenance": "Mendeley m9nsjhtsph / ICAR-DPR",
                "notes": "RH in %. High vulnerability to heat prostration and ammonia >20 ppm.",
            },
        ],
        "thresholds": [
            {"parameter_id": "indoor_temperature", "unit": "°C", "warning_low": 18.0, "critical_low": 14.0, "warning_high": 26.0, "critical_high": 32.0, "provenance_source": "Cobb 500 Broiler Management Guide"},
            {"parameter_id": "relative_humidity", "unit": "%", "warning_low": 50.0, "critical_low": 40.0, "warning_high": 70.0, "critical_high": 80.0, "provenance_source": "Cobb 500 & ICAR-DPR Standards"},
            {"parameter_id": "ammonia_ppm", "unit": "ppm", "warning_low": None, "critical_low": None, "warning_high": 15.0, "critical_high": 25.0, "provenance_source": "ICAR-DPR Standards"},
            {"parameter_id": "air_quality_index", "unit": "index", "warning_low": None, "critical_low": None, "warning_high": 330.0, "critical_high": 540.0, "provenance_source": "ESP32 MQ-135 GPIO 35 Prototype Thresholds (Moderate >=330 ADC / Poor >=540 ADC; not calibrated ppm)"},
        ],
    },
    "layer_chicken": {
        "id": "layer_chicken",
        "domain_id": 2,
        "domain_code": "poultry",
        "common_name": "Layer Chicken",
        "scientific_name": "Gallus gallus domesticus",
        "primary_purpose": "Commercial table egg production (BV-300, Hy-Line, IWN/IWP)",
        "is_core_species": True,
        "provenance_note": "Hy-Line Management Guides & ICAR DPR; Validated by Commercial Layer Egg Production Dataset",
        "data_availability_status": "Genuine Species Observations (481 flock records)",
        "verified_dataset_ref": "Datasets/Polutry_dataset/archive (2).zip -> Egg_Production.csv",
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["poultry"],
        "growth_stages": [
            {
                "stage_code": "pullet_rearing",
                "stage_name": "Pullet Rearing (Week 0-18)",
                "stage_order": 1,
                "duration_days_min": 0,
                "duration_days_max": 126,
                "temp_min_c": 20.0,
                "temp_optimal_c": 24.0,
                "temp_max_c": 28.0,
                "humidity_or_do_min": 50.0,
                "humidity_or_do_optimal": 60.0,
                "humidity_or_do_max": 70.0,
                "reference_provenance": "Hy-Line Management Guide",
                "notes": "Target body weight uniformity before photostimulation.",
            },
            {
                "stage_code": "peak_lay",
                "stage_name": "Peak Laying Production",
                "stage_order": 2,
                "duration_days_min": 127,
                "duration_days_max": 350,
                "temp_min_c": 18.0,
                "temp_optimal_c": 22.0,
                "temp_max_c": 25.0,
                "humidity_or_do_min": 50.0,
                "humidity_or_do_optimal": 60.0,
                "humidity_or_do_max": 68.0,
                "reference_provenance": "Hy-Line Guide / Commercial Layer Telemetry",
                "notes": "16h photoperiod. Heat stress >28°C causes shell thinning.",
            },
        ],
        "thresholds": [
            {"parameter_id": "indoor_temperature", "unit": "°C", "warning_low": 18.0, "critical_low": 14.0, "warning_high": 25.0, "critical_high": 30.0, "provenance_source": "Hy-Line International & ICAR-DPR Guidelines"},
            {"parameter_id": "relative_humidity", "unit": "%", "warning_low": 45.0, "critical_low": 35.0, "warning_high": 65.0, "critical_high": 75.0, "provenance_source": "Hy-Line Management Guide"},
            {"parameter_id": "ammonia_ppm", "unit": "ppm", "warning_low": None, "critical_low": None, "warning_high": 15.0, "critical_high": 25.0, "provenance_source": "ICAR-DPR Layer Housing Guidelines"},
            {"parameter_id": "air_quality_index", "unit": "index", "warning_low": None, "critical_low": None, "warning_high": 330.0, "critical_high": 540.0, "provenance_source": "ESP32 MQ-135 GPIO 35 Prototype Thresholds (Moderate >=330 ADC / Poor >=540 ADC; not calibrated ppm)"},
        ],
    },
    "country_chicken_desi": {
        "id": "country_chicken_desi",
        "domain_id": 2,
        "domain_code": "poultry",
        "common_name": "Country Chicken (Desi)",
        "scientific_name": "Gallus gallus domesticus",
        "primary_purpose": "Indigenous meat and rural dual-purpose (Aseel, Kadaknath, Vanaraja)",
        "is_core_species": True,
        "provenance_note": "ICAR-DPR Indigenous Germplasm Standards (pdonpoultry.org); Reference norms",
        "data_availability_status": "Published Reference Norms Only",
        "verified_dataset_ref": None,
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["poultry"],
        "growth_stages": [
            {
                "stage_code": "growing_foraging",
                "stage_name": "Rural Backyard Growing",
                "stage_order": 1,
                "duration_days_min": 14,
                "duration_days_max": 120,
                "temp_min_c": 16.0,
                "temp_optimal_c": 26.0,
                "temp_max_c": 35.0,
                "humidity_or_do_min": 40.0,
                "humidity_or_do_optimal": 60.0,
                "humidity_or_do_max": 75.0,
                "reference_provenance": "ICAR-DPR Native Germplasm Standards",
                "notes": "Hardy native breeds (Aseel, Kadaknath, Vanaraja).",
            }
        ],
        "thresholds": [
            {"parameter_id": "indoor_temperature", "unit": "°C", "warning_low": 16.0, "critical_low": 12.0, "warning_high": 32.0, "critical_high": 36.0, "provenance_source": "ICAR-DPR Indigenous Chicken Standards"},
            {"parameter_id": "relative_humidity", "unit": "%", "warning_low": 40.0, "critical_low": 30.0, "warning_high": 75.0, "critical_high": 85.0, "provenance_source": "ICAR-DPR Rural Poultry Guidelines"},
            {"parameter_id": "ammonia_ppm", "unit": "ppm", "warning_low": None, "critical_low": None, "warning_high": 10.0, "critical_high": 20.0, "provenance_source": "ICAR-DPR Standards (Semi-Open Shed)"},
            {"parameter_id": "air_quality_index", "unit": "index", "warning_low": None, "critical_low": None, "warning_high": 330.0, "critical_high": 540.0, "provenance_source": "ESP32 MQ-135 GPIO 35 Prototype Thresholds (Moderate >=330 ADC / Poor >=540 ADC; not calibrated ppm)"},
        ],
    },
    "turkey": {
        "id": "turkey",
        "domain_id": 2,
        "domain_code": "poultry",
        "common_name": "Turkey",
        "scientific_name": "Meleagris gallopavo",
        "primary_purpose": "Premium lean meat production (Broad Breasted White, CARI-Virat)",
        "is_core_species": True,
        "provenance_note": "ICAR-CARI Central Avian Research Institute Standards; Reference norms",
        "data_availability_status": "Published Reference Norms Only",
        "verified_dataset_ref": None,
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["poultry"],
        "growth_stages": [
            {
                "stage_code": "poults_brooding",
                "stage_name": "Poults Brooding (Week 1-4)",
                "stage_order": 1,
                "duration_days_min": 0,
                "duration_days_max": 28,
                "temp_min_c": 32.0,
                "temp_optimal_c": 35.0,
                "temp_max_c": 36.5,
                "humidity_or_do_min": 55.0,
                "humidity_or_do_optimal": 65.0,
                "humidity_or_do_max": 70.0,
                "reference_provenance": "ICAR-CARI Technical Bulletins",
                "notes": "Requires higher brooding heat than chickens.",
            },
            {
                "stage_code": "growing_finishing",
                "stage_name": "Grower & Finisher",
                "stage_order": 2,
                "duration_days_min": 29,
                "duration_days_max": 140,
                "temp_min_c": 16.0,
                "temp_optimal_c": 20.0,
                "temp_max_c": 24.0,
                "humidity_or_do_min": 50.0,
                "humidity_or_do_optimal": 60.0,
                "humidity_or_do_max": 70.0,
                "reference_provenance": "ICAR-CARI Izatnagar Standards",
                "notes": "Sensitive to heat prostration due to heavy body mass.",
            },
        ],
        "thresholds": [
            {"parameter_id": "indoor_temperature", "unit": "°C", "warning_low": 16.0, "critical_low": 12.0, "warning_high": 24.0, "critical_high": 28.0, "provenance_source": "ICAR-CARI Technical Bulletins (High Body Mass)"},
            {"parameter_id": "relative_humidity", "unit": "%", "warning_low": 45.0, "critical_low": 35.0, "warning_high": 65.0, "critical_high": 75.0, "provenance_source": "ICAR-CARI Turkey Housing Norms"},
            {"parameter_id": "ammonia_ppm", "unit": "ppm", "warning_low": None, "critical_low": None, "warning_high": 15.0, "critical_high": 25.0, "provenance_source": "ICAR-CARI Standards"},
            {"parameter_id": "air_quality_index", "unit": "index", "warning_low": None, "critical_low": None, "warning_high": 330.0, "critical_high": 540.0, "provenance_source": "ESP32 MQ-135 GPIO 35 Prototype Thresholds (Moderate >=330 ADC / Poor >=540 ADC; not calibrated ppm)"},
        ],
    },

    # --------------------------------------------------------------------------
    # MUSHROOM FARMING (Domain ID: 3, Code: 'mushroom')
    # --------------------------------------------------------------------------
    "oyster_mushroom": {
        "id": "oyster_mushroom",
        "domain_id": 3,
        "domain_code": "mushroom",
        "common_name": "Oyster Mushroom",
        "scientific_name": "Pleurotus ostreatus",
        "primary_purpose": "Edible sporocarps on pasteurized agricultural straw/cotton waste",
        "is_core_species": True,
        "provenance_note": "ICAR-DMR Solan Standards; Validated by Mendeley Dataset hf55tkx489/1 and Elsevier ATECH 2024",
        "data_availability_status": "Genuine Species Observations (2 full cultivation cycles)",
        "verified_dataset_ref": "Mushroom_dataset/Annotated Oyster Mushroom Images/Sensor Data.rar",
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["mushroom"],
        "growth_stages": [
            {
                "stage_code": "spawn_run",
                "stage_name": "Vegetative Colonization (Spawn Run)",
                "stage_order": 1,
                "duration_days_min": 14,
                "duration_days_max": 21,
                "temp_min_c": 23.0,
                "temp_optimal_c": 25.0,
                "temp_max_c": 28.0,
                "humidity_or_do_min": 65.0,
                "humidity_or_do_optimal": 70.0,
                "humidity_or_do_max": 75.0,
                "reference_provenance": "Mendeley hf55tkx489 / Elsevier ATECH 2024",
                "notes": "Dark room (0 lux), high CO2 tolerated (>2500 ppm). Substrate moisture 65-70%.",
            },
            {
                "stage_code": "fruiting",
                "stage_name": "Fruiting & Cropping Flush",
                "stage_order": 2,
                "duration_days_min": 4,
                "duration_days_max": 10,
                "temp_min_c": 18.0,
                "temp_optimal_c": 21.0,
                "temp_max_c": 24.0,
                "humidity_or_do_min": 85.0,
                "humidity_or_do_optimal": 90.0,
                "humidity_or_do_max": 95.0,
                "reference_provenance": "Mendeley hf55tkx489 / ICAR-DMR",
                "notes": "RH in %. Requires high RH (85-95%), fresh air (CO2 <800 ppm), 800-1200 lux light.",
            },
        ],
        "thresholds": [
            {"parameter_id": "indoor_temperature", "unit": "°C", "warning_low": 18.0, "critical_low": 14.0, "warning_high": 26.0, "critical_high": 30.0, "provenance_source": "ICAR-DMR Solan / Elsevier ATECH 2024"},
            {"parameter_id": "relative_humidity", "unit": "%", "warning_low": 80.0, "critical_low": 70.0, "warning_high": 95.0, "critical_high": 99.0, "provenance_source": "ICAR-DMR Standards"},
            {"parameter_id": "substrate_moisture_index", "unit": "index", "warning_low": 60.0, "critical_low": 50.0, "warning_high": 80.0, "critical_high": 88.0, "provenance_source": "ICAR-DMR (Substrate Moisture Index)"},
            {"parameter_id": "air_quality_index", "unit": "index", "warning_low": None, "critical_low": None, "warning_high": 330.0, "critical_high": 540.0, "provenance_source": "Agrisense MQ-135 Gas Index Baseline (Prototype ADC; Good<35, Moderate<70 idx)"},
            {"parameter_id": "nitrogen_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_N_WARNING_LOW, "critical_low": settings.NPK_N_CRITICAL_LOW, "warning_high": settings.NPK_N_WARNING_HIGH, "critical_high": settings.NPK_N_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
            {"parameter_id": "phosphorus_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_P_WARNING_LOW, "critical_low": settings.NPK_P_CRITICAL_LOW, "warning_high": settings.NPK_P_WARNING_HIGH, "critical_high": settings.NPK_P_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
            {"parameter_id": "potassium_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_K_WARNING_LOW, "critical_low": settings.NPK_K_CRITICAL_LOW, "warning_high": settings.NPK_K_WARNING_HIGH, "critical_high": settings.NPK_K_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
        ],
    },
    "button_mushroom": {
        "id": "button_mushroom",
        "domain_id": 3,
        "domain_code": "mushroom",
        "common_name": "Button Mushroom",
        "scientific_name": "Agaricus bisporus",
        "primary_purpose": "Fresh and canned white/brown button mushrooms on composted substrate",
        "is_core_species": True,
        "provenance_note": "ICAR-DMR Directorate of Mushroom Research Package of Practices; Reference norms",
        "data_availability_status": "Published Reference Norms Only",
        "verified_dataset_ref": None,
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["mushroom"],
        "growth_stages": [
            {
                "stage_code": "spawn_run",
                "stage_name": "Compost Colonization",
                "stage_order": 1,
                "duration_days_min": 12,
                "duration_days_max": 14,
                "temp_min_c": 22.0,
                "temp_optimal_c": 24.0,
                "temp_max_c": 25.5,
                "humidity_or_do_min": 65.0,
                "humidity_or_do_optimal": 68.0,
                "humidity_or_do_max": 72.0,
                "reference_provenance": "ICAR-DMR Solan Standards",
                "notes": "Compost temp 23-25°C. High CO2 (5000-10000 ppm).",
            },
            {
                "stage_code": "fruiting_flush",
                "stage_name": "Cropping Flushes",
                "stage_order": 2,
                "duration_days_min": 7,
                "duration_days_max": 28,
                "temp_min_c": 14.0,
                "temp_optimal_c": 16.5,
                "temp_max_c": 18.0,
                "humidity_or_do_min": 85.0,
                "humidity_or_do_optimal": 88.0,
                "humidity_or_do_max": 92.0,
                "reference_provenance": "ICAR-DMR Solan Standards",
                "notes": "Cold shock initiation; RH 85-90%; CO2 lowered to <1200 ppm; Dark.",
            },
        ],
        "thresholds": [
            {"parameter_id": "indoor_temperature", "unit": "°C", "warning_low": 14.0, "critical_low": 10.0, "warning_high": 20.0, "critical_high": 24.0, "provenance_source": "ICAR-DMR Solan Guidelines (Cool-Season Species)"},
            {"parameter_id": "relative_humidity", "unit": "%", "warning_low": 82.0, "critical_low": 75.0, "warning_high": 92.0, "critical_high": 98.0, "provenance_source": "ICAR-DMR Cropping Specifications"},
            {"parameter_id": "substrate_moisture_index", "unit": "index", "warning_low": 62.0, "critical_low": 55.0, "warning_high": 72.0, "critical_high": 78.0, "provenance_source": "ICAR-DMR Compost Standards"},
            {"parameter_id": "air_quality_index", "unit": "index", "warning_low": None, "critical_low": None, "warning_high": 330.0, "critical_high": 540.0, "provenance_source": "Agrisense MQ-135 Gas Index Baseline (Prototype ADC; Good<35, Moderate<70 idx)"},
            {"parameter_id": "nitrogen_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_N_WARNING_LOW, "critical_low": settings.NPK_N_CRITICAL_LOW, "warning_high": settings.NPK_N_WARNING_HIGH, "critical_high": settings.NPK_N_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
            {"parameter_id": "phosphorus_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_P_WARNING_LOW, "critical_low": settings.NPK_P_CRITICAL_LOW, "warning_high": settings.NPK_P_WARNING_HIGH, "critical_high": settings.NPK_P_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
            {"parameter_id": "potassium_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_K_WARNING_LOW, "critical_low": settings.NPK_K_CRITICAL_LOW, "warning_high": settings.NPK_K_WARNING_HIGH, "critical_high": settings.NPK_K_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
        ],
    },
    "milky_mushroom": {
        "id": "milky_mushroom",
        "domain_id": 3,
        "domain_code": "mushroom",
        "common_name": "Milky Mushroom",
        "scientific_name": "Calocybe indica",
        "primary_purpose": "Heat-tolerant tropical white mushroom with extended ambient shelf life",
        "is_core_species": True,
        "provenance_note": "ICAR-DMR & TNAU Cultivation Guides; Reference norms",
        "data_availability_status": "Published Reference Norms Only",
        "verified_dataset_ref": None,
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["mushroom"],
        "growth_stages": [
            {
                "stage_code": "fruiting",
                "stage_name": "Tropical Fruiting Phase",
                "stage_order": 1,
                "duration_days_min": 7,
                "duration_days_max": 21,
                "temp_min_c": 28.0,
                "temp_optimal_c": 32.0,
                "temp_max_c": 35.0,
                "humidity_or_do_min": 80.0,
                "humidity_or_do_optimal": 85.0,
                "humidity_or_do_max": 90.0,
                "reference_provenance": "TNAU / ICAR-DMR Standards",
                "notes": "Warm tropical species; fails below 25°C; 400-600 lux diffused light.",
            }
        ],
        "thresholds": [
            {"parameter_id": "indoor_temperature", "unit": "°C", "warning_low": 28.0, "critical_low": 24.0, "warning_high": 35.0, "critical_high": 38.0, "provenance_source": "TNAU & ICAR-DMR Tropical Mushroom Package"},
            {"parameter_id": "relative_humidity", "unit": "%", "warning_low": 78.0, "critical_low": 70.0, "warning_high": 88.0, "critical_high": 95.0, "provenance_source": "TNAU / ICAR-DMR Standards"},
            {"parameter_id": "substrate_moisture_index", "unit": "index", "warning_low": 58.0, "critical_low": 50.0, "warning_high": 70.0, "critical_high": 78.0, "provenance_source": "ICAR-DMR Casing Norms"},
            {"parameter_id": "air_quality_index", "unit": "index", "warning_low": None, "critical_low": None, "warning_high": 330.0, "critical_high": 540.0, "provenance_source": "Agrisense MQ-135 Gas Index Baseline (Prototype ADC; Good<35, Moderate<70 idx)"},
            {"parameter_id": "nitrogen_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_N_WARNING_LOW, "critical_low": settings.NPK_N_CRITICAL_LOW, "warning_high": settings.NPK_N_WARNING_HIGH, "critical_high": settings.NPK_N_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
            {"parameter_id": "phosphorus_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_P_WARNING_LOW, "critical_low": settings.NPK_P_CRITICAL_LOW, "warning_high": settings.NPK_P_WARNING_HIGH, "critical_high": settings.NPK_P_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
            {"parameter_id": "potassium_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_K_WARNING_LOW, "critical_low": settings.NPK_K_CRITICAL_LOW, "warning_high": settings.NPK_K_WARNING_HIGH, "critical_high": settings.NPK_K_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
        ],
    },
    "shiitake": {
        "id": "shiitake",
        "domain_id": 3,
        "domain_code": "mushroom",
        "common_name": "Shiitake",
        "scientific_name": "Lentinula edodes",
        "primary_purpose": "High-value gourmet and medicinal mushroom on hardwood sawdust blocks",
        "is_core_species": True,
        "provenance_note": "ICAR-DMR Hardwood Substrate Technical Bulletins; Reference norms",
        "data_availability_status": "Published Reference Norms Only",
        "verified_dataset_ref": None,
        "available_parameters": DOMAIN_STANDARDIZED_PARAMETERS["mushroom"],
        "growth_stages": [
            {
                "stage_code": "fruiting",
                "stage_name": "Cropping Flush",
                "stage_order": 1,
                "duration_days_min": 7,
                "duration_days_max": 14,
                "temp_min_c": 15.0,
                "temp_optimal_c": 18.0,
                "temp_max_c": 21.0,
                "humidity_or_do_min": 80.0,
                "humidity_or_do_optimal": 85.0,
                "humidity_or_do_max": 90.0,
                "reference_provenance": "ICAR-DMR Hardwood Standards",
                "notes": "Sawdust block cold-soak induction; light 500-1000 lux; CO2 <1000 ppm.",
            }
        ],
        "thresholds": [
            {"parameter_id": "indoor_temperature", "unit": "°C", "warning_low": 16.0, "critical_low": 12.0, "warning_high": 22.0, "critical_high": 26.0, "provenance_source": "ICAR-DMR Hardwood Block Manual"},
            {"parameter_id": "relative_humidity", "unit": "%", "warning_low": 80.0, "critical_low": 70.0, "warning_high": 90.0, "critical_high": 95.0, "provenance_source": "ICAR-DMR Fruiting Standards"},
            {"parameter_id": "substrate_moisture_index", "unit": "index", "warning_low": 55.0, "critical_low": 48.0, "warning_high": 68.0, "critical_high": 75.0, "provenance_source": "Hardwood Substrate Standards"},
            {"parameter_id": "air_quality_index", "unit": "index", "warning_low": None, "critical_low": None, "warning_high": 330.0, "critical_high": 540.0, "provenance_source": "Agrisense MQ-135 Gas Index Baseline (Prototype ADC; Good<35, Moderate<70 idx)"},
            {"parameter_id": "nitrogen_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_N_WARNING_LOW, "critical_low": settings.NPK_N_CRITICAL_LOW, "warning_high": settings.NPK_N_WARNING_HIGH, "critical_high": settings.NPK_N_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
            {"parameter_id": "phosphorus_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_P_WARNING_LOW, "critical_low": settings.NPK_P_CRITICAL_LOW, "warning_high": settings.NPK_P_WARNING_HIGH, "critical_high": settings.NPK_P_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
            {"parameter_id": "potassium_mg_kg", "unit": "mg/kg", "warning_low": settings.NPK_K_WARNING_LOW, "critical_low": settings.NPK_K_CRITICAL_LOW, "warning_high": settings.NPK_K_WARNING_HIGH, "critical_high": settings.NPK_K_CRITICAL_HIGH, "provenance_source": "Provisional configurable NPK probe bounds (requires substrate lab calibration)"},
        ],
    },
}


class SpeciesRepository:
    def __init__(self, db: Optional[Session] = None):
        self.db = db

    def get_all(self, domain_code: Optional[str] = None, domain_id: Optional[int] = None) -> List[SpeciesSummary]:
        if self.db is not None:
            try:
                query = self.db.query(Species)
                if domain_id:
                    query = query.filter(Species.domain_id == domain_id)
                elif domain_code:
                    query = query.join(Species.domain).filter(Species.domain.has(code=domain_code.strip().lower()))
                records = query.all()
                if records:
                    results = []
                    for r in records:
                        d_code = r.domain.code if r.domain else None
                        results.append(
                            SpeciesSummary(
                                id=r.id,
                                domain_id=r.domain_id,
                                domain_code=d_code,
                                common_name=r.common_name,
                                scientific_name=r.scientific_name,
                                primary_purpose=r.primary_purpose,
                                is_core_species=r.is_core_species,
                                provenance_note=r.provenance_note,
                            )
                        )
                    return results
            except Exception:
                pass

        # Static fallback filtered by domain
        results = []
        domain_code_clean = domain_code.strip().lower() if domain_code else None
        for s in STATIC_SPECIES_REGISTRY.values():
            if domain_id and s["domain_id"] != domain_id:
                continue
            if domain_code_clean and s["domain_code"] != domain_code_clean:
                continue
            results.append(
                SpeciesSummary(
                    id=s["id"],
                    domain_id=s["domain_id"],
                    domain_code=s["domain_code"],
                    common_name=s["common_name"],
                    scientific_name=s["scientific_name"],
                    primary_purpose=s["primary_purpose"],
                    is_core_species=s["is_core_species"],
                    provenance_note=s["provenance_note"],
                )
            )
        return results

    def get_by_id(self, species_id: str) -> Optional[SpeciesDetailResponse]:
        clean_id = species_id.strip().lower()
        if self.db is not None:
            try:
                record = self.db.query(Species).filter(Species.id == clean_id).first()
                if record:
                    d_code = record.domain.code if record.domain else None
                    stages = [GrowthStageResponse.model_validate(st) for st in record.growth_stages]
                    # Deduplicate thresholds by parameter_id, prioritizing latest standardized rows (highest id)
                    thresh_map = {}
                    for t in record.thresholds:
                        if t.parameter_id not in thresh_map or t.id > thresh_map[t.parameter_id].id:
                            thresh_map[t.parameter_id] = t
                    std_order = DOMAIN_STANDARDIZED_PARAMETERS.get(d_code, [])
                    static_info = STATIC_SPECIES_REGISTRY.get(clean_id, {})
                    static_thresh_map = {t["parameter_id"]: t for t in static_info.get("thresholds", [])}
                    ordered_thresh = []
                    for pid in std_order:
                        if pid in thresh_map:
                            # Use updated raw-ADC bounds if legacy 0-100 MQ-135 DB row exists on mushroom
                            if (
                                d_code == "mushroom"
                                and pid == "air_quality_index"
                                and thresh_map[pid].warning_high is not None
                                and float(thresh_map[pid].warning_high) <= 100.0
                                and pid in static_thresh_map
                            ):
                                ordered_thresh.append(ThresholdResponse(**static_thresh_map[pid]))
                            else:
                                ordered_thresh.append(ThresholdResponse.model_validate(thresh_map[pid]))
                        elif pid in static_thresh_map:
                            ordered_thresh.append(ThresholdResponse(**static_thresh_map[pid]))
                    if not std_order:
                        for pid, t in thresh_map.items():
                            ordered_thresh.append(ThresholdResponse.model_validate(t))
                    thresh = ordered_thresh
                    return SpeciesDetailResponse(
                        id=record.id,
                        domain_id=record.domain_id,
                        domain_code=d_code,
                        common_name=record.common_name,
                        scientific_name=record.scientific_name,
                        primary_purpose=record.primary_purpose,
                        is_core_species=record.is_core_species,
                        provenance_note=record.provenance_note,
                        growth_stages=stages,
                        available_parameters=static_info.get("available_parameters") or DOMAIN_STANDARDIZED_PARAMETERS.get(d_code, []),
                        thresholds=thresh,
                        data_availability_status=static_info.get("data_availability_status"),
                        verified_dataset_ref=static_info.get("verified_dataset_ref"),
                    )
            except Exception:
                pass

        # Fallback to static seed registry
        data = STATIC_SPECIES_REGISTRY.get(clean_id)
        if not data:
            return None

        stages = [GrowthStageResponse(**st) for st in data.get("growth_stages", [])]
        thresholds = [ThresholdResponse(**th) for th in data.get("thresholds", [])]

        return SpeciesDetailResponse(
            id=data["id"],
            domain_id=data["domain_id"],
            domain_code=data["domain_code"],
            common_name=data["common_name"],
            scientific_name=data["scientific_name"],
            primary_purpose=data["primary_purpose"],
            is_core_species=data["is_core_species"],
            provenance_note=data["provenance_note"],
            growth_stages=stages,
            available_parameters=data.get("available_parameters") or DOMAIN_STANDARDIZED_PARAMETERS.get(data.get("domain_code"), []),
            thresholds=thresholds,
            data_availability_status=data.get("data_availability_status"),
            verified_dataset_ref=data.get("verified_dataset_ref"),
        )
