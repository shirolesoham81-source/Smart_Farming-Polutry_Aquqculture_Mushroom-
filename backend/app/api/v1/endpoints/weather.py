"""
Weather Intelligence Endpoints
Serves meteorological data for farm coordinates.
Uses mock weather provider in development to isolate farm metrics from outdoor climate.
"""
from typing import Optional
from fastapi import APIRouter, Query
from backend.app.schemas.weather import WeatherLogResponse
from backend.app.schemas.common import APIResponse
from backend.app.services.weather_service import weather_service

router = APIRouter(prefix="/weather", tags=["Weather Intelligence"])


@router.get("/current", response_model=APIResponse[WeatherLogResponse])
def get_current_weather(
    latitude: float = Query(16.7107, description="Farm latitude"),
    longitude: float = Query(81.0952, description="Farm longitude"),
    farm_unit_id: Optional[int] = Query(None, description="Optional associated farm unit"),
):
    weather = weather_service.get_current_weather(
        latitude=latitude,
        longitude=longitude,
        farm_unit_id=farm_unit_id,
    )
    provider_label = "offline mock generator" if weather.is_mock else f"live {weather.source_provider}"
    return APIResponse(
        success=True,
        message=f"Current outdoor meteorological observations ({provider_label})",
        data=weather,
    )


@router.get("/differential", response_model=APIResponse[dict])
def get_weather_differential(
    indoor_temp: Optional[float] = Query(None, description="Indoor or pond water temperature in °C"),
    indoor_rh: Optional[float] = Query(None, description="Indoor relative humidity in %"),
    latitude: float = Query(16.7107, description="Farm latitude"),
    longitude: float = Query(81.0952, description="Farm longitude"),
):
    """
    Computes thermodynamic differential between indoor enclosed microclimate and outdoor weather.
    Helps evaluate evaporative cooling, natural ventilation, and heating efficiency.
    """
    weather = weather_service.get_current_weather(latitude=latitude, longitude=longitude)
    diff = weather_service.compute_microclimate_differential(indoor_temp, indoor_rh, weather)
    return APIResponse(
        success=True,
        message="Microclimate thermodynamic gradient evaluated successfully",
        data=diff,
    )
