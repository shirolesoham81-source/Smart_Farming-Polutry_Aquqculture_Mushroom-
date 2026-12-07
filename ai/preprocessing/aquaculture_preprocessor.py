"""
Aquaculture Dataset Preprocessing Module
Loads and cleans verified aquaculture datasets:
1. Colombia Tilapia 2024 IoT Dataset (Data_Model_IoTMLCQ_2024.xlsx)
2. Zenodo Freshwater Fishpond 2153 Dataset (fishpond_dataset_multiclass_2153.csv)
"""
import os
import glob
import logging
from typing import Tuple, Dict, Any
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


def load_and_preprocess_tilapia_data(
    base_dir: str = "Datasets/aqua_dataset",
) -> Tuple[pd.DataFrame, pd.Series, Dict[str, Any]]:
    """
    Loads verified Tilapia IoT monitoring dataset (Universidad de Córdoba, 2024).
    Features: Water Temp, DO, pH, Turbidity NTU
    Target: Binary Health Risk (0: Stable, 1: At Risk)
    """
    pattern = os.path.join(base_dir, "**", "Data_Model_IoTMLCQ_2024.xlsx")
    files = glob.glob(pattern, recursive=True)
    if not files:
        # Fallback to direct path
        files = glob.glob("Datasets/aqua_dataset/Data IoTMLCQ.xlsx")

    if not files:
        raise FileNotFoundError(f"Tilapia dataset not found matching {pattern}")

    filepath = files[0]
    df = pd.read_excel(filepath)

    # Standardize column names
    col_mapping = {
        "Temperature (C)": "water_temperature",
        "Temperature (°C)": "water_temperature",
        "Dissolved Oxygen (mg/L)": "dissolved_oxygen",
        "pH": "ph_level",
        "Turbidity (NTU)": "turbidity_ntu",
        "Health Status": "target_status",
    }
    df = df.rename(columns=col_mapping)

    # Core required features
    feature_cols = ["water_temperature", "dissolved_oxygen", "ph_level", "turbidity_ntu"]
    for col in feature_cols + ["target_status"]:
        if col not in df.columns:
            raise KeyError(f"Required column '{col}' missing from Tilapia dataset")

    # Drop missing values
    clean_df = df[feature_cols + ["target_status"]].dropna()

    # Target encoding: 0 = Stable, 1 = At Risk
    target = clean_df["target_status"].apply(lambda x: 1 if str(x).strip().lower() == "at risk" else 0)
    X = clean_df[feature_cols].copy()

    metadata = {
        "dataset_name": "Colombia Tilapia IoT Monitoring 2024",
        "filepath": filepath,
        "sample_count": len(X),
        "features": feature_cols,
        "units": {"water_temperature": "°C", "dissolved_oxygen": "mg/L", "ph_level": "pH", "turbidity_ntu": "NTU"},
        "target_name": "health_risk",
        "target_distribution": target.value_counts().to_dict(),
        "species": "tilapia",
    }

    return X, target, metadata


def load_and_preprocess_fishpond_data(
    base_dir: str = "Datasets/aqua_dataset",
) -> Tuple[pd.DataFrame, pd.Series, Dict[str, Any]]:
    """
    Loads Zenodo 19210095 Freshwater Fishpond Multiclass Degradation Dataset.
    Features: temp_C, pH, do_mgL, turbidity_NTU, tds_mgL, ec_uScm, orp_mV
    Target: Multiclass Degradation (Normal, Caution, Warning, Severe)
    """
    filepath = os.path.join(base_dir, "fishpond_dataset_multiclass_2153.csv")
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Fishpond multiclass dataset not found at {filepath}")

    df = pd.read_csv(filepath)

    feature_cols = [
        "temp_C",
        "pH",
        "do_mgL",
        "turbidity_NTU",
        "tds_mgL",
        "ec_uScm",
        "orp_mV",
    ]

    for col in feature_cols + ["class"]:
        if col not in df.columns:
            raise KeyError(f"Required column '{col}' missing from Fishpond dataset")

    clean_df = df[feature_cols + ["class"]].dropna()

    X = clean_df[feature_cols].copy()
    y = clean_df["class"].astype(str)

    metadata = {
        "dataset_name": "Zenodo Fishpond Multisensor Degradation 2153",
        "filepath": filepath,
        "sample_count": len(X),
        "features": feature_cols,
        "units": {
            "temp_C": "°C",
            "pH": "pH",
            "do_mgL": "mg/L",
            "turbidity_NTU": "NTU",
            "tds_mgL": "mg/L",
            "ec_uScm": "µS/cm",
            "orp_mV": "mV",
        },
        "target_name": "water_degradation_class",
        "target_distribution": y.value_counts().to_dict(),
        "species": "freshwater_fishpond_multispecies",
    }

    return X, y, metadata


# Molecular weights for conversion between Nitrogen basis and NH3 basis
MW_NITROGEN = 14.0067  # g/mol
MW_AMMONIA = 17.03052  # g/mol (14.0067 + 3 * 1.00794)
CONVERSION_N_TO_NH3 = MW_AMMONIA / MW_NITROGEN  # ~1.21588 (approx 17 / 14)


