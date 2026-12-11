from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class WeatherLogResponse(BaseModel):
    id: Optional[int] = None
    farm_unit_id: Optional[int] = None
    recorded_at: datetime
    source_provider: str = Field(..., description="Provider name (e.g. mock_weather_service, open-meteo)")
    is_mock: bool = Field(default=True, description="Explicit mock flag")
    ambient_temperature_c: float
    relative_humidity_pct: float
    atmospheric_pressure_hpa: Optional[float] = None
    precipitation_rate_mm_h: float = 0.0
    precipitation_probability_pct: Optional[float] = None
    wind_speed_m_s: Optional[float] = None
    wind_direction_deg: Optional[int] = None
    solar_radiation_w_m2: Optional[float] = None
    weather_condition: str = "Clear"
    forecast_summary: Optional[str] = None
    is_stale: bool = Field(default=False, description="Flag indicating if cached weather exceeds fresh threshold")
    cache_age_seconds: Optional[float] = Field(default=None, description="Age of cached weather observation in seconds")

    model_config = ConfigDict(from_attributes=True)
