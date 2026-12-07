from sqlalchemy import (
    Column, BigInteger, Integer, String, Boolean, Numeric, Enum, Text,
    TIMESTAMP, ForeignKey, UniqueConstraint, func, Index
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class AlertThreshold(Base):
    __tablename__ = "alert_thresholds"

    id = Column(Integer, primary_key=True, autoincrement=True)
    species_id = Column(String(64), ForeignKey("species.id", ondelete="CASCADE"), nullable=False, index=True)
    stage_id = Column(Integer, ForeignKey("species_growth_stages.id", ondelete="SET NULL"), nullable=True)
    parameter_id = Column(String(64), nullable=False)
    unit = Column(String(32), nullable=False)
    warning_low = Column(Numeric(10, 4), nullable=True)
    critical_low = Column(Numeric(10, 4), nullable=True)
    warning_high = Column(Numeric(10, 4), nullable=True)
    critical_high = Column(Numeric(10, 4), nullable=True)
    provenance_source = Column(String(255), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), nullable=False)

    __table_args__ = (
        UniqueConstraint("species_id", "stage_id", "parameter_id", name="uq_species_stage_param"),
        Index("idx_threshold_lookup", "species_id", "parameter_id"),
    )

    species = relationship("Species", back_populates="thresholds")
    stage = relationship("SpeciesGrowthStage", back_populates="thresholds")


class AlertNotification(Base):
    __tablename__ = "alert_notifications"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    farm_unit_id = Column(Integer, ForeignKey("farm_units.id", ondelete="CASCADE"), nullable=False, index=True)
    species_id = Column(String(64), ForeignKey("species.id", ondelete="RESTRICT"), nullable=False)
    parameter_id = Column(String(64), nullable=False, index=True)
    severity = Column(Enum("info", "warning", "critical", name="alert_severity_enum"), nullable=False)
    observed_value = Column(Numeric(12, 4), nullable=False)
    threshold_limit = Column(Numeric(12, 4), nullable=False)
    unit = Column(String(32), nullable=False)
    message = Column(Text, nullable=False)
    triggered_at = Column(TIMESTAMP, nullable=False, index=True)
    is_acknowledged = Column(Boolean, default=False, nullable=False)
    acknowledged_at = Column(TIMESTAMP, nullable=True)
    acknowledged_by = Column(String(100), nullable=True)
    is_resolved = Column(Boolean, default=False, nullable=False, index=True)
    resolved_at = Column(TIMESTAMP, nullable=True)
    resolved_by = Column(String(100), nullable=True)
    is_simulated = Column(Boolean, default=False, nullable=False, index=True)
    reason = Column(Text, nullable=True)
    impact = Column(Text, nullable=True)
    action = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), nullable=False)

    __table_args__ = (
        Index("idx_alert_unit_time", "farm_unit_id", "triggered_at"),
        Index("idx_alert_sev_ack", "severity", "is_acknowledged"),
        Index("idx_alert_resolved", "is_resolved"),
        Index("idx_alert_sim", "is_simulated"),
    )

    farm_unit = relationship("FarmUnit", back_populates="alerts")
    species = relationship("Species")
