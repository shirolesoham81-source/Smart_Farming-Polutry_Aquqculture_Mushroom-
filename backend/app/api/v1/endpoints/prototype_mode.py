"""
Prototype Demonstration Mode Management Endpoints
Allows querying and toggling the global Prototype Demonstration Mode.
"""
from fastapi import APIRouter
from pydantic import BaseModel, Field
from backend.app.schemas.common import APIResponse
from backend.app.services.simulation_service import prototype_simulation_service, PROTOTYPE_DEMO_BASELINES

router = APIRouter(prefix="/prototype-mode", tags=["Prototype Demonstration Mode"])


class PrototypeModeStatus(BaseModel):
    enabled: bool = Field(..., description="Whether Prototype Demonstration Mode is active")
    description: str = Field(..., description="Operating mode explanation")
    starting_baselines: dict = Field(default_factory=dict, description="Demonstration baseline values")


class PrototypeModeTogglePayload(BaseModel):
    enabled: bool = Field(..., description="Desired Prototype Demonstration Mode state")


@router.get("", response_model=APIResponse[PrototypeModeStatus])
def get_prototype_mode_status():
    """
    Returns the current status of Prototype Demonstration Mode.
    When enabled, simulated readings populate unavailable physical sensors.
    When disabled, unavailable physical sensors report as 'Unavailable'.
    """
    enabled = prototype_simulation_service.is_demo_mode()
    desc = (
        "Prototype Mode is ACTIVE: Representative dynamic simulated readings are provided "
        "for uninstalled physical sensors to support prototype demonstration."
        if enabled
        else "Prototype Mode is INACTIVE: Strict hardware-only monitoring. Uninstalled sensors display as Unavailable."
    )
    status_data = PrototypeModeStatus(
        enabled=enabled,
        description=desc,
        starting_baselines=PROTOTYPE_DEMO_BASELINES,
    )
    return APIResponse(
        success=True,
        message=f"Prototype Mode is currently {'ON' if enabled else 'OFF'}",
        data=status_data,
    )


@router.post("/toggle", response_model=APIResponse[PrototypeModeStatus])
def toggle_prototype_mode(payload: PrototypeModeTogglePayload):
    """
    Toggles Prototype Demonstration Mode ON or OFF.
    """
    prototype_simulation_service.set_demo_mode(payload.enabled)
    enabled = prototype_simulation_service.is_demo_mode()
    desc = (
        "Prototype Mode is ACTIVE: Representative dynamic simulated readings are provided "
        "for uninstalled physical sensors to support prototype demonstration."
        if enabled
        else "Prototype Mode is INACTIVE: Strict hardware-only monitoring. Uninstalled sensors display as Unavailable."
    )
    status_data = PrototypeModeStatus(
        enabled=enabled,
        description=desc,
        starting_baselines=PROTOTYPE_DEMO_BASELINES,
    )
    return APIResponse(
        success=True,
        message=f"Prototype Demonstration Mode set to {'ON' if enabled else 'OFF'}",
        data=status_data,
    )

