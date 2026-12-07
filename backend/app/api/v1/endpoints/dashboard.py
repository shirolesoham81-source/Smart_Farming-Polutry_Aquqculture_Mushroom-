"""
Dashboard Summary Endpoint
Returns database-backed metrics counts, farm units overview, and recent sensor telemetry.
Serves data for future Chart.js dashboard integration without building UI components in Phase 2.
"""
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.core.database import get_db, check_database_connection
from backend.app.schemas.dashboard import (
    DashboardSummaryResponse, DashboardCounts, FarmUnitOverview
)
from backend.app.schemas.common import APIResponse
from backend.app.repositories.telemetry_repository import TelemetryRepository
from backend.app.repositories.species_repository import STATIC_SPECIES_REGISTRY
from backend.app.services.simulation_service import prototype_simulation_service
from backend.app.services.alert_service import AlertService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

STATIC_FARM_UNITS = [
    {
        "id": 1,
        "unit_identifier": "pond_alpha_eluru_01",
        "name": "Eluru Demonstration Pond 1",
        "domain_code": "aquaculture",
        "current_species_id": "rohu",
        "current_species_name": "Rohu (Labeo rohita)",
        "is_active": True,
    },
    {
        "id": 2,
        "unit_identifier": "poultry_shed_b1_pune",
        "name": "Pune Commercial Broiler Shed 1",
        "domain_code": "poultry",
        "current_species_id": "broiler_chicken",
        "current_species_name": "Broiler Chicken (Gallus gallus domesticus)",
        "is_active": True,
    },
    {
        "id": 3,
        "unit_identifier": "mushroom_tunnel_solan_01",
        "name": "Solan Climate Grow Room 1",
        "domain_code": "mushroom",
        "current_species_id": "oyster_mushroom",
        "current_species_name": "Oyster Mushroom (Pleurotus ostreatus)",
        "is_active": True,
    },
]


@router.get("/summary", response_model=APIResponse[DashboardSummaryResponse])
def get_dashboard_summary(db: Optional[Session] = Depends(get_db)):
    repo = TelemetryRepository(db)
    counts_dict = repo.get_summary_counts()
    is_connected, _ = check_database_connection()

    db_status_str = "connected" if is_connected else "disconnected (serving resilient cache)"

    # Build farm units summary with hardware-first + prototype priority
    ambient_proxy = repo.get_latest_fresh_dht11()
    farm_units_list = []
    for u in STATIC_FARM_UNITS:
        raw_unit_latest = repo.get_latest(farm_unit_id=u["id"], species_id=u["current_species_id"])
        unit_latest = prototype_simulation_service.apply_hardware_first_priority(
            raw_unit_latest,
            farm_unit_id=u["id"],
            species_id=u["current_species_id"],
            ambient_proxy_temp=ambient_proxy if u["domain_code"] == "aquaculture" else None,
        )
        farm_units_list.append(
            FarmUnitOverview(
                id=u["id"],
                unit_identifier=u["unit_identifier"],
                name=u["name"],
                domain_code=u["domain_code"],
                current_species_id=u["current_species_id"],
                current_species_name=u["current_species_name"],
                is_active=u["is_active"],
                latest_metrics=unit_latest,
            )
        )

    # All latest persisted readings for Recent Telemetry table
    all_latest = repo.get_latest()
    active_alerts, _ = AlertService(db).list_alerts(status="active", limit=5)

    summary = DashboardSummaryResponse(
        database_status=db_status_str,
        counts=DashboardCounts(**counts_dict),
        farm_units=farm_units_list,
        recent_telemetry=all_latest[:20],
        recent_alerts=active_alerts,
    )

    return APIResponse(
        success=True,
        message="Retrieved dashboard summary statistics and active units",
        data=summary,
    )
