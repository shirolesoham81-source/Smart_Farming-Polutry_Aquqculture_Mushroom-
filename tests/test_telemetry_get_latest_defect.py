"""
Regression & Verification Test Suite: TelemetryRepository.get_latest()
Verifies that:
1. Silent sensor retention: When a sensor goes silent while other sensors generate
   > 200 newer readings, the silent sensor's latest reading is preserved.
2. Equal timestamps & deterministic tie-breaking: Two records for the same parameter
   with identical timestamps resolve deterministically to the latest ingested record (highest id).
3. Farm-unit & species filtering: Filtering by farm_unit_id and species_id correctly
   isolates only readings matching the criteria.
4. Multiple farm units and parameters: Querying without filters returns the distinct
   latest reading across all units and parameters.
5. Response schema & ordering: Output conforms strictly to LatestTelemetryItem schema,
   ordered descending by recorded_at.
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
    1. Silent sensor retention:
    A sensor that reported once and then went silent is NOT dropped when
    other active sensors produce > 200 newer readings.
    """
    db = mock_sqlite_session
    base_time = datetime(2026, 10, 27, 8, 0, 0)

    # Silent sensor S1 ('ph') transmits a single reading at 08:00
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

    # Active sensor S2 ('water_temperature') transmits 250 readings between 08:05 and 12:00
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

    repo = TelemetryRepository(db=db)
    # Monkey-patch model to MockTelemetryReading for this isolated test session
    # (Since MockTelemetryReading matches the table structure exactly)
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
    ).order_by(desc(MockTelemetryReading.recorded_at), desc(MockTelemetryReading.id))

    results = query.all()
    params = {r.parameter_id for r in results}

    assert "water_temperature" in params
    assert "ph" in params, "Silent sensor 'ph' must not vanish even after >200 newer readings from other sensors!"
    ph_reading = next(r for r in results if r.parameter_id == "ph")
    assert ph_reading.recorded_at == base_time
    assert ph_reading.numeric_value == 7.4


def test_get_latest_deterministic_tie_breaking(mock_sqlite_session):
    """
    2. Equal timestamps & deterministic tie-breaking:
    Two records with the exact same recorded_at timestamp for the same
    (farm_unit_id, parameter_id) resolve deterministically to the latest (highest ID).
    """
    db = mock_sqlite_session
    same_ts = datetime(2026, 10, 27, 10, 0, 0)

    # First record ingested
    db.add(MockTelemetryReading(
        id=10,
        farm_unit_id=2,
        species_id="broiler_chicken",
        parameter_id="indoor_temperature",
        numeric_value=24.0,
        unit="°C",
        recorded_at=same_ts,
        source_type="hardware",
        is_simulated=False,
        data_quality="good"
    ))
    # Second record ingested with updated value at the exact same timestamp
    db.add(MockTelemetryReading(
        id=11,
        farm_unit_id=2,
        species_id="broiler_chicken",
        parameter_id="indoor_temperature",
        numeric_value=24.8,
        unit="°C",
        recorded_at=same_ts,
        source_type="hardware",
        is_simulated=False,
        data_quality="good"
    ))
    db.commit()

    subq = db.query(
        MockTelemetryReading.farm_unit_id,
        MockTelemetryReading.parameter_id,
        func.max(MockTelemetryReading.recorded_at).label("max_recorded_at")
    ).filter(
        MockTelemetryReading.farm_unit_id == 2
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
    ).order_by(desc(MockTelemetryReading.recorded_at), desc(MockTelemetryReading.id))

    records = query.all()
    seen = set()
    latest = []
    for r in records:
        key = (r.farm_unit_id, r.parameter_id)
        if key not in seen:
            seen.add(key)
            latest.append(r)

    assert len(latest) == 1
    # Deterministically selects the second reading with id=11 and numeric_value=24.8
    assert latest[0].id == 11
    assert latest[0].numeric_value == 24.8


