"""
Alert Schemas for Agrisense AI
Defines request and response validation models for smart alert lifecycle management.
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertStatus(str, Enum):
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class AlertItem(BaseModel):
    id: int
    farm_unit_id: int
    species_id: str
    domain_code: str
    parameter_id: str
    parameter_name: str
    title: str
    severity: AlertSeverity
    status: AlertStatus
    observed_value: float
    threshold_limit: float
    unit: str
    condition_type: str  # 'low' or 'high'
    message: str
    reason: str
    impact: str
    action: str
    triggered_at: datetime
    is_acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    is_resolved: bool = False
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    source_type: str = "simulation"
    is_simulated: bool = True
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AlertSummaryResponse(BaseModel):
    total_active: int = 0
    critical_count: int = 0
    warning_count: int = 0
    info_count: int = 0
    acknowledged_count: int = 0
    resolved_count: int = 0
    hardware_generated_count: int = 0
    prototype_generated_count: int = 0
    by_domain: Dict[str, int] = Field(default_factory=dict)


class AlertListResponse(BaseModel):
    total: int
    alerts: List[AlertItem] = Field(default_factory=list)
    summary: AlertSummaryResponse


class AlertActionRequest(BaseModel):
    actor: str = Field(default="Farm Operator", description="Name or role of person taking action")
    note: Optional[str] = Field(default=None, description="Optional note or comment regarding the action")

