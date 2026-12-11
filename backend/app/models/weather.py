from sqlalchemy import (
    Column, BigInteger, Integer, String, Boolean, Numeric,
    TIMESTAMP, ForeignKey, func, Index
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class WeatherLog(Base):
    __tablename__ = "weather_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    farm_unit_id = Column(Integer, ForeignKey("farm_units.id", ondelete="SET NULL"), nullable=True, index=True)
    recorded_at = Column(TIMESTAMP, nullable=False, index=True)
    source_provider = Column(String(64), default="mock_weather_service", nullable=False)
    is_mock = Column(Boolean, default=True, nullable=False)
    ambient_temperature_c = Column(Numeric(5, 2), nullable=False)
    relative_humidity_pct = Column(Numeric(5, 2), nullable=False)
    atmospheric_pressure_hpa = Column(Numeric(7, 2), nullable=True)
    precipitation_rate_mm_h = Column(Numeric(6, 2), default=0.00, nullable=False)
    wind_speed_m_s = Column(Numeric(5, 2), nullable=True)
    wind_direction_deg = Column(Integer, nullable=True)
    solar_radiation_w_m2 = Column(Numeric(7, 2), nullable=True)
    weather_condition = Column(String(64), default="Clear", nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), nullable=False)

    __table_args__ = (
        Index("idx_weather_unit_time", "farm_unit_id", "recorded_at"),
    )

    farm_unit = relationship("FarmUnit", back_populates="weather_logs")
