from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class GrowthStageResponse(BaseModel):
    id: Optional[int] = None
    stage_code: str
    stage_name: str
    stage_order: int
    duration_days_min: Optional[int] = None
    duration_days_max: Optional[int] = None
    temp_min_c: Optional[float] = None
    temp_optimal_c: Optional[float] = None
    temp_max_c: Optional[float] = None
    humidity_or_do_min: Optional[float] = None
    humidity_or_do_optimal: Optional[float] = None
    humidity_or_do_max: Optional[float] = None
    reference_provenance: str
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ThresholdResponse(BaseModel):
    id: Optional[int] = None
    parameter_id: str
    unit: str
    stage_id: Optional[int] = None
    warning_low: Optional[float] = None
    critical_low: Optional[float] = None
    warning_high: Optional[float] = None
    critical_high: Optional[float] = None
    provenance_source: str

    model_config = ConfigDict(from_attributes=True)


class SpeciesSummary(BaseModel):
    id: str
    domain_id: int
    domain_code: Optional[str] = None
    common_name: str
    scientific_name: Optional[str] = None
    primary_purpose: str
    is_core_species: bool = True
    provenance_note: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class SpeciesDetailResponse(SpeciesSummary):
    growth_stages: List[GrowthStageResponse] = Field(default_factory=list)
    available_parameters: List[str] = Field(default_factory=list)
    thresholds: List[ThresholdResponse] = Field(default_factory=list)
    data_availability_status: Optional[str] = None
    verified_dataset_ref: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
