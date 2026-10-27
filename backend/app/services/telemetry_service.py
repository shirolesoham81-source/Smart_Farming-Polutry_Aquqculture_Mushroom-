"""
Telemetry Service
Coordinates ingestion, validation, parameter normalization, and persistence.
"""
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from backend.app.schemas.telemetry import TelemetryIngestPayload, TelemetryRecordResponse
from backend.app.repositories.telemetry_repository import TelemetryRepository
from backend.app.repositories.species_repository import SpeciesRepository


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
