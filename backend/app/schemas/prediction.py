"""
Pydantic Schemas for AI Predictions & Risk Inference API
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field, field_validator


class PredictionWarningItem(BaseModel):
    parameter: str
    observed_value: Optional[float] = None
    unit: Optional[str] = None
    severity: str = "caution"
    condition: str
    recommended_range: Optional[str] = None
    action: str
    provenance: Optional[str] = "ICAR Directorate of Mushroom Research (DMR) / Literature Standard"

    model_config = ConfigDict(from_attributes=True)


class PredictionEvaluationRequest(BaseModel):
    domain: str = Field(..., description="Farming domain: aquaculture, poultry, mushroom")
    species_id: str = Field(..., description="Registered species slug (e.g. tilapia, broiler_chicken, oyster_mushroom)")
    farm_unit_id: Optional[int] = Field(None, description="Optional farm unit identifier")
    timestamp: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc), description="Measurement timestamp")
    is_simulated: bool = Field(default=False, description="Flag indicating if inputs are simulated")
    features: Dict[str, Any] = Field(..., description="Key-value mapping of sensor parameter names and numeric or categorical values")

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, v: str) -> str:
        clean = v.strip().lower()
        if clean not in ["aquaculture", "poultry", "mushroom"]:
            raise ValueError(f"Domain must be one of: aquaculture, poultry, mushroom. Received: {v}")
        return clean

    @field_validator("species_id")
    @classmethod
    def validate_species(cls, v: str) -> str:
        clean = v.strip().lower()
        if not clean:
            raise ValueError("species_id cannot be blank.")
        return clean


class PredictionEvaluationResponse(BaseModel):
    evaluated_at: datetime
    domain: str
    species_id: str
    farm_unit_id: Optional[int] = None
    is_demonstration_data: bool = False
    evaluation_type: str = Field(..., description="Evaluation category: ml_model, rule_engine, direct_formula, model_unavailable, insufficient_features")
    method_type: Optional[str] = Field(None, description="Assessment methodology: trained_ml, direct_formula, rule_based, threshold_demo, unavailable")
    evaluation_status: Optional[str] = Field("evaluated", description="Evaluation status: evaluated, demonstration_only, provisional, unavailable, insufficient_features")
    parameters_used: List[str] = Field(default_factory=list, description="Sensor parameters actually utilized in this evaluation")
    model_id: Optional[str] = None
    model_version: Optional[str] = None
    prediction_label: Optional[str] = None
    risk_level: str = "normal"
    evaluation_score: Optional[float] = None
    warnings: List[PredictionWarningItem] = Field(default_factory=list)
    limitations: Optional[str] = None
    missing_features: List[str] = Field(default_factory=list)
    status_message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