def calculate_unionized_ammonia(
    tan_mg_l: Optional[float],
    water_temp_c: Optional[float],
    ph_level: Optional[float],
    tan_basis: str = "as_n",
) -> float:
    """
    Calculates toxic un-ionized ammonia (NH3) concentration in mg/L from Total Ammonia
    Nitrogen (TAN), water temperature (°C), and pH.

    Formula based on Emerson, Russo, Lund & Thurston (1975):
    "Aqueous ammonia equilibrium calculations: effect of pH and temperature."
    Journal of the Fisheries Research Board of Canada, 32(12), 2379-2383.

    pK_a = 0.09018 + (2729.92 / (water_temp_c + 273.15))
    f = 1.0 / (10 ** (pK_a - ph_level) + 1.0)
    toxic_nh3_n = f * tan_mg_l  # Un-ionized ammonia as Nitrogen (mg/L NH3-N)

    If tan_basis is "as_n" (standard field kit / spectrophotometric measurement basis):
        Applies stoichiometric molecular weight conversion (17.0305 / 14.0067 ≈ 17/14 = 1.21588):
        toxic_nh3 = toxic_nh3_n * (17.0305 / 14.0067)
    If tan_basis is "as_nh3" (molecular NH3 equivalent):
        toxic_nh3 = f * tan_mg_l

    Parameters:
    - tan_mg_l: Total Ammonia Nitrogen in mg/L. Must not be None and must be >= 0.
    - water_temp_c: Water temperature in °C. Must not be None and within [0.0, 50.0].
    - ph_level: Water pH. Must not be None and within [0.0, 14.0].
    - tan_basis: "as_n" (default: TAN expressed as mg/L N) or "as_nh3" (TAN expressed as mg/L NH3).

    Returns:
    - Un-ionized toxic ammonia (NH3) concentration in mg/L (rounded to 5 decimal places).

    Raises:
    - ValueError: If any input is None, out of physically valid ranges, or if tan_basis is unrecognized.
    """
    if tan_mg_l is None:
        raise ValueError("Missing TAN reading: TAN concentration cannot be None.")
    if water_temp_c is None:
        raise ValueError("Missing water temperature: pH and temperature are required to calculate NH3.")
    if ph_level is None:
        raise ValueError("Missing pH reading: pH and temperature are required to calculate NH3.")

    try:
        tan = float(tan_mg_l)
        temp = float(water_temp_c)
        ph = float(ph_level)
    except (TypeError, ValueError) as e:
        raise ValueError(f"Invalid numeric input for ammonia calculation: {e}")

    if tan < 0.0:
        raise ValueError(f"TAN concentration ({tan} mg/L) cannot be negative.")
    if not (0.0 <= temp <= 50.0):
        raise ValueError(f"Water temperature ({temp} °C) is outside valid aquatic range (0.0 - 50.0 °C).")
    if not (0.0 <= ph <= 14.0):
        raise ValueError(f"Water pH ({ph}) is outside valid chemical scale (0.0 - 14.0).")

    clean_basis = str(tan_basis).strip().lower()
    if clean_basis not in ("as_n", "as_nh3"):
        raise ValueError(f"Unknown tan_basis '{tan_basis}'. Must be 'as_n' or 'as_nh3'.")

    if tan == 0.0:
        return 0.0

    temp_k = temp + 273.15
    pka = 0.09018 + (2729.92 / temp_k)
    fraction_unionized = 1.0 / (10.0 ** (pka - ph) + 1.0)

    if clean_basis == "as_n":
        # Convert from NH3-N to total molecular NH3 using 17/14 stoichiometric ratio
        nh3_val = fraction_unionized * tan * CONVERSION_N_TO_NH3
    else:
        nh3_val = fraction_unionized * tan

    return round(float(nh3_val), 5)


def derive_ammonia_reading(
    tan_mg_l: Optional[float],
    water_temp_c: Optional[float],
    ph_level: Optional[float],
    tan_is_simulated: bool = False,
    temp_is_simulated: bool = False,
    ph_is_simulated: bool = False,
    tan_basis: str = "as_n",
) -> Dict[str, Any]:
    """
    Derives an un-ionized ammonia (NH3) telemetry reading with strict provenance tracking.

    If ANY of the inputs (TAN, water temperature, pH) is simulated, the derived NH3
    reading preserves source provenance by marking is_simulated=True and source_type="simulation".
    Only when all three inputs are from genuine physical sensors is is_simulated=False.
    """
    nh3_value = calculate_unionized_ammonia(
        tan_mg_l=tan_mg_l,
        water_temp_c=water_temp_c,
        ph_level=ph_level,
        tan_basis=tan_basis,
    )

    any_simulated = bool(tan_is_simulated or temp_is_simulated or ph_is_simulated)
    sim_inputs = []
    if tan_is_simulated:
        sim_inputs.append("TAN")
    if temp_is_simulated:
        sim_inputs.append("Water Temperature")
    if ph_is_simulated:
        sim_inputs.append("pH")

    provenance_note = (
        f"Derived via Emerson (1975) Henderson-Hasselbalch equation (basis: {tan_basis}). "
        + (f"Inputs simulated: {', '.join(sim_inputs)}." if any_simulated else "All inputs from physical hardware sensors.")
    )

    return {
        "parameter_id": "ammonia_mg_l",
        "numeric_value": nh3_value,
        "unit": "mg/L",
        "is_simulated": any_simulated,
        "source_type": "simulation" if any_simulated else "hardware",
        "provenance_note": provenance_note,
        "derivation_inputs": {
            "tan_mg_l": tan_mg_l,
            "tan_basis": tan_basis,
            "water_temp_c": water_temp_c,
            "ph_level": ph_level,
        },
    }

