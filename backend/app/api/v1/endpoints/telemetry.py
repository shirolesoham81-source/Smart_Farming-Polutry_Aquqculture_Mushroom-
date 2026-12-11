"""
Telemetry Ingestion & Retrieval Endpoints
Ingests ESP32 and simulator sensor readings into parameter-centric timeseries tables.
Provides latest-reading status queries filtered by farm unit and species.
"""
from typing import List, Optional, Dict, Any
import os
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Header, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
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
from backend.app.services.simulation_service import prototype_simulation_service
from backend.app.services.alert_service import AlertService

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

        # Evaluate threshold alerts on ingested readings
        try:
            alert_service = AlertService(db)
            for rec in saved_records:
                src_str = rec.source_type.value if hasattr(rec.source_type, "value") else str(rec.source_type)
                alert_service.evaluate_telemetry_reading(
                    farm_unit_id=rec.farm_unit_id,
                    species_id=rec.species_id,
                    parameter_id=rec.parameter_id,
                    numeric_value=float(rec.numeric_value),
                    unit=rec.unit,
                    source_type=src_str,
                    is_simulated=rec.is_simulated,
                    recorded_at=rec.recorded_at,
                )
        except Exception:
            pass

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
    demo_mode: Optional[bool] = Query(None, description="Optional override for prototype demonstration mode"),
    db: Optional[Session] = Depends(get_db),
):
    """
    Retrieves the most recent recorded reading for each distinct parameter.
    Enforces the hardware-first data priority:
    - Fresh physical hardware readings take priority.
    - If hardware is missing/stale and Demo Mode is ON: provides dynamic prototype simulated readings.
    - If hardware is missing/stale and Demo Mode is OFF: reports unavailable without fabrication.
    """
    repo = TelemetryRepository(db)
    raw_latest: List[LatestTelemetryItem] = repo.get_latest(
        farm_unit_id=farm_unit_id, species_id=species_id
    )

    # Determine whether demo mode should be applied
    is_demo = demo_mode if demo_mode is not None else prototype_simulation_service.is_demo_mode()
    
    if farm_unit_id is not None or species_id is not None:
        # Standardize and apply priority for the requested context
        # Temporarily set demo mode for this call if overridden
        old_state = prototype_simulation_service.is_demo_mode()
        if demo_mode is not None:
            prototype_simulation_service.set_demo_mode(demo_mode)
        try:
            domain_hint = prototype_simulation_service.get_domain_for_species(species_id)
            ambient_proxy = None
            if domain_hint == "aquaculture" or farm_unit_id == 1:
                ambient_proxy = repo.get_latest_fresh_dht11()
            latest_items = prototype_simulation_service.apply_hardware_first_priority(
                raw_latest,
                farm_unit_id=farm_unit_id,
                species_id=species_id,
                ambient_proxy_temp=ambient_proxy,
            )
        finally:
            if demo_mode is not None:
                prototype_simulation_service.set_demo_mode(old_state)
    else:
        latest_items = raw_latest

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


