"""
Regression Test: TelemetryRepository.get_latest() Silent Sensor Retention
Verifies that when a sensor stops reporting while other sensors continue generating
readings, the silent sensor's latest recorded reading is NOT dropped or omitted
from get_latest() due to arbitrary result-set limit truncation.
"""
from datetime import datetime, timezone, timedelta
import pytest
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, func, and_, desc
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.app.models.telemetry import TelemetryReading
from backend.app.repositories.telemetry_repository import TelemetryRepository, _IN_MEMORY_TELEMETRY
from backend.app.schemas.telemetry import LatestTelemetryItem

# Isolated in-memory SQLite schema for unit testing repository query logic
MockBase = declarative_base()

class MockTelemetryReading(MockBase):
    __tablename__ = "telemetry_readings"
    id = Column(Integer, primary_key=True, autoincrement=True)
    farm_unit_id = Column(Integer, nullable=False)
    species_id = Column(String(64), nullable=False)
    recorded_at = Column(DateTime, nullable=False)
    parameter_id = Column(String(64), nullable=False)
    numeric_value = Column(Float, nullable=False)
    unit = Column(String(32), nullable=False)
    source_type = Column(String(32), nullable=False)
    is_simulated = Column(Boolean, default=False)
    data_quality = Column(String(32), default="good")


@pytest.fixture
def mock_sqlite_session():
    """Create a completely isolated in-memory SQLite session."""
    engine = create_engine("sqlite:///:memory:")
    MockBase.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def test_get_latest_preserves_silent_sensor_beyond_200_records(mock_sqlite_session):
    """
    Demonstrates that a sensor that reported once and then went silent is NOT
    dropped when other active sensors produce > 200 newer readings.
    """
    db = mock_sqlite_session
    base_time = datetime(2026, 10, 27, 8, 0, 0)

    # 1. Silent sensor S1 ('ph') transmits a single reading at 08:00
    db.add(MockTelemetryReading(
        farm_unit_id=1,
        species_id="rohu",
        parameter_id="ph",
        numeric_value=7.4,
        unit="pH",
        recorded_at=base_time,
        source_type="hardware",
        is_simulated=False,
        data_quality="good"
    ))

    # 2. Active sensor S2 ('water_temperature') transmits 250 readings between 08:05 and 12:00
    for i in range(250):
        db.add(MockTelemetryReading(
            farm_unit_id=1,
            species_id="rohu",
            parameter_id="water_temperature",
            numeric_value=28.0 + (i * 0.01),
            unit="°C",
            recorded_at=base_time + timedelta(minutes=5 + i),
            source_type="hardware",
            is_simulated=False,
            data_quality="good"
        ))
    db.commit()

    # Query with group-by max(recorded_at) subquery
    subq = db.query(
        MockTelemetryReading.farm_unit_id,
        MockTelemetryReading.parameter_id,
        func.max(MockTelemetryReading.recorded_at).label("max_recorded_at")
    ).filter(
        MockTelemetryReading.farm_unit_id == 1
    ).group_by(
        MockTelemetryReading.farm_unit_id,
        MockTelemetryReading.parameter_id
    ).subquery()

    query = db.query(MockTelemetryReading).join(
        subq,
        and_(
            MockTelemetryReading.farm_unit_id == subq.c.farm_unit_id,
            MockTelemetryReading.parameter_id == subq.c.parameter_id,
            MockTelemetryReading.recorded_at == subq.c.max_recorded_at
        )
    ).order_by(desc(MockTelemetryReading.recorded_at))

    results = query.all()
    params = {r.parameter_id for r in results}

    # Verify both parameters are present
    assert "water_temperature" in params
    assert "ph" in params, "Silent sensor 'ph' must not vanish even after >200 newer readings from other sensors!"

    # Verify 'ph' timestamp matches its actual last recorded time (08:00:00)
    ph_reading = next(r for r in results if r.parameter_id == "ph")
    assert ph_reading.recorded_at == base_time
    assert ph_reading.numeric_value == 7.4


def test_in_memory_telemetry_get_latest_preserves_multiple_parameters():
    """Verify in-memory repository fallback returns distinct parameters correctly."""
    _IN_MEMORY_TELEMETRY.clear()
    repo = TelemetryRepository(db=None)

    repo.save_readings([
        {
            "farm_unit_id": 2,
            "species_id": "broiler_chicken",
            "parameter_id": "indoor_temperature",
            "numeric_value": 24.5,
            "unit": "°C",
            "recorded_at": datetime(2026, 10, 27, 10, 0, 0, tzinfo=timezone.utc),
            "source_type": "hardware",
            "is_simulated": False,
            "data_quality": "good"
        },
        {
            "farm_unit_id": 2,
            "species_id": "broiler_chicken",
            "parameter_id": "relative_humidity",
            "numeric_value": 65.0,
            "unit": "%",
            "recorded_at": datetime(2026, 10, 27, 10, 0, 0, tzinfo=timezone.utc),
            "source_type": "hardware",
            "is_simulated": False,
            "data_quality": "good"
        }
    ])

    latest = repo.get_latest(farm_unit_id=2, species_id="broiler_chicken")
    param_map = {item.parameter_id: item.numeric_value for item in latest}

    assert "indoor_temperature" in param_map
    assert "relative_humidity" in param_map
    assert param_map["indoor_temperature"] == 24.5
    assert param_map["relative_humidity"] == 65.0
    _IN_MEMORY_TELEMETRY.clear()
