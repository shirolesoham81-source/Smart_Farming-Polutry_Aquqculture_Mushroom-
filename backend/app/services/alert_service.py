"""
Smart Alert Generation & Lifecycle Management Service
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming

Implements:
1. Multi-domain threshold evaluation against validated scientific biological bounds.
2. Domain-specific, actionable explanations:
   - WHAT happened
   - WHY did it happen
   - WHAT could be the biological/production impact
   - WHAT should the farmer do immediately
3. Lifecycle management: Trigger -> Acknowledge -> Resolve -> Auto-recover -> Re-trigger.
4. Duplicate prevention for identical unresolved conditions.
5. Strict distinction between Hardware-generated alerts and Prototype-generated alerts.
6. Persistent MySQL storage with in-memory resilient fallback.
"""
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime, timezone
from collections import deque
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, or_

from backend.app.models.alert import AlertNotification, AlertThreshold
from backend.app.schemas.alert import (
    AlertItem, AlertSummaryResponse, AlertSeverity, AlertStatus
)
from backend.app.repositories.species_repository import STATIC_SPECIES_REGISTRY
from backend.app.services.simulation_service import SPECIES_TO_DOMAIN

# In-memory resilient cache for disconnected or fallback operation
_IN_MEMORY_ALERTS: deque = deque(maxlen=500)
_ALERT_ID_COUNTER = 1000

# Human-readable parameter names
PARAMETER_NAMES: Dict[str, str] = {
    "water_temperature": "Water Temperature",
    "dissolved_oxygen": "Dissolved Oxygen",
    "ph_level": "Water pH Level",
    "turbidity_ntu": "Turbidity (Suspended Solids)",
    "ammonia_mg_l": "Unionized Ammonia (NH3)",
    "indoor_temperature": "Indoor Air Temperature",
    "relative_humidity": "Relative Humidity",
    "ammonia_ppm": "Ammonia Gas Concentration",
    "substrate_moisture_index": "Substrate Moisture Index",
    "air_quality_index": "Air Quality Index (MQ-135)",
    "nitrogen_mg_kg": "Nitrogen (N)",
    "phosphorus_mg_kg": "Phosphorus (P)",
    "potassium_mg_kg": "Potassium (K)",
    "co2_ppm": "Carbon Dioxide (CO2)",
}

