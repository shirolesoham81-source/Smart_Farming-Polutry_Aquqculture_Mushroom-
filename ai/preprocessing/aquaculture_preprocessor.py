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
