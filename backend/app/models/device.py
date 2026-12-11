from sqlalchemy import (
    Column, Integer, String, Boolean, Enum,
    TIMESTAMP, ForeignKey, func
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class SensorDevice(Base):
    __tablename__ = "sensor_devices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_uuid = Column(String(64), unique=True, nullable=False, index=True)
    farm_unit_id = Column(Integer, ForeignKey("farm_units.id", ondelete="SET NULL"), nullable=True, index=True)
    hardware_model = Column(String(100), default="ESP32-DevKitV1", nullable=False)
    mac_address = Column(String(32), nullable=True)
    firmware_version = Column(String(32), default="1.0.0", nullable=False)
    ip_address = Column(String(45), nullable=True)
    status = Column(Enum("online", "offline", "error", "maintenance", name="device_status_enum"), default="offline", nullable=False, index=True)
    last_heartbeat_at = Column(TIMESTAMP, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), nullable=False)
    updated_at = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp(), nullable=False)

    farm_unit = relationship("FarmUnit", back_populates="devices")
    telemetry_readings = relationship("TelemetryReading", back_populates="device")
