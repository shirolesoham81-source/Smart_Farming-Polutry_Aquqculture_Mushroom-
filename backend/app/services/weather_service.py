"""
Weather Intelligence Service
Provides microclimate meteorological data for farm locations.
Integrates live Open-Meteo REST API when WEATHER_MOCK_MODE is False.
Provides resilient deterministic mock fallback for offline development and testing.
Outdoor weather data is strictly segregated from indoor/water measurements.
"""
from typing import Optional, Dict, Any, Tuple
from datetime import datetime, timezone
import math
import random
import json
import logging
import urllib.request
import urllib.error

from backend.app.core.config import settings
from backend.app.schemas.weather import WeatherLogResponse

logger = logging.getLogger("uvicorn.error")

# Standard WMO Weather Interpretation Codes (WW) mapping
WMO_WEATHER_CODE_MAP = {
    0: "Clear Sky",
    1: "Mainly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing Rime Fog",
    51: "Light Drizzle",
    53: "Moderate Drizzle",
    55: "Dense Drizzle",
    61: "Slight Rain",
    63: "Moderate Rain",
    65: "Heavy Rain",
    71: "Slight Snow Fall",
    73: "Moderate Snow Fall",
    75: "Heavy Snow Fall",
    80: "Slight Rain Showers",
    81: "Moderate Rain Showers",
    82: "Violent Rain Showers",
    95: "Thunderstorm",
    96: "Thunderstorm with Slight Hail",
    99: "Thunderstorm with Heavy Hail",
}

# In-memory weather cache: {(lat_rounded, lon_rounded): (WeatherLogResponse, timestamp)}
_WEATHER_CACHE: Dict[Tuple[float, float], Tuple[WeatherLogResponse, float]] = {}