# Domain-specific biological explanations and actionable protocol recommendations,
# scoped by (domain_code, parameter_id) so shared parameters (e.g. indoor_temperature,
# relative_humidity) keep distinct poultry vs. mushroom guidance.
DOMAIN_ALERT_KB: Dict[str, Dict[str, Dict[str, Dict[str, Any]]]] = {
    "aquaculture": {
        "dissolved_oxygen": {
            "low": {
                "title": "Hypoxic Water Alert: Critically Low Dissolved Oxygen",
                "why": "Dissolved oxygen depletion caused by nocturnal algal respiration, elevated water temperature reducing oxygen solubility, or high organic bioload / uneaten feed decomposition.",
                "impact": "Acute asphyxiation stress, surface piping, reduced feeding, immunosuppression, and impending mass fish mortality if uncorrected.",
                "action": "1. Turn on all mechanical aerators (paddlewheels / aspirators) at 100% capacity immediately.\n2. Cease fish feeding until DO exceeds 4.5 mg/L.\n3. Initiate fresh well-water flushing or emergency chemical oxygenation (calcium peroxide) if available.\n4. Re-measure DO in 20 minutes.",
            },
        },
        "water_temperature": {
            "high": {
                "title": "Hyperthermic Water Alert: Elevated Water Temperature",
                "why": "Intense solar radiation gain and warm daytime ambient weather heating shallow pond surface layers.",
                "impact": "Drastic drop in oxygen solubility, acceleration of metabolic ammonia excretion, and potential thermal shock.",
                "action": "1. Increase water depth or introduce cooler bottom water.\n2. Deploy shade netting across intensive nursery or raceway sections.\n3. Run aerators to break up thermal stratification.",
            },
            "low": {
                "title": "Hypothermic Water Alert: Low Water Temperature",
                "why": "Cold weather front or unseasonal nocturnal chill dropping water temperature below optimal metabolic range.",
                "impact": "Severe reduction in digestive enzyme activity, feed intake cessation, and stalled somatic growth.",
                "action": "1. Cut feed rations by 40-60% to prevent unconsumed feed rotting on pond bottom.\n2. Maintain minimum 1.5m pond depth as thermal buffer.\n3. Monitor morning water temperatures before morning feed broadcast.",
            },
        },
        "ph_level": {
            "high": {
                "title": "Alkaline Water Shift Alert: Elevated pH",
                "why": "Intense daytime algal photosynthesis stripping free dissolved carbon dioxide from the water column.",
                "impact": "Shifts chemical ammonium balance toward the toxic unionized ammonia (NH3) gas phase, causing gill filament damage.",
                "action": "1. Dilute with neutral fresh water or apply agricultural gypsum / fermented jaggery-yeast wash to buffer alkalinity.\n2. Control dense phytoplankton blooms.\n3. Re-test pH and unionized ammonia.",
            },
            "low": {
                "title": "Acidic Water Shift Alert: Low pH",
                "why": "Rainfall runoff leaching acid sulfate soils, heavy organic acid accumulation, or carbon dioxide buildup.",
                "impact": "Acid stress, excess gill mucus secretion, respiratory distress, and suppression of nitrifying bacteria.",
                "action": "1. Broadcast agricultural limestone (calcium carbonate, CaCO3) across pond surface at 100-200 kg/acre.\n2. Inspect drainage dikes for acid runoff.\n3. Re-test pH after 2 hours.",
            },
        },
        "turbidity_ntu": {
            "high": {
                "title": "Suspended Solids Alert: Excessive Water Turbidity",
                "why": "Soil erosion runoff, excessive benthic sediment stirring by bottom-foraging fish, or heavy unconsumed feed suspension.",
                "impact": "Blockage of sunlight penetration needed for natural photosynthesis, and gill irritation from abrasive suspended silt.",
                "action": "1. Check pond inlet dikes for runoff erosion.\n2. Apply agricultural gypsum (150-200 kg/ha) or alum if urgent clarification is required.\n3. Reduce aeration intensity that may be dredging pond bottom mud.",
            },
        },
        "ammonia_mg_l": {
            "high": {
                "title": "Toxic Ammonia Alert: Elevated Unionized Ammonia (NH3)",
                "why": "Decomposition of nitrogenous organic matter, uneaten high-protein feed pellets, or overwhelmed nitrifying biofilter capacity.",
                "impact": "Sub-lethal gill epithelial hyperplasia, central nervous system toxicity, impaired osmoregulation, and vulnerability to bacterial septicemia.",
                "action": "1. Immediately halt all feed applications.\n2. Exchange 20-30% of pond water volume with clean, unpolluted water.\n3. Maintain dissolved oxygen >5.0 mg/L to reduce ammonia toxicity.\n4. Apply commercial carbon sources (molasses/probiotics) to stimulate heterotrophic assimilation.",
            },
        },
    },
    "poultry": {
        "indoor_temperature": {
            "high": {
                "title": "Thermal Stress Alert: High Poultry Shed Temperature",
                "why": "High external ambient heat gain, solar radiation on shed roof, or inadequate tunnel exhaust fan capacity.",
                "impact": "Flock panting, respiratory alkalosis, reduced feed consumption, egg shell thinning, and acute heat prostration mortality.",
                "action": "1. Engage all tunnel ventilation exhaust fans at 100% capacity.\n2. Activate evaporative cooling pads and ensure water distribution is uniform across pads.\n3. Add electrolytes (potassium chloride and sodium bicarbonate) to drinking water.\n4. Dim lighting slightly to keep birds calm.",
            },
            "low": {
                "title": "Cold Stress Alert: Low Poultry Shed Temperature",
                "why": "Cold weather front, night draft intrusion, or heater failure in brooding sections.",
                "impact": "Flock huddling, chilling, ascites development, poor uniform weight gain, and increased brooding mortality.",
                "action": "1. Inspect and activate space gas/electric brooder heaters.\n2. Check shed curtains for drafts and seal air leaks.\n3. Ensure minimum ventilation timer runs only enough for air quality without chilling birds.",
            },
        },
        "relative_humidity": {
            "high": {
                "title": "High Humidity Alert: Excessive Shed Moisture",
                "why": "Leaking drinking lines, damp weather, or insufficient air turnover to expel bird exhalation moisture.",
                "impact": "Wet litter capping, severe ammonia release from bacterial litter activity, breast blisters, and coccidiosis outbreaks.",
                "action": "1. Increase minimum ventilation rate to exhaust humid air.\n2. Inspect all nipple drinker lines for pressure regulator leaks.\n3. Top-dress wet litter patches with fresh dry wood shavings or rice husks.",
            },
            "low": {
                "title": "Low Humidity Alert: Dry Shed Air",
                "why": "Intense winter dry heating or extreme arid ambient weather.",
                "impact": "Elevated particulate dust, mucosal dehydration, respiratory irritation, and poor down-feather development.",
                "action": "1. Pulse misting/fogger lines in 30-second cycles to raise shed RH to 55-65%.\n2. Avoid excessive air velocities across young brooding chicks.",
            },
        },
        "ammonia_ppm": {
            "high": {
                "title": "Noxious Gas Alert: Elevated Ammonia (NH3) Concentration",
                "why": "Bacterial decomposition of uric acid in moist litter combined with inadequate shed air exchange.",
                "impact": "Paralysis of tracheal cilia, keratoconjunctivitis (eye burn), respiratory airsacculitis, and stunted body weight.",
                "action": "1. Increase exhaust fan ventilation immediately to purge gas build-up.\n2. Treat wet litter areas with alum or litter acidifier (sodium bisulfate).\n3. Remove heavily caked litter from beneath drinker lines.\n4. Re-check ammonia levels in 45 minutes.",
            },
        },
        "air_quality_index": {
            "high": {
                "title": "Elevated Shed Air Quality Index (MQ-135 Prototype)",
                "why": "Elevated reducing gas / VOC / ammonia-like vapor response detected on ESP32 MQ-135 sensor (GPIO 35).",
                "impact": "Degraded poultry shed air quality can cause respiratory irritation, bird lethargy, and increased disease susceptibility.",
                "action": "1. Increase shed exhaust fan turnover to dilute accumulated gases.\n2. Inspect poultry litter near drinkers for dampness or ammonia buildup.\n3. Note: MQ-135 reports an uncalibrated prototype index rather than gas-specific ppm.",
            },
        },
    },
    "mushroom": {
        "indoor_temperature": {
            "high": {
                "title": "Thermal Overheat Alert: High Cropping Room Temperature",
                "why": "External heat gain or cooling coil malfunction in controlled-environment mushroom room.",
                "impact": "Primordia pinhead abortion, rapid spore discharge, pale elongated stems, and fungal yield collapse.",
                "action": "1. Inspect chilled water circulation / AC compressor cooling system.\n2. Increase humidified cool air injection.\n3. Shield grow room walls and ductwork from external solar exposure.",
            },
            "low": {
                "title": "Thermal Stagnation Alert: Low Growing Room Temperature",
                "why": "Inadequate room heating during winter or chilled air over-circulation.",
                "impact": "Mycelium dormancy, prolonged cropping cycle, hardened fruitbody stipes, and stunted yield.",
                "action": "1. Modulate heating dampers to maintain species-specific fruiting setpoint.\n2. Avoid direct cold air blasts onto delicate pinning beds.",
            },
        },
        "relative_humidity": {
            "high": {
                "title": "Saturation Alert: Excessive Growing Room Relative Humidity",
                "why": "Ultrasonic foggers running continuously without adequate fresh air damper exchange.",
                "impact": "Free water condensation on mushroom caps leading to bacterial blotch (Pseudomonas tolaasii) and cap rotting.",
                "action": "1. Scale back fogger humidification duty cycle to target optimal fruiting range.\n2. Run circulation fans to prevent standing water droplets on mushroom caps.",
            },
            "low": {
                "title": "Desiccation Alert: Low Cropping Room Relative Humidity",
                "why": "Exhaust fans over-venting dry ambient air, or ultrasonic fogger water reservoir depletion.",
                "impact": "Fruitbody cap cracking, dry desiccation of pinheads, and total flush abortion.",
                "action": "1. Check fogger water supply, nozzles, and humidistat sensor.\n2. Increase ultrasonic humidifier output immediately.\n3. Mist grow room floor to boost ambient vapor pressure.",
            },
        },
        "substrate_moisture_index": {
            "low": {
                "title": "Substrate Desiccation Alert: Low Compost / Bag Moisture",
                "why": "Inadequate substrate hydration at bagging or excessive moisture evaporation during fruiting.",
                "impact": "Premature cessation of fungal flushes and lightweight, desiccated mushrooms.",
                "action": "1. Administer light spray hydration to substrate casing layer or straw bags.\n2. Maintain room RH above 85% to halt further substrate moisture loss.",
            },
            "high": {
                "title": "Substrate Waterlogging Alert: Saturated Compost",
                "why": "Over-watering casing soil or poor substrate drainage.",
                "impact": "Anaerobic pocket development, mycelium drowning, and explosive green mold (Trichoderma) outbreaks.",
                "action": "1. Halt all casing spray irrigation immediately.\n2. Increase fresh air ventilation to gently dry substrate surface.",
            },
        },
        "air_quality_index": {
            "high": {
                "title": "Volatile Bio-Gas Alert: Elevated Air Quality Index (MQ-135)",
                "why": "Accumulation of anaerobic substrate fermentation gases or VOC byproducts detected on MQ-135 (GPIO 35).",
                "impact": "Indicates room air stagnation and potential anaerobic rot in uncolonized substrate sections.",
                "action": "1. Increase exhaust fan air changes per hour.\n2. Inspect grow bags for bacterial contamination or sour anaerobic rot.\n3. Note: MQ-135 provides an uncalibrated relative air-quality indicator, not official AQI or CO2 concentration.",
            },
        },
        "nitrogen_mg_kg": {
            "low": {
                "title": "Low Substrate Nitrogen (N) Indicator",
                "why": "Measured extractable substrate Nitrogen reading dropped below the configured NPK probe bound.",
                "impact": "Low available nitrogen can restrict mycelial colonization vigor and lower cumulative flush yield.",
                "action": "1. Inspect substrate C:N formulation and organic bran/manure supplementation history.\n2. Verify physical NPK probe contact with moist substrate before adjusting nutrition.\n3. Note: Field NPK probe mg/kg readings require substrate-extract calibration.",
            },
            "high": {
                "title": "Elevated Substrate Nitrogen (N) Indicator",
                "why": "Measured extractable substrate Nitrogen exceeded the configured NPK probe upper bound.",
                "impact": "Excess soluble nitrogen favors Trichoderma/competitor mold growth and can burn developing mycelium.",
                "action": "1. Avoid extra nitrogen-rich supplementation in upcoming compost/straw batches.\n2. Monitor substrate moisture and airflow closely for competitor mold symptoms.\n3. Note: Field NPK probe mg/kg readings require substrate-extract calibration.",
            },
        },
        "phosphorus_mg_kg": {
            "low": {
                "title": "Low Substrate Phosphorus (P) Indicator",
                "why": "Measured extractable substrate Phosphorus fell below the configured NPK probe lower bound.",
                "impact": "Phosphorus limitation can slow mycelial energy transfer and primordia pinning formation.",
                "action": "1. Verify probe placement and re-test moist substrate zones.\n2. Evaluate balanced mineral supplementation during next compost preparation if lab-confirmed.\n3. Note: Uncalibrated probe readings are advisory prototype indicators.",
            },
            "high": {
                "title": "Elevated Substrate Phosphorus (P) Indicator",
                "why": "Measured extractable substrate Phosphorus exceeded the configured NPK probe upper bound.",
                "impact": "Imbalanced nutrient salt levels may alter substrate conductivity and stress delicate hyphae.",
                "action": "1. Inspect substrate mix uniformity and salt accumulation.\n2. Confirm elevated reading with a laboratory substrate extract before intervention.",
            },
        },
        "potassium_mg_kg": {
            "low": {
                "title": "Low Substrate Potassium (K) Indicator",
                "why": "Measured extractable substrate Potassium fell below the configured NPK probe lower bound.",
                "impact": "Potassium helps regulate mycelial osmotic turgor and fruiting-body firmness.",
                "action": "1. Re-check probe contact across multiple substrate bags/beds.\n2. Review straw/casing mineral balance for subsequent batches if lab-confirmed.\n3. Note: Uncalibrated probe readings require substrate lab verification.",
            },
            "high": {
                "title": "Elevated Substrate Potassium (K) Indicator",
                "why": "Measured extractable substrate Potassium exceeded the configured NPK probe upper bound.",
                "impact": "High soluble potassium/salt concentration can inhibit spore germination and root-zone water uptake.",
                "action": "1. Avoid additional potash/mineral additives.\n2. Inspect substrate moisture homogeneity and drainage.",
            },
        },
    },
}


