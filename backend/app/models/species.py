from sqlalchemy import (
    Column, Integer, String, Text, Boolean, Numeric,
    TIMESTAMP, ForeignKey, UniqueConstraint, func
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class Species(Base):
    __tablename__ = "species"

    id = Column(String(64), primary_key=True)  # stable slug, e.g. 'rohu', 'broiler_chicken'
    domain_id = Column(Integer, ForeignKey("domains.id", ondelete="RESTRICT"), nullable=False, index=True)
    common_name = Column(String(100), nullable=False)
    scientific_name = Column(String(150), nullable=True)
    primary_purpose = Column(String(100), nullable=False)
    is_core_species = Column(Boolean, default=True, nullable=False, index=True)
    provenance_note = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), nullable=False)
    updated_at = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp(), nullable=False)

    domain = relationship("Domain", back_populates="species")
    growth_stages = relationship("SpeciesGrowthStage", back_populates="species", cascade="all, delete-orphan", order_by="SpeciesGrowthStage.stage_order")
    farm_units = relationship("FarmUnit", back_populates="current_species")
    telemetry_readings = relationship("TelemetryReading", back_populates="species")
    thresholds = relationship("AlertThreshold", back_populates="species", cascade="all, delete-orphan")


class SpeciesGrowthStage(Base):
    __tablename__ = "species_growth_stages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    species_id = Column(String(64), ForeignKey("species.id", ondelete="CASCADE"), nullable=False, index=True)
    stage_code = Column(String(64), nullable=False)
    stage_name = Column(String(100), nullable=False)
    stage_order = Column(Integer, default=1, nullable=False)
    duration_days_min = Column(Integer, nullable=True)
    duration_days_max = Column(Integer, nullable=True)
    temp_min_c = Column(Numeric(5, 2), nullable=True)
    temp_optimal_c = Column(Numeric(5, 2), nullable=True)
    temp_max_c = Column(Numeric(5, 2), nullable=True)
    humidity_or_do_min = Column(Numeric(6, 2), nullable=True)
    humidity_or_do_optimal = Column(Numeric(6, 2), nullable=True)
    humidity_or_do_max = Column(Numeric(6, 2), nullable=True)
    reference_provenance = Column(String(255), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), nullable=False)

    __table_args__ = (
        UniqueConstraint("species_id", "stage_code", name="uq_species_stage"),
    )

    species = relationship("Species", back_populates="growth_stages")
    farm_units = relationship("FarmUnit", back_populates="current_stage")
    thresholds = relationship("AlertThreshold", back_populates="stage")
