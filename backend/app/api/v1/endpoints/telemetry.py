"""
Telemetry Ingestion & Retrieval Endpoints
Ingests ESP32 and simulator sensor readings into parameter-centric timeseries tables.
Provides latest-reading status queries filtered by farm unit and species.
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Header, status
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.schemas.telemetry import (
    TelemetryIngestPayload, TelemetryRecordResponse,
    LatestTelemetryResponse, LatestTelemetryItem,
    TelemetryHistoryResponse
)
from backend.app.schemas.common import APIResponse
from backend.app.services.telemetry_service import TelemetryService
from backend.app.repositories.telemetry_repository import TelemetryRepository

router = APIRouter(prefix="/telemetry", tags=["Telemetry"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=APIResponse[List[TelemetryRecordResponse]])
def ingest_telemetry(
    payload: TelemetryIngestPayload,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    db: Optional[Session] = Depends(get_db),
):
    """
    Ingests IoT telemetry or simulated sensor readings.
    Supports single parameter metrics or batch reading payloads.
    Enforces strict Pydantic validation, explicit units, simulation tracking, and API key authentication.
    """
    # Security: If X-API-Key is provided, validate it strictly
    if x_api_key is not None:
        if x_api_key.strip() != settings.IOT_INGEST_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized: Invalid IoT Ingestion API Key."
            )
    elif settings.REQUIRE_INGEST_AUTH or (settings.APP_ENV == "production" and not payload.is_simulated):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: Missing X-API-Key header for telemetry ingestion."
        )

    service = TelemetryService(db)
    try:
        saved_records, warnings = service.process_telemetry_payload(payload)
        msg = f"Successfully ingested {len(saved_records)} sensor readings."
        if warnings:
            msg += f" Warnings: {'; '.join(warnings)}"

        return APIResponse(
            success=True,
            message=msg,
            data=saved_records,
        )
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(ve))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Telemetry processing failed: {type(e).__name__}",
        )


@router.get("/latest", response_model=APIResponse[LatestTelemetryResponse])
def get_latest_telemetry(
    farm_unit_id: Optional[int] = Query(None, description="Filter by farm unit ID"),
    species_id: Optional[str] = Query(None, description="Filter by species slug (e.g. rohu, broiler_chicken)"),
    db: Optional[Session] = Depends(get_db),
):
    """
    Retrieves the most recent recorded reading for each distinct parameter.
    Allows filtering by operational farm unit and species.
    """
    repo = TelemetryRepository(db)
    latest_items: List[LatestTelemetryItem] = repo.get_latest(
        farm_unit_id=farm_unit_id, species_id=species_id
    )

    data = LatestTelemetryResponse(
        farm_unit_id=farm_unit_id,
        species_id=species_id,
        total_parameters=len(latest_items),
        readings=latest_items,
    )

    return APIResponse(
        success=True,
        message=f"Retrieved {len(latest_items)} latest parameter readings",
        data=data,
    )


@router.get("/history", response_model=APIResponse[TelemetryHistoryResponse])
def get_telemetry_history(
    farm_unit_id: Optional[int] = Query(None, description="Filter by farm unit ID"),
    species_id: Optional[str] = Query(None, description="Filter by species slug (e.g. rohu, tilapia, broiler_chicken)"),
    parameter_id: Optional[str] = Query(None, description="Filter by parameter identifier (e.g. water_temperature, dissolved_oxygen)"),
    start_time: Optional[datetime] = Query(None, description="ISO-8601 start timestamp filter"),
    end_time: Optional[datetime] = Query(None, description="ISO-8601 end timestamp filter"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum records to return (1-1000)"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    db: Optional[Session] = Depends(get_db),
):
    """
    Retrieves chronological timeseries history of recorded sensor readings.
    Supports filtering by farm unit, species, parameter, and timestamp range.
    """
    if start_time and end_time and start_time > end_time:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="start_time cannot be greater than end_time.",
        )

    repo = TelemetryRepository(db)
    readings, total_count = repo.get_history(
        farm_unit_id=farm_unit_id,
        species_id=species_id,
        parameter_id=parameter_id,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
        offset=offset,
    )

    storage_mode = "persistent_mysql" if db is not None else "ephemeral_memory"
    data = TelemetryHistoryResponse(
        farm_unit_id=farm_unit_id,
        species_id=species_id,
        parameter_id=parameter_id,
        start_time=start_time,
        end_time=end_time,
        total_count=total_count,
        limit=limit,
        offset=offset,
        storage_mode=storage_mode,
        readings=readings,
    )

    return APIResponse(
        success=True,
        message=f"Retrieved {len(readings)} historical telemetry records (total matching: {total_count})",
        data=data,
    )