def _lookup_alert_kb(domain_code: str, parameter_id: str, condition_type: str) -> Dict[str, Any]:
    """Looks up domain-scoped explanation metadata, falling back across domains if needed."""
    entry = DOMAIN_ALERT_KB.get(domain_code, {}).get(parameter_id, {}).get(condition_type)
    if entry:
        return entry
    for dom_map in DOMAIN_ALERT_KB.values():
        if parameter_id in dom_map and condition_type in dom_map[parameter_id]:
            return dom_map[parameter_id][condition_type]
    return {}


class AlertService:
    def __init__(self, db: Optional[Session] = None):
        self.db = db

    def evaluate_telemetry_reading(
        self,
        farm_unit_id: int,
        species_id: str,
        parameter_id: str,
        numeric_value: float,
        unit: str,
        source_type: str = "simulation",
        is_simulated: bool = True,
        recorded_at: Optional[datetime] = None,
    ) -> Optional[AlertItem]:
        """
        Evaluates a single reading against configured species thresholds.
        Creates an alert if a threshold is crossed, or resolves active alerts if back in range.
        Enforces deduplication to prevent repeated duplicate active alerts.
        """
        clean_species = species_id.strip().lower()
        clean_param = parameter_id.strip().lower()
        now = recorded_at or datetime.now(timezone.utc)
        domain_code = SPECIES_TO_DOMAIN.get(clean_species, "aquaculture")
        if domain_code == "mushroom" and clean_param in ("co2_ppm", "substrate_temperature"):
            return None

        # 1. Fetch threshold configuration
        threshold = self._get_threshold(clean_species, clean_param)
        if not threshold:
            return None

        # 2. Check bounds
        severity: Optional[AlertSeverity] = None
        condition_type: Optional[str] = None
        threshold_limit: Optional[float] = None

        val = float(numeric_value)
        # Critical checks
        if threshold.critical_low is not None and val < float(threshold.critical_low):
            severity = AlertSeverity.CRITICAL
            condition_type = "low"
            threshold_limit = float(threshold.critical_low)
        elif threshold.critical_high is not None and val > float(threshold.critical_high):
            severity = AlertSeverity.CRITICAL
            condition_type = "high"
            threshold_limit = float(threshold.critical_high)
        # Warning checks
        elif threshold.warning_low is not None and val < float(threshold.warning_low):
            severity = AlertSeverity.WARNING
            condition_type = "low"
            threshold_limit = float(threshold.warning_low)
        elif threshold.warning_high is not None and val > float(threshold.warning_high):
            severity = AlertSeverity.WARNING
            condition_type = "high"
            threshold_limit = float(threshold.warning_high)

        # 3. If within safe limits: Auto-resolve any existing active alert for this parameter
        if severity is None:
            self._auto_resolve_active_alerts(farm_unit_id, clean_species, clean_param, val, unit)
            return None

        # 4. Check for existing active alert to PREVENT DUPLICATES
        existing_active = self._find_existing_active_alert(
            farm_unit_id, clean_species, clean_param, severity
        )
        if existing_active:
            # Condition persists; update observed value without creating duplicate record
            return self._update_existing_alert_value(existing_active, val, now)

        # 5. Build rich explainable alert details
        kb_entry = _lookup_alert_kb(domain_code, clean_param, condition_type)
        param_name = PARAMETER_NAMES.get(clean_param, clean_param.replace("_", " ").title())
        title = kb_entry.get(
            "title",
            f"{severity.value.upper()}: {param_name} {'below' if condition_type == 'low' else 'above'} threshold"
        )
        why = kb_entry.get(
            "why",
            f"Observed value ({val} {unit}) crossed the {severity.value} limit ({threshold_limit} {unit})."
        )
        impact = kb_entry.get(
            "impact",
            f"Adverse biological stress on {clean_species.replace('_', ' ').title()}."
        )
        action = kb_entry.get(
            "action",
            f"Inspect farm unit #{farm_unit_id} and take corrective action to restore {param_name} to safe range."
        )

        message = (
            f"[{'SIMULATED' if is_simulated else 'HARDWARE'}] {title}: "
            f"Measured {val} {unit} vs {severity.value} limit {threshold_limit} {unit}."
        )

        # 6. Persist alert
        alert_item = self._persist_new_alert(
            farm_unit_id=farm_unit_id,
            species_id=clean_species,
            domain_code=domain_code,
            parameter_id=clean_param,
            parameter_name=param_name,
            title=title,
            severity=severity,
            observed_value=val,
            threshold_limit=threshold_limit,
            unit=unit,
            condition_type=condition_type,
            message=message,
            reason=why,
            impact=impact,
            action=action,
            source_type=source_type,
            is_simulated=is_simulated,
            triggered_at=now,
        )

        return alert_item

    def list_alerts(
        self,
        domain: Optional[str] = None,
        species_id: Optional[str] = None,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        is_simulated: Optional[bool] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[AlertItem], int]:
        """
        Retrieves alerts with multi-dimensional filtering, searching, and pagination.
        """
        # Try database first
        if self.db is not None:
            try:
                query = self.db.query(AlertNotification)

                if domain:
                    clean_d = domain.strip().lower()
                    domain_species = [s for s, d in SPECIES_TO_DOMAIN.items() if d == clean_d]
                    if domain_species:
                        query = query.filter(AlertNotification.species_id.in_(domain_species))

                if species_id:
                    query = query.filter(AlertNotification.species_id == species_id.strip().lower())

                if severity:
                    query = query.filter(AlertNotification.severity == severity.strip().lower())

                if status:
                    clean_st = status.strip().lower()
                    if clean_st == "active":
                        query = query.filter(AlertNotification.is_resolved == False, AlertNotification.is_acknowledged == False)
                    elif clean_st == "acknowledged":
                        query = query.filter(AlertNotification.is_acknowledged == True, AlertNotification.is_resolved == False)
                    elif clean_st == "resolved":
                        query = query.filter(AlertNotification.is_resolved == True)

                if is_simulated is not None:
                    query = query.filter(AlertNotification.is_simulated == is_simulated)

                if search:
                    s_term = f"%{search.strip()}%"
                    query = query.filter(
                        or_(
                            AlertNotification.message.ilike(s_term),
                            AlertNotification.parameter_id.ilike(s_term),
                            AlertNotification.species_id.ilike(s_term),
                        )
                    )

                total = query.count()
                db_alerts = (
                    query.order_by(desc(AlertNotification.triggered_at), desc(AlertNotification.id))
                    .offset(offset)
                    .limit(limit)
                    .all()
                )

                items = [self._to_alert_item(a) for a in db_alerts]
                return items, total
            except Exception:
                pass

        # In-memory fallback
        all_items = list(_IN_MEMORY_ALERTS)
        filtered = []
        for a in reversed(all_items):
            if domain and a.domain_code != domain.strip().lower():
                continue
            if species_id and a.species_id != species_id.strip().lower():
                continue
            if severity and a.severity.value != severity.strip().lower():
                continue
            if status:
                st = status.strip().lower()
                if st == "active" and (a.is_resolved or a.is_acknowledged):
                    continue
                if st == "acknowledged" and (not a.is_acknowledged or a.is_resolved):
                    continue
                if st == "resolved" and not a.is_resolved:
                    continue
            if is_simulated is not None and a.is_simulated != is_simulated:
                continue
            if search:
                s_lower = search.strip().lower()
                if s_lower not in a.message.lower() and s_lower not in a.parameter_id and s_lower not in a.species_id:
                    continue
            filtered.append(a)

        total = len(filtered)
        paginated = filtered[offset : offset + limit]
        return paginated, total

    def get_summary(self) -> AlertSummaryResponse:
        """
        Computes aggregate metrics across active, acknowledged, resolved,
        severity categories, and data origin (hardware vs prototype).
        """
        summary = AlertSummaryResponse()

        # Database aggregation
        if self.db is not None:
            try:
                # Total active = not resolved
                summary.total_active = self.db.query(AlertNotification).filter(
                    AlertNotification.is_resolved == False
                ).count()

                summary.critical_count = self.db.query(AlertNotification).filter(
                    AlertNotification.is_resolved == False,
                    AlertNotification.severity == "critical"
                ).count()

                summary.warning_count = self.db.query(AlertNotification).filter(
                    AlertNotification.is_resolved == False,
                    AlertNotification.severity == "warning"
                ).count()

                summary.info_count = self.db.query(AlertNotification).filter(
                    AlertNotification.is_resolved == False,
                    AlertNotification.severity == "info"
                ).count()

                summary.acknowledged_count = self.db.query(AlertNotification).filter(
                    AlertNotification.is_resolved == False,
                    AlertNotification.is_acknowledged == True
                ).count()

                summary.resolved_count = self.db.query(AlertNotification).filter(
                    AlertNotification.is_resolved == True
                ).count()

                summary.hardware_generated_count = self.db.query(AlertNotification).filter(
                    AlertNotification.is_simulated == False
                ).count()

                summary.prototype_generated_count = self.db.query(AlertNotification).filter(
                    AlertNotification.is_simulated == True
                ).count()

                # By domain
                by_dom: Dict[str, int] = {"aquaculture": 0, "poultry": 0, "mushroom": 0}
                for s_id, d_code in SPECIES_TO_DOMAIN.items():
                    c = self.db.query(AlertNotification).filter(
                        AlertNotification.is_resolved == False,
                        AlertNotification.species_id == s_id
                    ).count()
                    by_dom[d_code] = by_dom.get(d_code, 0) + c
                summary.by_domain = by_dom
                return summary
            except Exception:
                pass

        # In-memory aggregation fallback
        by_dom = {"aquaculture": 0, "poultry": 0, "mushroom": 0}
        for a in _IN_MEMORY_ALERTS:
            if not a.is_resolved:
                summary.total_active += 1
                if a.severity == AlertSeverity.CRITICAL:
                    summary.critical_count += 1
                elif a.severity == AlertSeverity.WARNING:
                    summary.warning_count += 1
                elif a.severity == AlertSeverity.INFO:
                    summary.info_count += 1
                if a.is_acknowledged:
                    summary.acknowledged_count += 1
                by_dom[a.domain_code] = by_dom.get(a.domain_code, 0) + 1
            else:
                summary.resolved_count += 1

            if a.is_simulated:
                summary.prototype_generated_count += 1
            else:
                summary.hardware_generated_count += 1

        summary.by_domain = by_dom
        return summary

    def acknowledge_alert(
        self, alert_id: int, actor: str = "Farm Operator"
    ) -> Optional[AlertItem]:
        now = datetime.now(timezone.utc)
        if self.db is not None:
            try:
                alert = self.db.query(AlertNotification).filter(AlertNotification.id == alert_id).first()
                if alert:
                    alert.is_acknowledged = True
                    alert.acknowledged_at = now
                    alert.acknowledged_by = actor
                    self.db.commit()
                    return self._to_alert_item(alert)
            except Exception:
                self.db.rollback()

        for a in _IN_MEMORY_ALERTS:
            if a.id == alert_id:
                a.is_acknowledged = True
                a.acknowledged_at = now
                a.acknowledged_by = actor
                a.status = AlertStatus.ACKNOWLEDGED
                return a
        return None

    def resolve_alert(
        self, alert_id: int, actor: str = "Farm Operator"
    ) -> Optional[AlertItem]:
        now = datetime.now(timezone.utc)
        if self.db is not None:
            try:
                alert = self.db.query(AlertNotification).filter(AlertNotification.id == alert_id).first()
                if alert:
                    alert.is_resolved = True
                    alert.resolved_at = now
                    alert.resolved_by = actor
                    self.db.commit()
                    return self._to_alert_item(alert)
            except Exception:
                self.db.rollback()

        for a in _IN_MEMORY_ALERTS:
            if a.id == alert_id:
                a.is_resolved = True
                a.resolved_at = now
                a.resolved_by = actor
                a.status = AlertStatus.RESOLVED
                return a
        return None

    def get_alert_by_id(self, alert_id: int) -> Optional[AlertItem]:
        if self.db is not None:
            try:
                alert = self.db.query(AlertNotification).filter(AlertNotification.id == alert_id).first()
                if alert:
                    return self._to_alert_item(alert)
            except Exception:
                pass
        for a in _IN_MEMORY_ALERTS:
            if a.id == alert_id:
                return a
        return None

    # --------------------------------------------------------------------------
    # INTERNAL HELPERS
    # --------------------------------------------------------------------------
    def _get_threshold(self, species_id: str, parameter_id: str) -> Optional[Any]:
        domain_code = SPECIES_TO_DOMAIN.get(species_id, "")
        if self.db is not None:
            try:
                th = self.db.query(AlertThreshold).filter(
                    AlertThreshold.species_id == species_id,
                    AlertThreshold.parameter_id == parameter_id,
                ).order_by(AlertThreshold.id.desc()).first()
                if th:
                    if not (
                        domain_code == "mushroom"
                        and parameter_id == "air_quality_index"
                        and th.warning_high is not None
                        and float(th.warning_high) <= 100.0
                    ):
                        return th
            except Exception:
                pass

        # Static fallback
        spec_data = STATIC_SPECIES_REGISTRY.get(species_id, {})
        for th in spec_data.get("thresholds", []):
            if th.get("parameter_id") == parameter_id:
                class StaticTh:
                    pass
                s = StaticTh()
                s.warning_low = th.get("warning_low")
                s.critical_low = th.get("critical_low")
                s.warning_high = th.get("warning_high")
                s.critical_high = th.get("critical_high")
                s.unit = th.get("unit", "")
                return s
        return None

    def _find_existing_active_alert(
        self, farm_unit_id: int, species_id: str, parameter_id: str, severity: AlertSeverity
    ) -> Optional[Any]:
        if self.db is not None:
            try:
                return self.db.query(AlertNotification).filter(
                    AlertNotification.farm_unit_id == farm_unit_id,
                    AlertNotification.species_id == species_id,
                    AlertNotification.parameter_id == parameter_id,
                    AlertNotification.is_resolved == False,
                ).first()
            except Exception:
                pass
        for a in _IN_MEMORY_ALERTS:
            if (
                a.farm_unit_id == farm_unit_id
                and a.species_id == species_id
                and a.parameter_id == parameter_id
                and not a.is_resolved
            ):
                return a
        return None

    def _auto_resolve_active_alerts(
        self, farm_unit_id: int, species_id: str, parameter_id: str, value: float, unit: str
    ):
        now = datetime.now(timezone.utc)
        if self.db is not None:
            try:
                active_alerts = self.db.query(AlertNotification).filter(
                    AlertNotification.farm_unit_id == farm_unit_id,
                    AlertNotification.species_id == species_id,
                    AlertNotification.parameter_id == parameter_id,
                    AlertNotification.is_resolved == False,
                ).all()
                for a in active_alerts:
                    a.is_resolved = True
                    a.resolved_at = now
                    a.resolved_by = f"System Auto-Recovery (Value: {value} {unit})"
                if active_alerts:
                    self.db.commit()
            except Exception:
                self.db.rollback()

        for a in _IN_MEMORY_ALERTS:
            if (
                a.farm_unit_id == farm_unit_id
                and a.species_id == species_id
                and a.parameter_id == parameter_id
                and not a.is_resolved
            ):
                a.is_resolved = True
                a.resolved_at = now
                a.resolved_by = f"System Auto-Recovery (Value: {value} {unit})"
                a.status = AlertStatus.RESOLVED

    def _update_existing_alert_value(self, existing: Any, val: float, now: datetime) -> AlertItem:
        if isinstance(existing, AlertNotification):
            try:
                existing.observed_value = val
                existing.triggered_at = now
                self.db.commit()
                return self._to_alert_item(existing)
            except Exception:
                self.db.rollback()
        elif isinstance(existing, AlertItem):
            existing.observed_value = val
            existing.triggered_at = now
            return existing
        return self._to_alert_item(existing)

    def _persist_new_alert(
        self,
        farm_unit_id: int,
        species_id: str,
        domain_code: str,
        parameter_id: str,
        parameter_name: str,
        title: str,
        severity: AlertSeverity,
        observed_value: float,
        threshold_limit: float,
        unit: str,
        condition_type: str,
        message: str,
        reason: str,
        impact: str,
        action: str,
        source_type: str,
        is_simulated: bool,
        triggered_at: datetime,
    ) -> AlertItem:
        global _ALERT_ID_COUNTER

        # Persist to MySQL
        if self.db is not None:
            try:
                db_model = AlertNotification(
                    farm_unit_id=farm_unit_id,
                    species_id=species_id,
                    parameter_id=parameter_id,
                    severity=severity.value,
                    observed_value=observed_value,
                    threshold_limit=threshold_limit,
                    unit=unit,
                    message=message,
                    triggered_at=triggered_at,
                    is_acknowledged=False,
                    is_resolved=False,
                    is_simulated=is_simulated,
                    reason=reason,
                    impact=impact,
                    action=action,
                )
                self.db.add(db_model)
                self.db.commit()
                return self._to_alert_item(db_model)
            except Exception as e:
                self.db.rollback()

        # In-memory fallback
        _ALERT_ID_COUNTER += 1
        item = AlertItem(
            id=_ALERT_ID_COUNTER,
            farm_unit_id=farm_unit_id,
            species_id=species_id,
            domain_code=domain_code,
            parameter_id=parameter_id,
            parameter_name=parameter_name,
            title=title,
            severity=severity,
            status=AlertStatus.ACTIVE,
            observed_value=observed_value,
            threshold_limit=threshold_limit,
            unit=unit,
            condition_type=condition_type,
            message=message,
            reason=reason,
            impact=impact,
            action=action,
            triggered_at=triggered_at,
            is_acknowledged=False,
            is_resolved=False,
            source_type=source_type,
            is_simulated=is_simulated,
            created_at=triggered_at,
        )
        _IN_MEMORY_ALERTS.append(item)
        return item

    def _to_alert_item(self, model: AlertNotification) -> AlertItem:
        status = AlertStatus.ACTIVE
        if model.is_resolved:
            status = AlertStatus.RESOLVED
        elif model.is_acknowledged:
            status = AlertStatus.ACKNOWLEDGED

        domain_code = SPECIES_TO_DOMAIN.get(model.species_id, "aquaculture")
        param_name = PARAMETER_NAMES.get(model.parameter_id, model.parameter_id.replace("_", " ").title())

        # Determine condition type
        c_type = "high" if float(model.observed_value) >= float(model.threshold_limit) else "low"
        kb_entry = _lookup_alert_kb(domain_code, model.parameter_id, c_type)

        return AlertItem(
            id=model.id,
            farm_unit_id=model.farm_unit_id,
            species_id=model.species_id,
            domain_code=domain_code,
            parameter_id=model.parameter_id,
            parameter_name=param_name,
            title=getattr(model, "title", None) or kb_entry.get("title", f"{model.severity.upper()}: {param_name}"),
            severity=AlertSeverity(model.severity),
            status=status,
            observed_value=float(model.observed_value),
            threshold_limit=float(model.threshold_limit),
            unit=model.unit,
            condition_type=c_type,
            message=model.message,
            reason=getattr(model, "reason", None) or kb_entry.get("why", "Threshold boundary exceeded."),
            impact=getattr(model, "impact", None) or kb_entry.get("impact", "Potential environmental or health stress."),
            action=getattr(model, "action", None) or kb_entry.get("action", "Inspect farm asset and restore parameter to safe limits."),
            triggered_at=model.triggered_at,
            is_acknowledged=bool(model.is_acknowledged),
            acknowledged_at=model.acknowledged_at,
            acknowledged_by=model.acknowledged_by,
            is_resolved=bool(getattr(model, "is_resolved", False)),
            resolved_at=getattr(model, "resolved_at", None),
            resolved_by=getattr(model, "resolved_by", None),
            source_type="simulation" if getattr(model, "is_simulated", True) else "hardware",
            is_simulated=bool(getattr(model, "is_simulated", True)),
            created_at=model.created_at,
        )

