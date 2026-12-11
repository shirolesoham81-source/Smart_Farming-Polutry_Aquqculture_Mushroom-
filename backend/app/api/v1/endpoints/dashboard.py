"""
Dashboard Summary Endpoint
Returns database-backed metrics counts, farm units overview, and recent sensor telemetry.
Serves data for future Chart.js dashboard integration without building UI components in Phase 2.
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from backend.app.core.database import get_db, check_database_connection
from backend.app.schemas.dashboard import (
    DashboardSummaryResponse, DashboardCounts, FarmUnitOverview
)
from backend.app.schemas.common import APIResponse
from backend.app.repositories.telemetry_repository import TelemetryRepository
from backend.app.repositories.species_repository import STATIC_SPECIES_REGISTRY
from backend.app.services.simulation_service import prototype_simulation_service
from backend.app.services.alert_service import AlertService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

STATIC_FARM_UNITS = [
    {
        "id": 1,
        "unit_identifier": "pond_alpha_eluru_01",
        "name": "Eluru Demonstration Pond 1",
        "domain_code": "aquaculture",
        "current_species_id": "rohu",
        "current_species_name": "Rohu (Labeo rohita)",
        "is_active": True,
    },
    {
        "id": 2,
        "unit_identifier": "poultry_shed_b1_pune",
        "name": "Pune Commercial Broiler Shed 1",
        "domain_code": "poultry",
        "current_species_id": "broiler_chicken",
        "current_species_name": "Broiler Chicken (Gallus gallus domesticus)",
        "is_active": True,
    },
    {
        "id": 3,
        "unit_identifier": "mushroom_tunnel_solan_01",
        "name": "Solan Climate Grow Room 1",
        "domain_code": "mushroom",
        "current_species_id": "oyster_mushroom",
        "current_species_name": "Oyster Mushroom (Pleurotus ostreatus)",
        "is_active": True,
    },
]


@router.get("/summary", response_model=APIResponse[DashboardSummaryResponse])
def get_dashboard_summary(db: Optional[Session] = Depends(get_db)):
    repo = TelemetryRepository(db)
    counts_dict = repo.get_summary_counts()
    is_connected, _ = check_database_connection()

    db_status_str = "connected" if is_connected else "disconnected (serving resilient cache)"

    # Build farm units summary with hardware-first + prototype priority
    ambient_proxy = repo.get_latest_fresh_dht11()
    farm_units_list = []
    for u in STATIC_FARM_UNITS:
        raw_unit_latest = repo.get_latest(farm_unit_id=u["id"], species_id=u["current_species_id"])
        unit_latest = prototype_simulation_service.apply_hardware_first_priority(
            raw_unit_latest,
            farm_unit_id=u["id"],
            species_id=u["current_species_id"],
            ambient_proxy_temp=ambient_proxy if u["domain_code"] == "aquaculture" else None,
        )
        farm_units_list.append(
            FarmUnitOverview(
                id=u["id"],
                unit_identifier=u["unit_identifier"],
                name=u["name"],
                domain_code=u["domain_code"],
                current_species_id=u["current_species_id"],
                current_species_name=u["current_species_name"],
                is_active=u["is_active"],
                latest_metrics=unit_latest,
            )
        )

    # All latest persisted readings for Recent Telemetry table
    all_latest = repo.get_latest()
    active_alerts, _ = AlertService(db).list_alerts(status="active", limit=5)

    summary = DashboardSummaryResponse(
        database_status=db_status_str,
        counts=DashboardCounts(**counts_dict),
        farm_units=farm_units_list,
        recent_telemetry=all_latest[:20],
        recent_alerts=active_alerts,
    )

    return APIResponse(
        success=True,
        message="Retrieved dashboard summary statistics and active units",
        data=summary,
    )


@router.get("/activity", response_model=APIResponse[Dict[str, Any]])
def get_dashboard_activity(
    limit: int = Query(12, ge=1, le=30, description="Maximum recent system events to return"),
    db: Optional[Session] = Depends(get_db),
):
    """
    Returns recent system monitoring events derived from actual telemetry batches,
    ESP32 hardware connectivity state, sensor availability, Prototype Mode transitions,
    and domain-level health summaries (without exposing individual alert rows).
    """
    from backend.app.models.telemetry import TelemetryReading
    from backend.app.repositories.telemetry_repository import _IN_MEMORY_TELEMETRY
    from backend.app.api.v1.endpoints.telemetry import get_hardware_status

    events: List[Dict[str, Any]] = []
    unit_domain = {1: "Aquaculture", 2: "Poultry", 3: "Mushroom"}

    # 1. Recent persisted telemetry activity (grouped by unit + timestamp minute/batch)
    raw_rows: List[Dict[str, Any]] = []
    if db is not None:
        try:
            db_rows = (
                db.query(TelemetryReading)
                .order_by(desc(TelemetryReading.recorded_at), desc(TelemetryReading.id))
                .limit(60)
                .all()
            )
            for r in db_rows:
                raw_rows.append({
                    "farm_unit_id": r.farm_unit_id,
                    "parameter_id": r.parameter_id,
                    "source_type": r.source_type,
                    "is_simulated": r.is_simulated,
                    "recorded_at": r.recorded_at,
                })
        except Exception:
            pass

    if not raw_rows and _IN_MEMORY_TELEMETRY:
        for r in list(_IN_MEMORY_TELEMETRY)[-60:]:
            raw_rows.append(dict(r))

    # Group telemetry into concise batch events so timeline is readable
    seen_batches: Dict[str, Dict[str, Any]] = {}
    for row in raw_rows:
        rec = row.get("recorded_at")
        if isinstance(rec, str):
            try:
                rec = datetime.fromisoformat(rec.replace("Z", "+00:00"))
            except Exception:
                continue
        if not isinstance(rec, datetime):
            continue
        if rec.tzinfo is None:
            rec = rec.replace(tzinfo=timezone.utc)
        uid = int(row.get("farm_unit_id") or 1)
        src = (row.get("source_type") or ("simulation" if row.get("is_simulated") else "hardware")).lower()
        bucket_key = f"{uid}:{src}:{rec.strftime('%Y-%m-%dT%H:%M')}"
        if bucket_key not in seen_batches:
            seen_batches[bucket_key] = {
                "uid": uid,
                "src": src,
                "is_sim": bool(row.get("is_simulated")),
                "ts": rec,
                "params": set(),
            }
        seen_batches[bucket_key]["params"].add(row.get("parameter_id"))

    for b in list(seen_batches.values())[:5]:
        dom_label = unit_domain.get(b["uid"], f"Unit #{b['uid']}")
        src_label = "Simulated Telemetry" if b["is_sim"] else "Hardware Live"
        events.append({
            "category": "telemetry",
            "title": f"Telemetry Received — {dom_label}",
            "detail": f"{len(b['params'])} parameter(s) ingested for Unit #{b['uid']} ({src_label}).",
            "severity": "ok" if not b["is_sim"] else "info",
            "timestamp": b["ts"].isoformat(),
        })

    # 2. Hardware & Sensor Availability Status Event
    try:
        hw_resp = get_hardware_status(db=db)
        hw = hw_resp.data or {}
        node_status = hw.get("node_status", "DISCONNECTED")
        last_seen = hw.get("last_seen_at") or datetime.now(timezone.utc).isoformat()
        if hw.get("is_streaming"):
            events.append({
                "category": "hardware",
                "title": f"ESP32 Hardware {node_status.title()}",
                "detail": f"Active bridge on {hw.get('com_port', 'COM3')}.",
                "severity": "ok",
                "timestamp": last_seen,
            })
        else:
            events.append({
                "category": "hardware",
                "title": f"ESP32 Hardware {node_status.title()}",
                "detail": "No recent physical ESP32 stream within the 180s freshness window.",
                "severity": "warning",
                "timestamp": last_seen,
            })

        ds_unconnected = any(
            u.get("id") == "water_temperature" for u in (hw.get("unconnected_hardware_sensors") or [])
        )
        if ds_unconnected:
            events.append({
                "category": "sensor",
                "title": "DS18B20 Submerged Probe Unavailable",
                "detail": "GPIO 18 probe not detected; aquaculture water temp falls back cleanly per policy.",
                "severity": "warning",
                "timestamp": last_seen,
            })
    except Exception:
        pass

    # 3. Prototype Mode State Events
    for pe in prototype_simulation_service.get_recent_events(limit=4):
        events.append(pe)

    # 4. High-Level Domain Monitoring Status Summary (non-alert-card rollup)
    try:
        alert_summary = AlertService(db).get_summary()
        by_domain = alert_summary.get("by_domain") or {}
        now_iso = datetime.now(timezone.utc).isoformat()
        for dom_key in ("aquaculture", "poultry", "mushroom"):
            cnt = int(by_domain.get(dom_key, 0) or 0)
            events.append({
                "category": "domain",
                "title": f"{dom_key.title()} Monitoring Status",
                "detail": (
                    "Operating within safe environmental limits."
                    if cnt == 0
                    else f"{cnt} active threshold breach(es) tracked on Alerts page."
                ),
                "severity": "ok" if cnt == 0 else "warning",
                "timestamp": now_iso,
            })
    except Exception:
        pass

    events.sort(key=lambda e: str(e.get("timestamp") or ""), reverse=True)
    return APIResponse(
        success=True,
        message=f"Retrieved {min(len(events), limit)} recent monitoring activity events",
        data={"events": events[:limit], "total": len(events)},
    )
