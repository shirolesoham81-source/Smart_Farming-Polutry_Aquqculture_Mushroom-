"""
Telemetry Repository
Persistence and retrieval for parameter-centric telemetry readings.
Integrates with MySQL 8.0 and provides an in-memory resilient fallback buffer.
"""
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timezone
from collections import deque
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, func, and_
from backend.app.models.telemetry import TelemetryReading
from backend.app.models.domain import Domain
from backend.app.models.species import Species
from backend.app.models.farm_unit import FarmUnit
from backend.app.models.device import SensorDevice
from backend.app.models.alert import AlertNotification
from backend.app.schemas.telemetry import TelemetryRecordResponse, LatestTelemetryItem

# In-memory resilient ring-buffer for development testing and disconnected operation
_IN_MEMORY_TELEMETRY: deque = deque(maxlen=2000)


class TelemetryRepository:
    def __init__(self, db: Optional[Session] = None):
        self.db = db

    def save_readings(self, records: List[Dict[str, Any]]) -> List[TelemetryRecordResponse]:
        saved_responses: List[TelemetryRecordResponse] = []
        now = datetime.now(timezone.utc)

        for rec in records:
            # Check in-memory duplicate
            is_dup_cache = any(
                c["farm_unit_id"] == rec["farm_unit_id"] and
                c["parameter_id"] == rec["parameter_id"] and
                c["recorded_at"] == rec["recorded_at"]
                for c in _IN_MEMORY_TELEMETRY
            )
            cache_entry = dict(rec)
            cache_entry.setdefault("id", len(_IN_MEMORY_TELEMETRY) + 1)
            cache_entry.setdefault("created_at", now)
            cache_entry.setdefault("data_quality", "good")
            cache_entry.setdefault("device_id", None)
            cache_entry.setdefault("source_dataset_ref", None)
            if not is_dup_cache:
                _IN_MEMORY_TELEMETRY.append(cache_entry)

            # Persist to MySQL if session is active
            if self.db is not None:
                try:
                    # Idempotency check: return existing record if identical submission
                    existing = self.db.query(TelemetryReading).filter(
                        TelemetryReading.farm_unit_id == rec["farm_unit_id"],
                        TelemetryReading.parameter_id == rec["parameter_id"],
                        TelemetryReading.recorded_at == rec["recorded_at"],
                    ).first()
                    if existing:
                        saved_responses.append(TelemetryRecordResponse.model_validate(existing))
                        continue

                    db_model = TelemetryReading(
                        farm_unit_id=rec["farm_unit_id"],
                        species_id=rec["species_id"],
                        recorded_at=rec["recorded_at"],
                        parameter_id=rec["parameter_id"],
                        numeric_value=rec["numeric_value"],
                        unit=rec["unit"],
                        source_type=rec["source_type"],
                        is_simulated=rec["is_simulated"],
                        device_id=rec.get("device_id"),
                        data_quality=rec.get("data_quality", "good"),
                        source_dataset_ref=rec.get("source_dataset_ref"),
                    )
                    self.db.add(db_model)
                    self.db.flush()
                    saved_responses.append(TelemetryRecordResponse.model_validate(db_model))
                    continue
                except Exception:
                    self.db.rollback()

            # If DB failed or is None, construct response from cache entry
            saved_responses.append(TelemetryRecordResponse(**cache_entry))

        if self.db is not None:
            try:
                self.db.commit()
            except Exception:
                self.db.rollback()

        return saved_responses

    def get_latest(
        self, farm_unit_id: Optional[int] = None, species_id: Optional[str] = None
    ) -> List[LatestTelemetryItem]:
        clean_species = species_id.strip().lower() if species_id else None

        # Resolve farm_unit_id from species_id if not explicitly provided
        if farm_unit_id is None and clean_species:
            from backend.app.repositories.species_repository import SPECIES_TO_DOMAIN
            from backend.app.services.simulation_service import DEFAULT_FARM_UNITS
            d_code = SPECIES_TO_DOMAIN.get(clean_species)
            if d_code:
                farm_unit_id = DEFAULT_FARM_UNITS.get(d_code)

        # 1. Try MySQL database query first
        if self.db is not None:
            try:
                # Query distinct latest reading per (farm_unit_id, parameter_id) via max(recorded_at)
                subq = self.db.query(
                    TelemetryReading.farm_unit_id,
                    TelemetryReading.parameter_id,
                    func.max(TelemetryReading.recorded_at).label("max_recorded_at"),
                )
                if farm_unit_id is not None:
                    subq = subq.filter(TelemetryReading.farm_unit_id == farm_unit_id)
                if clean_species:
                    subq = subq.filter(TelemetryReading.species_id == clean_species)
                subq = subq.group_by(TelemetryReading.farm_unit_id, TelemetryReading.parameter_id).subquery()

                query = self.db.query(TelemetryReading).join(
                    subq,
                    and_(
                        TelemetryReading.farm_unit_id == subq.c.farm_unit_id,
                        TelemetryReading.parameter_id == subq.c.parameter_id,
                        TelemetryReading.recorded_at == subq.c.max_recorded_at,
                    ),
                ).order_by(desc(TelemetryReading.recorded_at), desc(TelemetryReading.id))

                records = query.all()
                readings_by_param: Dict[str, LatestTelemetryItem] = {}
                for r in records:
                    if r.parameter_id not in readings_by_param:
                        readings_by_param[r.parameter_id] = LatestTelemetryItem(
                            farm_unit_id=r.farm_unit_id,
                            species_id=clean_species or r.species_id,
                            parameter_id=r.parameter_id,
                            numeric_value=float(r.numeric_value),
                            unit=r.unit,
                            recorded_at=r.recorded_at,
                            source_type=r.source_type,
                            is_simulated=r.is_simulated,
                            data_quality=r.data_quality,
                        )

                # Check for physical hardware readings in this farm_unit_id
                # Physical hardware sensors (e.g. DHT11) measure the ambient microclimate of the farm unit.
                # Hardware readings take priority across any species queried within that unit.
                if farm_unit_id is not None:
                    hw_subq = self.db.query(
                        TelemetryReading.farm_unit_id,
                        TelemetryReading.parameter_id,
                        func.max(TelemetryReading.recorded_at).label("max_recorded_at"),
                    ).filter(
                        TelemetryReading.farm_unit_id == farm_unit_id,
                        TelemetryReading.source_type == "hardware",
                        TelemetryReading.is_simulated == False,
                    ).group_by(TelemetryReading.farm_unit_id, TelemetryReading.parameter_id).subquery()

                    hw_query = self.db.query(TelemetryReading).join(
                        hw_subq,
                        and_(
                            TelemetryReading.farm_unit_id == hw_subq.c.farm_unit_id,
                            TelemetryReading.parameter_id == hw_subq.c.parameter_id,
                            TelemetryReading.recorded_at == hw_subq.c.max_recorded_at,
                        ),
                    ).order_by(desc(TelemetryReading.recorded_at), desc(TelemetryReading.id))

                    now = datetime.now(timezone.utc)
                    for hr in hw_query.all():
                        rec_dt = hr.recorded_at
                        if rec_dt.tzinfo is None:
                            rec_dt = rec_dt.replace(tzinfo=timezone.utc)
                        age_sec = (now - rec_dt).total_seconds()

                        existing = readings_by_param.get(hr.parameter_id)
                        # Hardware reading takes precedence if existing is absent, simulated, or older
                        if (
                            existing is None
                            or existing.is_simulated
                            or (age_sec <= 180 and existing.source_type != "hardware")
                            or (hr.recorded_at > existing.recorded_at)
                        ):
                            readings_by_param[hr.parameter_id] = LatestTelemetryItem(
                                farm_unit_id=farm_unit_id,
                                species_id=clean_species or hr.species_id,
                                parameter_id=hr.parameter_id,
                                numeric_value=float(hr.numeric_value),
                                unit=hr.unit,
                                recorded_at=hr.recorded_at,
                                source_type="hardware",
                                is_simulated=False,
                                data_quality=hr.data_quality,
                            )

                if readings_by_param:
                    return list(readings_by_param.values())
            except Exception:
                pass

        # 2. In-memory buffer fallback
        seen = set()
        latest = []
        for r in reversed(list(_IN_MEMORY_TELEMETRY)):
            if farm_unit_id is not None and r["farm_unit_id"] != farm_unit_id:
                continue
            if clean_species and r["species_id"] != clean_species:
                continue
            key = (r["farm_unit_id"], r["parameter_id"])
            if key not in seen:
                seen.add(key)
                latest.append(
                    LatestTelemetryItem(
                        farm_unit_id=r["farm_unit_id"],
                        species_id=r["species_id"],
                        parameter_id=r["parameter_id"],
                        numeric_value=float(r["numeric_value"]),
                        unit=r["unit"],
                        recorded_at=r["recorded_at"],
                        source_type=str(r["source_type"]),
                        is_simulated=bool(r["is_simulated"]),
                        data_quality=str(r.get("data_quality", "good")),
                    )
                )
        return latest

    def get_history(
        self,
        farm_unit_id: Optional[int] = None,
        species_id: Optional[str] = None,
        parameter_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[TelemetryRecordResponse], int]:
        clean_species = species_id.strip().lower() if species_id else None
        clean_param = parameter_id.strip().lower() if parameter_id else None

        # 1. Try MySQL database query first
        if self.db is not None:
            try:
                query = self.db.query(TelemetryReading)
                if farm_unit_id is not None:
                    query = query.filter(TelemetryReading.farm_unit_id == farm_unit_id)
                if clean_species:
                    query = query.filter(TelemetryReading.species_id == clean_species)
                if clean_param:
                    query = query.filter(TelemetryReading.parameter_id == clean_param)
                if start_time:
                    query = query.filter(TelemetryReading.recorded_at >= start_time)
                if end_time:
                    query = query.filter(TelemetryReading.recorded_at <= end_time)

                total_count = query.count()
                db_records = (
                    query.order_by(desc(TelemetryReading.recorded_at), desc(TelemetryReading.id))
                    .offset(offset)
                    .limit(min(max(limit, 1), 1000))
                    .all()
                )
                results = [TelemetryRecordResponse.model_validate(r) for r in db_records]
                return results, total_count
            except Exception:
                pass

        # 2. In-memory buffer fallback
        matched = []
        for r in _IN_MEMORY_TELEMETRY:
            if farm_unit_id is not None and r["farm_unit_id"] != farm_unit_id:
                continue
            if clean_species and r["species_id"] != clean_species:
                continue
            if clean_param and r["parameter_id"] != clean_param:
                continue

            rec_ts = r["recorded_at"]
            if isinstance(rec_ts, str):
                try:
                    rec_ts = datetime.fromisoformat(rec_ts)
                except Exception:
                    pass

            if isinstance(rec_ts, datetime):
                if start_time:
                    st = start_time
                    if rec_ts.tzinfo is not None and st.tzinfo is None:
                        st = st.replace(tzinfo=rec_ts.tzinfo)
                    elif rec_ts.tzinfo is None and st.tzinfo is not None:
                        rec_ts = rec_ts.replace(tzinfo=st.tzinfo)
                    if rec_ts < st:
                        continue

                if end_time:
                    et = end_time
                    if rec_ts.tzinfo is not None and et.tzinfo is None:
                        et = et.replace(tzinfo=rec_ts.tzinfo)
                    elif rec_ts.tzinfo is None and et.tzinfo is not None:
                        rec_ts = rec_ts.replace(tzinfo=et.tzinfo)
                    if rec_ts > et:
                        continue

            matched.append(r)

        def _get_sort_ts(x):
            ts = x.get("recorded_at")
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except Exception:
                    return 0.0
            if isinstance(ts, datetime):
                if ts.tzinfo is not None:
                    return ts.astimezone(timezone.utc).timestamp()
                return ts.replace(tzinfo=timezone.utc).timestamp()
            return 0.0

        matched.sort(key=_get_sort_ts)
        total_count = len(matched)
        paginated = matched[offset : offset + min(max(limit, 1), 1000)]
        results = [TelemetryRecordResponse(**item) for item in paginated]
        return results, total_count

    def get_summary_counts(self) -> Dict[str, int]:
        counts = {
            "total_domains": 3,
            "total_species": 12,
            "total_farm_units": 3,
            "total_devices": 3,
            "total_telemetry_readings": len(_IN_MEMORY_TELEMETRY),
            "simulated_readings_count": sum(1 for r in _IN_MEMORY_TELEMETRY if r.get("is_simulated")),
            "active_alerts_count": 0,
        }

        if self.db is not None:
            try:
                counts["total_domains"] = self.db.query(func.count(Domain.id)).scalar() or 3
                counts["total_species"] = self.db.query(func.count(Species.id)).scalar() or 12
                counts["total_farm_units"] = self.db.query(func.count(FarmUnit.id)).scalar() or 3
                counts["total_devices"] = self.db.query(func.count(SensorDevice.id)).scalar() or 3
                db_telemetry = self.db.query(func.count(TelemetryReading.id)).scalar() or 0
                db_sim = self.db.query(func.count(TelemetryReading.id)).filter(TelemetryReading.is_simulated == True).scalar() or 0
                counts["total_telemetry_readings"] = db_telemetry + len(_IN_MEMORY_TELEMETRY)
                counts["simulated_readings_count"] = db_sim + counts["simulated_readings_count"]
                counts["active_alerts_count"] = self.db.query(func.count(AlertNotification.id)).filter(AlertNotification.is_resolved == False).scalar() or 0
            except Exception:
                pass

        return counts

    def get_latest_fresh_dht11(self, max_age_seconds: int = 180) -> Optional[LatestTelemetryItem]:
        """
        Returns the latest fresh physical DHT11 indoor_temperature reading
        across shared ESP32 units (#2 Poultry or #3 Mushroom) for ambient proxy fallback.
        """
        now = datetime.now(timezone.utc)
        if self.db is not None:
            try:
                hr = (
                    self.db.query(TelemetryReading)
                    .filter(
                        TelemetryReading.parameter_id == "indoor_temperature",
                        TelemetryReading.source_type == "hardware",
                        TelemetryReading.is_simulated == False,
                    )
                    .order_by(desc(TelemetryReading.recorded_at), desc(TelemetryReading.id))
                    .first()
                )
                if hr and hr.numeric_value is not None:
                    rec_dt = hr.recorded_at
                    if rec_dt.tzinfo is None:
                        rec_dt = rec_dt.replace(tzinfo=timezone.utc)
                    if (now - rec_dt).total_seconds() <= max_age_seconds:
                        return LatestTelemetryItem(
                            farm_unit_id=hr.farm_unit_id,
                            species_id=hr.species_id,
                            parameter_id=hr.parameter_id,
                            numeric_value=float(hr.numeric_value),
                            unit=hr.unit,
                            recorded_at=hr.recorded_at,
                            source_type="hardware",
                            is_simulated=False,
                            data_quality=hr.data_quality,
                        )
            except Exception:
                pass

        for r in reversed(list(_IN_MEMORY_TELEMETRY)):
            if (
                r.get("parameter_id") == "indoor_temperature"
                and str(r.get("source_type", "")).lower() == "hardware"
                and not r.get("is_simulated", True)
                and r.get("numeric_value") is not None
            ):
                rec_ts = r.get("recorded_at")
                if isinstance(rec_ts, str):
                    try:
                        rec_ts = datetime.fromisoformat(rec_ts.replace("Z", "+00:00"))
                    except Exception:
                        continue
                if isinstance(rec_ts, datetime):
                    if rec_ts.tzinfo is None:
                        rec_ts = rec_ts.replace(tzinfo=timezone.utc)
                    if (now - rec_ts).total_seconds() <= max_age_seconds:
                        return LatestTelemetryItem(
                            farm_unit_id=r["farm_unit_id"],
                            species_id=r["species_id"],
                            parameter_id=r["parameter_id"],
                            numeric_value=float(r["numeric_value"]),
                            unit=r["unit"],
                            recorded_at=rec_ts,
                            source_type="hardware",
                            is_simulated=False,
                            data_quality=str(r.get("data_quality", "good")),
                        )
        return None
