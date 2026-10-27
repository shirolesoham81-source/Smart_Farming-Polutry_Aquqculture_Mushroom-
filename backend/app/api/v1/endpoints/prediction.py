"""
Prediction & AI Evaluation Endpoints
Routes sensory parameters to domain-specific trained scikit-learn models or explainable bioclimatic rule engines.
Strictly separates ML predictions, rule-based warnings, and unsupported species.
"""
from fastapi import APIRouter, HTTPException, status
from backend.app.schemas.prediction import (
    PredictionEvaluationRequest,
    PredictionEvaluationResponse,
)
from backend.app.schemas.common import APIResponse
from ai.prediction import prediction_engine

router = APIRouter(prefix="/predictions", tags=["AI & Predictions"])


@router.post("/evaluate", response_model=APIResponse[PredictionEvaluationResponse])
def evaluate_prediction(payload: PredictionEvaluationRequest):
    """
    Evaluates telemetry features against domain-specific models or rule engines.
    - Tilapia: aqua_tilapia_health_risk
    - Freshwater Fishpond: aqua_fishpond_degradation
    - Broiler Chicken: poultry_broiler_heat_stress
    - Mushrooms: mushroom_environmental_suitability (Rule Engine)
    - Others: Returns clear 'model_unavailable' status with scientific justification.
    """
    try:
        eval_result = prediction_engine.evaluate(
            domain=payload.domain,
            species_id=payload.species_id,
            features=payload.features,
            farm_unit_id=payload.farm_unit_id,
            timestamp=payload.timestamp,
            is_simulated=payload.is_simulated,
        )

        response_data = PredictionEvaluationResponse.model_validate(eval_result)

        return APIResponse(
            success=True,
            message=response_data.status_message or "Evaluation completed successfully",
            data=response_data,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference evaluation failed: {type(e).__name__}",
        )