@router.get("/hardware-status", response_model=APIResponse[Dict[str, Any]])
def get_hardware_status(db: Optional[Session] = Depends(get_db)):
    """
    Returns real-time connection status and inventory of physical ESP32 sensors.
    Reports active physical streaming sensors, unconnected sensors (DS18B20),
    and unavailable parameters with scientific provenance and staleness tracking.
    """
    now = datetime.now(timezone.utc)
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
    status_file = os.path.join(base_dir, "scripts", "hardware_status.json")
    bridge_info = {}
    if os.path.exists(status_file):
        try:
            with open(status_file, "r", encoding="utf-8") as f:
                bridge_info = json.load(f)
        except Exception:
            pass

    # Look for latest hardware readings
    hw_readings = []
    if db is not None:
        try:
            from backend.app.models.telemetry import TelemetryReading
            hw_readings = db.query(TelemetryReading).filter(
                TelemetryReading.source_type == "hardware",
                TelemetryReading.is_simulated == False,
            ).order_by(desc(TelemetryReading.recorded_at), desc(TelemetryReading.id)).limit(10).all()
        except Exception:
            pass

    if not hw_readings:
        from backend.app.repositories.telemetry_repository import _IN_MEMORY_TELEMETRY
        hw_readings = [
            r for r in _IN_MEMORY_TELEMETRY
            if str(r.get("source_type", "")).lower() == "hardware" and not r.get("is_simulated", True)
        ]

    latest_rec_time = None
    age_seconds = None
    is_streaming = False

    if hw_readings:
        rec_val = hw_readings[0].recorded_at if hasattr(hw_readings[0], "recorded_at") else hw_readings[0].get("recorded_at")
        if rec_val:
            if isinstance(rec_val, str):
                try:
                    rec_val = datetime.fromisoformat(rec_val)
                except Exception:
                    pass
            if isinstance(rec_val, datetime):
                if rec_val.tzinfo is None:
                    rec_val = rec_val.replace(tzinfo=timezone.utc)
                latest_rec_time = rec_val.isoformat()
                age_seconds = int((now - rec_val).total_seconds())
                is_streaming = age_seconds <= 180

    # Determine node connectivity label
    if is_streaming and age_seconds is not None and age_seconds <= 30:
        node_status = "STREAMING"
    elif is_streaming:
        node_status = "ONLINE"
    elif latest_rec_time is not None:
        node_status = "STALE"
    else:
        node_status = "DISCONNECTED"

    ds_live = bool((bridge_info.get("last_raw_cycle") or {}).get("ds18b20_detected")) and is_streaming
    active_hw = [
        {
            "id": "indoor_temperature",
            "name": "DHT11 Ambient Temperature",
            "pin": "GPIO 4",
            "unit": "°C",
            "status": "ACTIVE" if is_streaming else "IDLE",
        },
        {
            "id": "relative_humidity",
            "name": "DHT11 Relative Humidity",
            "pin": "GPIO 4",
            "unit": "%",
            "status": "ACTIVE" if is_streaming else "IDLE",
        },
        {
            "id": "substrate_moisture_index",
            "name": "Capacitive / Resistive Soil Moisture",
            "pin": "GPIO 34 (ADC1_CH6)",
            "unit": "index",
            "status": "ACTIVE" if is_streaming else "IDLE",
            "note": "Uncalibrated raw ADC index; not volumetric water %",
        },
        {
            "id": "air_quality_index",
            "name": "MQ-135 Gas Sensor",
            "pin": "GPIO 35 (ADC1_CH7 via Divider)",
            "unit": "index",
            "status": "ACTIVE" if is_streaming else "IDLE",
            "note": "Uncalibrated raw ADC gas index; not gas-specific ppm",
        },
    ]
    unconnected_hw = []
    if ds_live:
        active_hw.append(
            {
                "id": "water_temperature",
                "name": "DS18B20 Waterproof Probe",
                "pin": "GPIO 18",
                "unit": "°C",
                "status": "ACTIVE",
            }
        )
    else:
        unconnected_hw.append(
            {
                "id": "water_temperature",
                "name": "DS18B20 Waterproof Probe",
                "pin": "GPIO 18",
                "unit": "°C",
                "status": "NOT_CONNECTED",
                "reason": "Available but not connected; requires 4.7k-ohm pull-up resistor circuit (using DHT11 Ambient Temperature Proxy in Demo ON)",
            }
        )

    data = {
        "node_status": node_status,
        "is_streaming": is_streaming,
        "com_port": bridge_info.get("port") or "COM3 (USB)",
        "last_seen_at": latest_rec_time,
        "age_seconds": age_seconds,
        "active_hardware_sensors": active_hw,
        "unconnected_hardware_sensors": unconnected_hw,
        "unavailable_domain_sensors": [
            {"id": "dissolved_oxygen", "domain": "aquaculture", "reason": "Optical/Galvanic DO probe not physically installed"},
            {"id": "ph_level", "domain": "aquaculture", "reason": "pH glass electrode probe not physically installed"},
            {"id": "turbidity_ntu", "domain": "aquaculture", "reason": "Optical turbidity sensor not physically installed"},
            {"id": "ammonia_mg_l", "domain": "aquaculture", "reason": "Electrochemical TAN/ISE sensor not physically installed"},
            {"id": "ammonia_ppm", "domain": "poultry", "reason": "Calibrated poultry ammonia gas sensor not physically installed"},
            {"id": "co2_ppm", "domain": "mushroom", "reason": "NDIR CO2 sensor not physically installed"},
        ],
        "bridge_details": bridge_info,
    }

    return APIResponse(
        success=True,
        message=f"ESP32 Hardware status: {node_status}",
        data=data,
    )

