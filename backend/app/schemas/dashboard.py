from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from backend.app.schemas.telemetry import LatestTelemetryItem
from backend.app.schemas.alert import AlertItem


class DashboardCounts(BaseModel):
    total_domains: int = 0
    total_species: int = 0
    total_farm_units: int = 0
    total_devices: int = 0
    total_telemetry_readings: int = 0
    simulated_readings_count: int = 0
    active_alerts_count: int = 0


class FarmUnitOverview(BaseModel):
    id: int
    unit_identifier: str
    name: str
    domain_code: str
    current_species_id: Optional[str] = None
    current_species_name: Optional[str] = None
    is_active: bool = True
    latest_metrics: List[LatestTelemetryItem] = Field(default_factory=list)


class DashboardSummaryResponse(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    database_status: str
    counts: DashboardCounts
    farm_units: List[FarmUnitOverview] = Field(default_factory=list)
    recent_telemetry: List[LatestTelemetryItem] = Field(default_factory=list)
    recent_alerts: List[AlertItem] = Field(default_factory=list)
