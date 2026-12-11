"""
Alerts REST API Endpoints
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Endpoints:
- GET /api/v1/alerts : List alerts with filtering, searching, and pagination.
- GET /api/v1/alerts/summary : Summary metrics (active, severity, domain, provenance).
- GET /api/v1/alerts/{alert_id} : Detailed single alert lookup.
- POST /api/v1/alerts/{alert_id}/acknowledge : Acknowledge alert.
- POST /api/v1/alerts/{alert_id}/resolve : Resolve alert.
- POST /api/v1/alerts/evaluate : Evaluate arbitrary telemetry reading.
- POST /api/v1/alerts/seed-demo : Seed initial prototype alerts for demonstration.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.schemas.common import APIResponse
from backend.app.schemas.alert import (
    AlertItem, AlertSummaryResponse, AlertListResponse, AlertActionRequest
)
from backend.app.services.alert_service import AlertService

router = APIRouter(prefix="/alerts", tags=["Smart Alerts & Intelligence"])


@router.get("", response_model=APIResponse[AlertListResponse])
def list_alerts(
    domain: Optional[str] = Query(None, description="Filter by domain code (aquaculture, poultry, mushroom)"),
    species_id: Optional[str] = Query(None, description="Filter by species identifier"),
    severity: Optional[str] = Query(None, description="Filter by severity (critical, warning, info)"),
    status: Optional[str] = Query(None, description="Filter by status (active, acknowledged, resolved)"),
    is_simulated: Optional[bool] = Query(None, description="Filter by simulation vs hardware origin"),
    search: Optional[str] = Query(None, description="Free text search in message or parameters"),
    limit: int = Query(50, ge=1, le=200, description="Page limit"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: Optional[Session] = Depends(get_db),
):
    """
    Retrieves filtered smart alerts with complete actionable explanations and pagination.
    """
    service = AlertService(db)
    items, total = service.list_alerts(
        domain=domain,
        species_id=species_id,
        severity=severity,
        status=status,
        is_simulated=is_simulated,
        search=search,
        limit=limit,
        offset=offset,
    )
    summary = service.get_summary()
    data = AlertListResponse(total=total, alerts=items, summary=summary)
    return APIResponse(
        success=True,
        message=f"Retrieved {len(items)} alerts (total matching: {total})",
        data=data,
    )


@router.get("/summary", response_model=APIResponse[AlertSummaryResponse])
def get_alert_summary(db: Optional[Session] = Depends(get_db)):
    """
    Retrieves real-time counts across active, severity, domain, and data origin categories.
    """
    service = AlertService(db)
    summary = service.get_summary()
    return APIResponse(
        success=True,
        message="Retrieved alert summary counts",
        data=summary,
    )


@router.get("/{alert_id}", response_model=APIResponse[AlertItem])
def get_alert_by_id(alert_id: int, db: Optional[Session] = Depends(get_db)):
    """
    Retrieves complete details for a single alert including What, Why, Impact, and Actions.
    """
    service = AlertService(db)
    alert = service.get_alert_by_id(alert_id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert with ID {alert_id} not found",
        )
    return APIResponse(
        success=True,
        message=f"Retrieved alert #{alert_id}",
        data=alert,
    )


@router.post("/{alert_id}/acknowledge", response_model=APIResponse[AlertItem])
def acknowledge_alert(
    alert_id: int,
    payload: AlertActionRequest = AlertActionRequest(),
    db: Optional[Session] = Depends(get_db),
):
    """
    Marks an active alert as acknowledged by the operator.
    """
    service = AlertService(db)
    alert = service.acknowledge_alert(alert_id, actor=payload.actor)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert with ID {alert_id} not found or could not be acknowledged",
        )
    return APIResponse(
        success=True,
        message=f"Alert #{alert_id} successfully acknowledged by {payload.actor}",
        data=alert,
    )


@router.post("/{alert_id}/resolve", response_model=APIResponse[AlertItem])
def resolve_alert(
    alert_id: int,
    payload: AlertActionRequest = AlertActionRequest(),
    db: Optional[Session] = Depends(get_db),
):
    """
    Marks an alert as resolved after corrective action has been performed.
    """
    service = AlertService(db)
    alert = service.resolve_alert(alert_id, actor=payload.actor)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert with ID {alert_id} not found or could not be resolved",
        )
    return APIResponse(
        success=True,
        message=f"Alert #{alert_id} successfully marked as resolved by {payload.actor}",
        data=alert,
    )


@router.post("/seed-demo", response_model=APIResponse[List[AlertItem]])
def seed_demo_alerts(db: Optional[Session] = Depends(get_db)):
    """
    Generates representative prototype alerts for demonstration across all 3 farming domains:
    1. Aquaculture: Low Dissolved Oxygen in Tilapia pond (Critical).
    2. Poultry: Elevated Ammonia in Broiler chicken house (Warning).
    3. Mushroom: Low Relative Humidity desiccation hazard in Oyster mushroom grow room (Critical).
    """
    service = AlertService(db)
    demo_triggers = [
        # 1. Aquaculture: Low DO in Tilapia
        {
            "farm_unit_id": 1,
            "species_id": "tilapia",
            "parameter_id": "dissolved_oxygen",
            "numeric_value": 1.85,
            "unit": "mg/L",
            "source_type": "simulation",
            "is_simulated": True,
        },
        # 2. Poultry: High ammonia in Broiler
        {
            "farm_unit_id": 2,
            "species_id": "broiler_chicken",
            "parameter_id": "ammonia_ppm",
            "numeric_value": 18.5,
            "unit": "ppm",
            "source_type": "simulation",
            "is_simulated": True,
        },
        # 3. Mushroom: Low Relative Humidity in Oyster Mushroom
        {
            "farm_unit_id": 3,
            "species_id": "oyster_mushroom",
            "parameter_id": "relative_humidity",
            "numeric_value": 68.0,
            "unit": "%",
            "source_type": "simulation",
            "is_simulated": True,
        },
    ]

    created = []
    for dt in demo_triggers:
        res = service.evaluate_telemetry_reading(**dt)
        if res:
            created.append(res)

    return APIResponse(
        success=True,
        message=f"Generated {len(created)} representative demonstration alerts across Aquaculture, Poultry, and Mushroom domains",
        data=created,
    )

