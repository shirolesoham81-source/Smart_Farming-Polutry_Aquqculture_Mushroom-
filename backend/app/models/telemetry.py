from sqlalchemy import (
    Column, BigInteger, Integer, String, Boolean, Numeric, Enum,
    TIMESTAMP, ForeignKey, func, Index
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class TelemetryReading(Base):
    __tablename__ = "telemetry_readings"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    farm_unit_id = Column(Integer, ForeignKey("farm_units.id", ondelete="CASCADE"), nullable=False, index=True)
    species_id = Column(String(64), ForeignKey("species.id", ondelete="RESTRICT"), nullable=False, index=True)
    recorded_at = Column(TIMESTAMP, nullable=False, index=True)
    parameter_id = Column(String(64), nullable=False, index=True)
    numeric_value = Column(Numeric(12, 4), nullable=False)
    unit = Column(String(32), nullable=False)
    source_type = Column(
        Enum("hardware", "simulation", "dataset_import", "manual", name="telemetry_source_enum"),
        nullable=False,
        index=True
    )
    is_simulated = Column(Boolean, default=False, nullable=False, index=True)
    device_id = Column(Integer, ForeignKey("sensor_devices.id", ondelete="SET NULL"), nullable=True)
    data_quality = Column(
        Enum("good", "suspect", "calibrating", "error", name="data_quality_enum"),
        default="good",
        nullable=False
    )
    source_dataset_ref = Column(String(255), nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), nullable=False)

    __table_args__ = (
        Index("idx_telemetry_unit_time", "farm_unit_id", "recorded_at"),
        Index("idx_telemetry_param_time", "parameter_id", "recorded_at"),
        Index("idx_telemetry_species_param", "species_id", "parameter_id", "recorded_at"),
    )

    farm_unit = relationship("FarmUnit", back_populates="telemetry_readings")
    species = relationship("Species", back_populates="telemetry_readings")
    device = relationship("SensorDevice", back_populates="telemetry_readings")