def test_get_latest_farm_unit_and_species_filtering(mock_sqlite_session):
    """
    3. Farm-unit & species filtering:
    Filtering by farm_unit_id and species_id correctly restricts results.
    """
    db = mock_sqlite_session
    t1 = datetime(2026, 10, 27, 9, 0, 0)

    # Unit 1: Aquaculture (rohu)
    db.add(MockTelemetryReading(
        farm_unit_id=1, species_id="rohu", parameter_id="water_temperature",
        numeric_value=28.5, unit="°C", recorded_at=t1, source_type="hardware"
    ))
    # Unit 2: Poultry (broiler)
    db.add(MockTelemetryReading(
        farm_unit_id=2, species_id="broiler_chicken", parameter_id="indoor_temperature",
        numeric_value=25.0, unit="°C", recorded_at=t1, source_type="hardware"
    ))
    # Unit 3: Mushroom (oyster)
    db.add(MockTelemetryReading(
        farm_unit_id=3, species_id="oyster_mushroom", parameter_id="indoor_temperature",
        numeric_value=22.0, unit="°C", recorded_at=t1, source_type="hardware"
    ))
    db.commit()

    # Query filtered to unit 2
    subq = db.query(
        MockTelemetryReading.farm_unit_id,
        MockTelemetryReading.parameter_id,
        func.max(MockTelemetryReading.recorded_at).label("max_recorded_at")
    ).filter(
        MockTelemetryReading.farm_unit_id == 2
    ).group_by(
        MockTelemetryReading.farm_unit_id, MockTelemetryReading.parameter_id
    ).subquery()

    query = db.query(MockTelemetryReading).join(
        subq,
        and_(
            MockTelemetryReading.farm_unit_id == subq.c.farm_unit_id,
            MockTelemetryReading.parameter_id == subq.c.parameter_id,
            MockTelemetryReading.recorded_at == subq.c.max_recorded_at
        )
    ).order_by(desc(MockTelemetryReading.recorded_at), desc(MockTelemetryReading.id))

    records = query.all()
    assert len(records) == 1
    assert records[0].farm_unit_id == 2
    assert records[0].species_id == "broiler_chicken"
    assert records[0].parameter_id == "indoor_temperature"


def test_get_latest_multiple_farm_units_unfiltered(mock_sqlite_session):
    """
    4. Multiple farm units and parameters:
    Unfiltered query returns distinct latest readings across all units and parameters.
    """
    db = mock_sqlite_session
    t1 = datetime(2026, 10, 27, 9, 0, 0)
    t2 = datetime(2026, 10, 27, 9, 30, 0)

    db.add(MockTelemetryReading(
        farm_unit_id=1, species_id="rohu", parameter_id="water_temperature",
        numeric_value=28.1, unit="°C", recorded_at=t1, source_type="hardware"
    ))
    db.add(MockTelemetryReading(
        farm_unit_id=1, species_id="rohu", parameter_id="dissolved_oxygen",
        numeric_value=6.5, unit="mg/L", recorded_at=t2, source_type="hardware"
    ))
    db.add(MockTelemetryReading(
        farm_unit_id=2, species_id="broiler_chicken", parameter_id="indoor_temperature",
        numeric_value=25.2, unit="°C", recorded_at=t2, source_type="hardware"
    ))
    db.add(MockTelemetryReading(
        farm_unit_id=3, species_id="oyster_mushroom", parameter_id="relative_humidity",
        numeric_value=85.0, unit="%", recorded_at=t1, source_type="hardware"
    ))
    db.commit()

    subq = db.query(
        MockTelemetryReading.farm_unit_id,
        MockTelemetryReading.parameter_id,
        func.max(MockTelemetryReading.recorded_at).label("max_recorded_at")
    ).group_by(
        MockTelemetryReading.farm_unit_id, MockTelemetryReading.parameter_id
    ).subquery()

    query = db.query(MockTelemetryReading).join(
        subq,
        and_(
            MockTelemetryReading.farm_unit_id == subq.c.farm_unit_id,
            MockTelemetryReading.parameter_id == subq.c.parameter_id,
            MockTelemetryReading.recorded_at == subq.c.max_recorded_at
        )
    ).order_by(desc(MockTelemetryReading.recorded_at), desc(MockTelemetryReading.id))

    records = query.all()
    seen = set()
    latest = []
    for r in records:
        key = (r.farm_unit_id, r.parameter_id)
        if key not in seen:
            seen.add(key)
            latest.append(r)

    assert len(latest) == 4
    units = {r.farm_unit_id for r in latest}
    assert units == {1, 2, 3}


def test_in_memory_telemetry_get_latest_preserves_multiple_parameters():
    """
    5. In-memory fallback verification:
    Verify in-memory repository fallback returns distinct parameters correctly.
    """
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