class WeatherService:
    def __init__(self, mock_mode: bool = True):
        self.mock_mode = mock_mode

    def get_current_weather(
        self,
        latitude: float = 16.7107,
        longitude: float = 81.0952,
        location_name: Optional[str] = None,
        farm_unit_id: Optional[int] = None,
        force_mock: Optional[bool] = None,
    ) -> WeatherLogResponse:
        """
        Retrieves current outdoor weather conditions.
        If mock_mode is False, fetches live meteorological observations from Open-Meteo.
        Gracefully falls back to deterministic mock weather if offline, timed out, or invalid.
        """
        # Validate coordinates boundaries
        if not (-90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0):
            logger.warning(f"Invalid coordinates ({latitude}, {longitude}); using default farm location.")
            latitude = settings.DEFAULT_FARM_LATITUDE
            longitude = settings.DEFAULT_FARM_LONGITUDE

        use_mock = force_mock if force_mock is not None else (self.mock_mode or settings.WEATHER_MOCK_MODE)
        if use_mock:
            return self._generate_mock_weather(latitude, longitude, farm_unit_id)

        # Check Cache
        cache_key = (round(latitude, 3), round(longitude, 3))
        now_ts = datetime.now(timezone.utc).timestamp()
        if cache_key in _WEATHER_CACHE:
            cached_resp, cached_at = _WEATHER_CACHE[cache_key]
            age = now_ts - cached_at
            if age < settings.WEATHER_CACHE_TTL_SECONDS:
                cached_copy = cached_resp.model_copy()
                cached_copy.cache_age_seconds = round(age, 1)
                cached_copy.is_stale = age > (settings.WEATHER_CACHE_TTL_SECONDS * 0.75)
                return cached_copy

        # Fetch Live Open-Meteo REST API
        try:
            live_weather = self._fetch_open_meteo(latitude, longitude, farm_unit_id)
            live_weather.cache_age_seconds = 0.0
            live_weather.is_stale = False
            _WEATHER_CACHE[cache_key] = (live_weather, now_ts)
            return live_weather
        except Exception as e:
            logger.warning(f"Open-Meteo live weather fetch failed ({type(e).__name__}: {e}). Falling back to mock weather.")
            fallback = self._generate_mock_weather(latitude, longitude, farm_unit_id)
            fallback.cache_age_seconds = 0.0
            fallback.is_stale = False
            fallback.forecast_summary = f"Live Open-Meteo unavailable ({type(e).__name__}). Operating with resilient offline mock weather."
            return fallback

    def _fetch_open_meteo(
        self, latitude: float, longitude: float, farm_unit_id: Optional[int] = None
    ) -> WeatherLogResponse:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={latitude}&longitude={longitude}&"
            f"current=temperature_2m,relative_humidity_2m,surface_pressure,precipitation,"
            f"wind_speed_10m,wind_direction_10m,weather_code&hourly=precipitation_probability&forecast_days=1&timezone=auto"
        )
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "SmartFarmIoTMonitoring/2.0 (AcademicResearch)"},
        )
        with urllib.request.urlopen(req, timeout=4.0) as response:
            if response.status != 200:
                raise urllib.error.HTTPError(url, response.status, "Non-200 response from Open-Meteo", response.headers, None)
            data = json.loads(response.read().decode("utf-8"))

        current = data.get("current", {})
        hourly_probs = (data.get("hourly") or {}).get("precipitation_probability") or []
        rain_prob = float(hourly_probs[0]) if hourly_probs and hourly_probs[0] is not None else None
        code = current.get("weather_code", 0)
        condition = WMO_WEATHER_CODE_MAP.get(code, "Clear")
        now = datetime.now(timezone.utc)

        return WeatherLogResponse(
            farm_unit_id=farm_unit_id,
            recorded_at=now,
            source_provider="open-meteo",
            is_mock=False,
            ambient_temperature_c=float(current.get("temperature_2m", 25.0)),
            relative_humidity_pct=float(current.get("relative_humidity_2m", 60.0)),
            atmospheric_pressure_hpa=float(current.get("surface_pressure", 1013.25)),
            precipitation_rate_mm_h=float(current.get("precipitation", 0.0)),
            precipitation_probability_pct=rain_prob,
            wind_speed_m_s=float(current.get("wind_speed_10m", 2.0)),
            wind_direction_deg=int(current.get("wind_direction_10m", 180)),
            solar_radiation_w_m2=None,
            weather_condition=condition,
            forecast_summary="Live Open-Meteo observation. High-resolution satellite/surface assimilation model.",
        )

    def _generate_mock_weather(
        self, latitude: float, longitude: float, farm_unit_id: Optional[int] = None
    ) -> WeatherLogResponse:
        """
        Generates physically plausible outdoor meteorological variables.
        Simulates diurnal temperature and humidity oscillations based on time of day.
        """
        now = datetime.now(timezone.utc)
        hour = now.hour + (now.minute / 60.0)

        # Diurnal thermal curve peaking around 14:00 UTC/local
        base_temp = 28.0
        temp_amplitude = 6.0
        thermal_cycle = math.sin((hour - 8.0) * (math.pi / 12.0))
        ambient_temp = round(base_temp + (temp_amplitude * thermal_cycle) + random.gauss(0, 0.4), 2)

        # Inverse humidity cycle (cooler night = higher RH, warmer afternoon = lower RH)
        base_rh = 65.0
        rh_amplitude = 18.0
        humidity_pct = round(max(30.0, min(95.0, base_rh - (rh_amplitude * thermal_cycle) + random.gauss(0, 1.2))), 1)

        # Barometric pressure standard sea level (around 1012 hPa) with slight random noise
        pressure_hpa = round(1013.25 + random.gauss(0, 1.5), 1)

        # Light precipitation simulation (mostly 0.0 with occasional rain)
        is_raining = random.random() < 0.10
        rain_rate = round(random.uniform(0.5, 4.2), 2) if is_raining else 0.0

        # Wind speed & solar radiation
        wind_speed = round(max(0.5, random.uniform(1.2, 4.8)), 1)
        wind_dir = random.choice([45, 90, 135, 180, 225, 270, 315])
        solar_rad = round(max(0.0, 750.0 * max(0.0, thermal_cycle) + random.gauss(0, 20.0)), 1)

        condition = "Clear"
        if is_raining:
            condition = "Light Rain"
        elif humidity_pct > 80.0:
            condition = "Partly Cloudy"
        elif hour < 6.0 or hour > 19.0:
            condition = "Clear Night"

        return WeatherLogResponse(
            farm_unit_id=farm_unit_id,
            recorded_at=now,
            source_provider="mock_weather_service",
            is_mock=True,
            ambient_temperature_c=ambient_temp,
            relative_humidity_pct=humidity_pct,
            atmospheric_pressure_hpa=pressure_hpa,
            precipitation_rate_mm_h=rain_rate,
            wind_speed_m_s=wind_speed,
            wind_direction_deg=wind_dir,
            solar_radiation_w_m2=solar_rad,
            weather_condition=condition,
            is_stale=False,
            cache_age_seconds=0.0,
            forecast_summary="Development mock weather. Outdoor environmental conditions segregated from farm sensors.",
        )

    def compute_microclimate_differential(
        self,
        indoor_temp: Optional[float],
        indoor_rh: Optional[float],
        weather: Optional[WeatherLogResponse] = None,
        outdoor_weather: Optional[WeatherLogResponse] = None,
    ) -> Dict[str, Any]:
        """
        Analyzes the thermodynamic gradient between outdoor meteorological conditions
        and indoor/enclosed farm microclimates.
        """
        w = outdoor_weather or weather
        if w is None:
            w = self.get_current_weather()

        analysis = {
            "indoor_temp_c": indoor_temp,
            "outdoor_temperature_c": w.ambient_temperature_c,
            "outdoor_temp_c": w.ambient_temperature_c,
            "outdoor_humidity_pct": w.relative_humidity_pct,
            "outdoor_rh_pct": w.relative_humidity_pct,
            "indoor_rh_pct": indoor_rh,
            "is_live_weather": not w.is_mock,
            "temperature_differential_c": None,
            "temp_differential_c": None,
            "humidity_differential_pct": None,
            "rh_differential_pct": None,
            "cooling_potential": "unknown",
            "cooling_status": "Neutral thermodynamic gradient",
            "ventilation_recommendation": "Maintain standard operational envelope",
        }

        if indoor_temp is not None:
            delta_t = round(indoor_temp - w.ambient_temperature_c, 2)
            analysis["temperature_differential_c"] = delta_t
            analysis["temp_differential_c"] = delta_t
            if delta_t > 3.0:
                analysis["cooling_potential"] = "high_passive"
                analysis["cooling_status"] = "Indoor is warmer than outdoor"
                analysis["ventilation_recommendation"] = "Outdoor air is cooler; increase passive/mechanical ventilation."
            elif delta_t < -3.0:
                analysis["cooling_potential"] = "low_passive"
                analysis["cooling_status"] = "Indoor is cooler than outdoor"
                analysis["ventilation_recommendation"] = "Outdoor air is hotter; minimize unconditioned air intake."
            else:
                analysis["cooling_potential"] = "neutral"
                analysis["cooling_status"] = "Indoor and outdoor temperatures are balanced"

        if indoor_rh is not None:
            delta_rh = round(indoor_rh - w.relative_humidity_pct, 1)
            analysis["humidity_differential_pct"] = delta_rh
            analysis["rh_differential_pct"] = delta_rh

        return analysis


weather_service = WeatherService(mock_mode=settings.WEATHER_MOCK_MODE)

