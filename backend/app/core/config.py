"""
Application Configuration Module
Reads configuration from environment variables and .env file.
"""
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    APP_NAME: str = "Integrated Smart Agro-Farming System"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    SECRET_KEY: str = "dev-secret-key-smart-farming-2026-local"

    # MySQL 8.0 Database Configuration
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_NAME: str = "smart_farming_db"
    DB_USER: str = "smart_farm_user"
    DB_PASSWORD: str = "SmartFarm@2026Secure"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_RECYCLE: int = 3600
    DATABASE_URL: Optional[str] = None

    # IoT Security & Parameters
    IOT_INGEST_API_KEY: str = "agro-iot-secret-ingest-key-replace-in-production"
    REQUIRE_INGEST_AUTH: bool = False
    ESP32_TELEMETRY_INTERVAL_SECONDS: int = 10
    ESP32_HEARTBEAT_TIMEOUT_SECONDS: int = 60
    TELEMETRY_BATCH_SIZE: int = 50

    # Configurable MQ-135 Prototype Air Quality Index (12-bit ESP32 ADC via 5V->3.3V divider)
    # Note: Uncalibrated broad gas-sensor relative index; NOT calibrated ppm or official CPCB AQI.
    MQ135_ADC_BASELINE_CLEAN: float = 120.0
    MQ135_ADC_FULL_SPAN: float = 600.0
    MQ135_AQI_GOOD_MAX: float = 35.0
    MQ135_AQI_MODERATE_MAX: float = 70.0

    # Configurable Mushroom NPK Substrate Sensor Bounds (mg/kg extractable scale, 0-1999 mg/kg typical RS485 probe)
    # Note: Provisional configurable probe bounds; requires laboratory substrate-extract calibration.
    NPK_MIN_MG_KG: float = 0.0
    NPK_MAX_MG_KG: float = 1999.0
    NPK_N_WARNING_LOW: float = 30.0
    NPK_N_CRITICAL_LOW: float = 10.0
    NPK_N_WARNING_HIGH: float = 250.0
    NPK_N_CRITICAL_HIGH: float = 400.0
    NPK_P_WARNING_LOW: float = 15.0
    NPK_P_CRITICAL_LOW: float = 5.0
    NPK_P_WARNING_HIGH: float = 120.0
    NPK_P_CRITICAL_HIGH: float = 200.0
    NPK_K_WARNING_LOW: float = 40.0
    NPK_K_CRITICAL_LOW: float = 15.0
    NPK_K_WARNING_HIGH: float = 300.0
    NPK_K_CRITICAL_HIGH: float = 500.0

    # Weather Intelligence
    WEATHER_MOCK_MODE: bool = True
    WEATHER_API_PROVIDER: str = "open-meteo"
    WEATHER_API_KEY: str = "mock-key"
    WEATHER_API_BASE_URL: str = "https://api.open-meteo.com/v1/forecast"
    DEFAULT_FARM_LATITUDE: float = 16.7107
    DEFAULT_FARM_LONGITUDE: float = 81.0952
    DEFAULT_FARM_LOCATION_NAME: str = "Eluru, Andhra Pradesh, India"
    WEATHER_CACHE_TTL_SECONDS: int = 1800

    # Telemetry Simulator Defaults
    SIMULATOR_DEFAULT_SPECIES: str = "rohu"
    SIMULATOR_DEFAULT_FARM_UNIT_ID: int = 1
    SIMULATOR_DEFAULT_INTERVAL_SECONDS: int = 10
    SIMULATOR_DEFAULT_NOISE_STD_PCT: float = 0.05
    SIMULATOR_API_ENDPOINT: str = "http://127.0.0.1:8000/api/v1/telemetry"

    # CORS
    CORS_ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def sync_database_url(self) -> str:
        from sqlalchemy.engine import make_url, URL
        if self.DATABASE_URL:
            try:
                parsed = make_url(self.DATABASE_URL)
                if "@" not in (parsed.host or ""):
                    return self.DATABASE_URL
            except Exception:
                pass
        return URL.create(
            drivername="mysql+pymysql",
            username=self.DB_USER,
            password=self.DB_PASSWORD,
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
            query={"charset": "utf8mb4"},
        ).render_as_string(hide_password=False)


settings = Settings()
