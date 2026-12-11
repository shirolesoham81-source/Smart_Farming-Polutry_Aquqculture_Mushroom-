"""
Poultry Dataset Preprocessing Module
Loads and cleans verified Broiler Chicken environmental monitoring dataset:
(Mendeley Data DOI 10.17632/m9nsjhtsph.1)
Combines Summer and Winter logs into a unified bioclimatic heat stress classification dataset.
"""
import os
import glob
from typing import Tuple, Dict, Any
import pandas as pd
import numpy as np


def compute_poultry_thi(temp_c: float, rh_pct: float) -> float:
    """
    Computes Temperature-Humidity Index (THI) for poultry (NRC / Zulovich & DeShazer):
    THI = 0.8 * T + (RH / 100) * (T - 14.4) + 46.4
    """
    return 0.8 * temp_c + (rh_pct / 100.0) * (temp_c - 14.4) + 46.4


def classify_heat_stress(temp_c: float, rh_pct: float, age_days: float) -> str:
    """
    Determines physiological heat stress category for Broiler Chickens based on
    THI and age-dependent thermoregulatory maturity.
    Young chicks (< 7 days) lack thermoregulation and require 32-34°C brooding.
    Market-age broilers (> 21 days) suffer severe distress above THI 75.
    """
    thi = compute_poultry_thi(temp_c, rh_pct)

    if age_days <= 7:
        # Brooding phase: day-old chicks require 31-34°C brooding; baseline THI sits around 78-82.
        if temp_c > 36.0 or thi >= 86.0:
            return "Severe Stress"
        elif temp_c > 34.5 or thi >= 83.0:
            return "Moderate Stress"
        elif temp_c < 29.0:
            return "Mild Stress"  # Cold brooding stress
        return "Comfort"

    # Growing & Finisher phase (> 7 days)
    if thi >= 78.5 or (temp_c >= 32.0 and age_days >= 21):
        return "Severe Stress"
    elif thi >= 74.5:
        return "Moderate Stress"
    elif thi >= 70.0:
        return "Mild Stress"
    else:
        return "Comfort"


def load_and_preprocess_broiler_data(
    base_dir: str = "Datasets/Polutry_dataset",
) -> Tuple[pd.DataFrame, pd.Series, Dict[str, Any]]:
    """
    Loads Broiler Chicken environmental monitoring dataset across Summer and Winter logs.
    Features: indoor_temperature, relative_humidity, ammonia_ppm, co2_ppm, bird_age_days
    Target: Bioclimatic Heat Stress Category (Comfort, Mild Stress, Moderate Stress, Severe Stress)
    """
    pattern = os.path.join(base_dir, "*Broiler*.xlsx")
    files = glob.glob(pattern)
    if not files:
        raise FileNotFoundError(f"Broiler dataset not found matching {pattern}")

    filepath = files[0]
    xl = pd.ExcelFile(filepath)

    df_summer = xl.parse("Data Sensors Log during summer")
    df_winter = xl.parse("Data Sensors Log during winter")

    # Combine both seasons
    df_combined = pd.concat([df_summer, df_winter], ignore_index=True)

    # Standardize column names
    col_mapping = {
        "Indoor temperature C": "indoor_temperature",
        "RH %": "relative_humidity",
        "Ammonia (ppm)": "ammonia_ppm",
        "CO2 (ppm)": "co2_ppm",
        "Age (days)": "bird_age_days",
    }
    df_renamed = df_combined.rename(columns=col_mapping)

    feature_cols = [
        "indoor_temperature",
        "relative_humidity",
        "ammonia_ppm",
        "co2_ppm",
        "bird_age_days",
    ]

    clean_df = df_renamed[feature_cols].dropna()

    # Generate grounded target labels
    targets = clean_df.apply(
        lambda row: classify_heat_stress(
            row["indoor_temperature"],
            row["relative_humidity"],
            row["bird_age_days"],
        ),
        axis=1,
    )

    X = clean_df[feature_cols].copy()
    y = targets.astype(str)

    metadata = {
        "dataset_name": "Mendeley Broiler Chickens Environmental Monitoring (Summer & Winter)",
        "filepath": filepath,
        "sample_count": len(X),
        "features": feature_cols,
        "units": {
            "indoor_temperature": "°C",
            "relative_humidity": "%",
            "ammonia_ppm": "ppm",
            "co2_ppm": "ppm",
            "bird_age_days": "days",
        },
        "target_name": "heat_stress_category",
        "target_distribution": y.value_counts().to_dict(),
        "species": "broiler_chicken",
    }

    return X, y, metadata
