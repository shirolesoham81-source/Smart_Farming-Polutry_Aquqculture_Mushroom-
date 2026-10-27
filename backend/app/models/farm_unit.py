from sqlalchemy import (
    Column, Integer, String, Boolean, Numeric, Date,
    TIMESTAMP, ForeignKey, func
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class FarmUnit(Base):
    __tablename__ = "farm_units"

    id = Column(Integer, primary_key=True, autoincrement=True)
    domain_id = Column(Integer, ForeignKey("domains.id", ondelete="RESTRICT"), nullable=False, index=True)
    current_species_id = Column(String(64), ForeignKey("species.id", ondelete="SET NULL"), nullable=True)
    current_stage_id = Column(Integer, ForeignKey("species_growth_stages.id", ondelete="SET NULL"), nullable=True)
    unit_identifier = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    unit_type = Column(String(64), nullable=False)
    capacity_volume = Column(Numeric(12, 2), nullable=True)
    capacity_unit = Column(String(24), nullable=True)
    current_stock_count = Column(Integer, nullable=True)
    cycle_start_date = Column(Date, nullable=True)
    latitude = Column(Numeric(9, 6), nullable=True)
    longitude = Column(Numeric(9, 6), nullable=True)
    location_name = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), nullable=False)
    updated_at = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp(), nullable=False)

    domain = relationship("Domain", back_populates="farm_units")
    current_species = relationship("Species", back_populates="farm_units")
    current_stage = relationship("SpeciesGrowthStage", back_populates="farm_units")
    devices = relationship("SensorDevice", back_populates="farm_unit")
    telemetry_readings = relationship("TelemetryReading", back_populates="farm_unit", cascade="all, delete-orphan")
    weather_logs = relationship("WeatherLog", back_populates="farm_unit")
    alerts = relationship("AlertNotification", back_populates="farm_unit", cascade="all, delete-orphan")
