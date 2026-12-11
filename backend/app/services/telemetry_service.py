"""
Telemetry Service
Coordinates ingestion, validation, parameter normalization, and persistence.
"""
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.schemas.telemetry import TelemetryIngestPayload, TelemetryRecordResponse
from backend.app.repositories.telemetry_repository import TelemetryRepository
from backend.app.repositories.species_repository import SpeciesRepository


def compute_mq135_aqi_metrics(raw_adc: float) -> Dict[str, Any]:
    """
    Computes a transparent, monotonic relative Air Quality Index (Prototype) from a raw
    12-bit ESP32 MQ-135 ADC reading (0..4095 via 5V->3.3V voltage divider).

    Calibration assumptions & scientific limitations:
    - Clean ambient air produces a configurable baseline ADC count (MQ135_ADC_BASELINE_CLEAN).
    - Higher reducing/ammonia/VOC gas concentration lowers sensor resistance (Rs) and
      increases the divider output voltage / ADC count monotonically.
    - Derived score = max(0.0, ((raw_adc - baseline) / full_span) * 100.0), clamped <= 500.0.
    - Worse ADC readings strictly produce a higher score (Good -> Moderate -> Poor).
    - This is a prototype relative indicator, NOT calibrated gas ppm or official CPCB AQI.
    """
    baseline = float(settings.MQ135_ADC_BASELINE_CLEAN)
    span = max(1.0, float(settings.MQ135_ADC_FULL_SPAN))
    good_max = float(settings.MQ135_AQI_GOOD_MAX)
    moderate_max = float(settings.MQ135_AQI_MODERATE_MAX)

    clamped_adc = max(0.0, min(4095.0, float(raw_adc)))
    raw_score = max(0.0, ((clamped_adc - baseline) / span) * 100.0)
    derived_index = round(min(500.0, raw_score), 1)

    if derived_index < good_max:
        category = "Good"
    elif derived_index < moderate_max:
        category = "Moderate"
    else:
        category = "Poor"

    return {
        "raw_adc": round(clamped_adc, 1),
        "derived_index": derived_index,
        "aqi_category": category,
        "aqi_label": "MQ-135 Air Quality Index (Prototype)",
        "calibration_note": (
            f"Relative prototype index from GPIO 35 12-bit ADC (baseline={baseline:g}, "
            f"span={span:g}, Good<{good_max:g}, Moderate<{moderate_max:g}). "
            "Uncalibrated broad gas indicator; not official CPCB AQI or ppm."
        ),
    }


class TelemetryService:
    def __init__(self, db: Session = None):
        self.telemetry_repo = TelemetryRepository(db)
        self.species_repo = SpeciesRepository(db)

    def process_telemetry_payload(
        self, payload: TelemetryIngestPayload
    ) -> Tuple[List[TelemetryRecordResponse], List[str]]:
        """
        Validates species existence, unpacks single or batch metrics,
        and saves records to the repository.
        Returns (saved_records, warnings).
        """
        warnings = []
        species_id = payload.species_id.strip().lower()

        # Verify species is known in registry
        species_info = self.species_repo.get_by_id(species_id)
        if not species_info:
            warnings.append(
                f"Species '{species_id}' is not in the registered 12 species catalogue. "
                "Treated as an extensible custom species."
            )

        records_to_insert: List[Dict[str, Any]] = []
        recorded_at = payload.recorded_at
        source_type = payload.source_type.value
        is_simulated = payload.is_simulated
        farm_unit_id = payload.farm_unit_id
        device_id = payload.device_id
        dataset_ref = payload.source_dataset_ref

        # Case 1: Batch readings list
        if payload.readings:
            for r in payload.readings:
                param_id = r.parameter_id.strip().lower()
                unit = r.unit.strip()

                # MQ-135 calibration check
                if ("mq135" in param_id or "mq-135" in param_id) and "ppm" in unit.lower():
                    warnings.append(f"Skipped {param_id}: MQ-135 cannot be recorded as ppm without calibration.")
                    continue
                if param_id == "air_quality_index" and not is_simulated:
                    if "ppm" in unit.lower():
                        raise ValueError(
                            "MQ-135 raw ADC cannot be stored as ppm without chemical calibration; use unit='index'."
                        )
                    if r.numeric_value < 0.0 or r.numeric_value > 4095.0:
                        raise ValueError(
                            f"MQ-135 raw ADC reading {r.numeric_value} out of valid 12-bit ESP32 ADC range (0-4095)."
                        )
                if param_id in ("nitrogen_mg_kg", "phosphorus_mg_kg", "potassium_mg_kg") and not is_simulated:
                    if r.numeric_value < settings.NPK_MIN_MG_KG or r.numeric_value > settings.NPK_MAX_MG_KG:
                        raise ValueError(
                            f"{param_id} hardware reading {r.numeric_value} out of configured probe range "
                            f"({settings.NPK_MIN_MG_KG}-{settings.NPK_MAX_MG_KG} mg/kg)."
                        )
                    if unit.lower() != "mg/kg":
                        warnings.append(f"Normalized NPK unit expectation is mg/kg; received '{unit}' for {param_id}.")

                records_to_insert.append({
                    "farm_unit_id": farm_unit_id,
                    "species_id": species_id,
                    "recorded_at": recorded_at,
                    "parameter_id": param_id,
                    "numeric_value": r.numeric_value,
                    "unit": unit,
                    "source_type": source_type,
                    "is_simulated": is_simulated,
                    "device_id": device_id,
                    "data_quality": r.data_quality.value,
                    "source_dataset_ref": dataset_ref,
                })

        # Case 2: Single parameter fields
        elif payload.parameter_id and payload.numeric_value is not None and payload.unit:
            param_id = payload.parameter_id.strip().lower()
            unit = payload.unit.strip()
            if param_id == "air_quality_index" and not is_simulated:
                if "ppm" in unit.lower():
                    raise ValueError(
                        "MQ-135 raw ADC cannot be stored as ppm without chemical calibration; use unit='index'."
                    )
                if payload.numeric_value < 0.0 or payload.numeric_value > 4095.0:
                    raise ValueError(
                        f"MQ-135 raw ADC reading {payload.numeric_value} out of valid 12-bit ESP32 ADC range (0-4095)."
                    )
            if param_id in ("nitrogen_mg_kg", "phosphorus_mg_kg", "potassium_mg_kg") and not is_simulated:
                if payload.numeric_value < settings.NPK_MIN_MG_KG or payload.numeric_value > settings.NPK_MAX_MG_KG:
                    raise ValueError(
                        f"{param_id} hardware reading {payload.numeric_value} out of configured probe range "
                        f"({settings.NPK_MIN_MG_KG}-{settings.NPK_MAX_MG_KG} mg/kg)."
                    )
                if unit.lower() != "mg/kg":
                    warnings.append(f"Normalized NPK unit expectation is mg/kg; received '{unit}' for {param_id}.")

            records_to_insert.append({
                "farm_unit_id": farm_unit_id,
                "species_id": species_id,
                "recorded_at": recorded_at,
                "parameter_id": param_id,
                "numeric_value": payload.numeric_value,
                "unit": unit,
                "source_type": source_type,
                "is_simulated": is_simulated,
                "device_id": device_id,
                "data_quality": payload.data_quality.value,
                "source_dataset_ref": dataset_ref,
            })

        if not records_to_insert:
            return [], warnings

        saved = self.telemetry_repo.save_readings(records_to_insert)
        return saved, warnings
