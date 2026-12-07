"""
Seed / Update Standardized Domain Parameter Alert Thresholds
Ensures all 12 species have complete, scientifically documented threshold coverage.
Safely updates MySQL 'alert_thresholds' table using ON DUPLICATE KEY UPDATE.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.app.core.database import get_session_factory
from sqlalchemy import text

THRESHOLDS_DATA = [
    # --------------------------------------------------------------------------
    # AQUACULTURE (Domain 1): 5 Parameters for all 4 species
    # --------------------------------------------------------------------------
    # Tilapia
    ("tilapia", "water_temperature", "°C", 22.0, 32.0, 18.0, 36.0, "FAO Cultured Aquatic Species Fact Sheet"),
    ("tilapia", "dissolved_oxygen", "mg/L", 4.0, None, 2.0, None, "FAO Tilapia Factsheet & Univ de Cordoba 2024"),
    ("tilapia", "ph_level", "pH", 6.5, 8.5, 5.5, 9.5, "FAO Tilapia Fact Sheet"),
    ("tilapia", "turbidity_ntu", "NTU", None, 30.0, None, 50.0, "FAO & Boyd (1998) Water Quality Standards"),
    ("tilapia", "ammonia_mg_l", "mg/L", None, 0.05, None, 0.20, "FAO Tilapia Standards (Unionized NH3 basis)"),

    # Rohu
    ("rohu", "water_temperature", "°C", 22.0, 32.0, 18.0, 35.0, "ICAR-CIFA Standards"),
    ("rohu", "dissolved_oxygen", "mg/L", 4.5, None, 3.0, None, "ICAR-CIFA Standards & FWI India"),
    ("rohu", "ph_level", "pH", 6.8, 8.5, 6.2, 9.2, "ICAR-CIFA Standards"),
    ("rohu", "turbidity_ntu", "NTU", None, 25.0, None, 45.0, "ICAR-CIFA Freshwater Aquaculture Manual"),
    ("rohu", "ammonia_mg_l", "mg/L", None, 0.02, None, 0.10, "ICAR-CIFA Carp Standards (Unionized NH3 basis)"),

    # Catla
    ("catla", "water_temperature", "°C", 24.0, 32.0, 20.0, 35.0, "ICAR-CIFA Standards"),
    ("catla", "dissolved_oxygen", "mg/L", 5.0, None, 3.5, None, "ICAR-CIFA Standards (Surface Feeder High DO Demand)"),
    ("catla", "ph_level", "pH", 7.0, 8.5, 6.5, 9.2, "ICAR-CIFA Standards"),
    ("catla", "turbidity_ntu", "NTU", None, 25.0, None, 40.0, "ICAR-CIFA Surface Plankton Feeder Standards"),
    ("catla", "ammonia_mg_l", "mg/L", None, 0.02, None, 0.10, "ICAR-CIFA Standards (Unionized NH3 basis)"),

    # Common Carp
    ("common_carp", "water_temperature", "°C", 18.0, 28.0, 12.0, 32.0, "FAO Species Catalogue (Benthic Feeder)"),
    ("common_carp", "dissolved_oxygen", "mg/L", 4.0, None, 2.0, None, "FAO Common Carp Standards"),
    ("common_carp", "ph_level", "pH", 6.8, 8.2, 6.0, 9.0, "FAO Standards"),
    ("common_carp", "turbidity_ntu", "NTU", None, 35.0, None, 60.0, "FAO (Benthic Foraging Tolerance)"),
    ("common_carp", "ammonia_mg_l", "mg/L", None, 0.05, None, 0.15, "FAO Fisheries Technical Paper (Unionized NH3 basis)"),

    # --------------------------------------------------------------------------
    # POULTRY (Domain 2): 3 Parameters for all 4 species
    # --------------------------------------------------------------------------
    # Broiler Chicken
    ("broiler_chicken", "indoor_temperature", "°C", 18.0, 26.0, 14.0, 32.0, "Cobb 500 Broiler Management Guide"),
    ("broiler_chicken", "relative_humidity", "%", 50.0, 70.0, 40.0, 80.0, "Cobb 500 & ICAR-DPR Standards"),
    ("broiler_chicken", "ammonia_ppm", "ppm", None, 15.0, None, 25.0, "ICAR-DPR Standards"),

    # Layer Chicken
    ("layer_chicken", "indoor_temperature", "°C", 18.0, 25.0, 14.0, 30.0, "Hy-Line International & ICAR-DPR Guidelines"),
    ("layer_chicken", "relative_humidity", "%", 45.0, 65.0, 35.0, 75.0, "Hy-Line Management Guide"),
    ("layer_chicken", "ammonia_ppm", "ppm", None, 15.0, None, 25.0, "ICAR-DPR Layer Housing Guidelines"),

    # Country Chicken / Desi
    ("country_chicken_desi", "indoor_temperature", "°C", 16.0, 32.0, 12.0, 36.0, "ICAR-DPR Indigenous Chicken Standards"),
    ("country_chicken_desi", "relative_humidity", "%", 40.0, 75.0, 30.0, 85.0, "ICAR-DPR Rural Poultry Guidelines"),
    ("country_chicken_desi", "ammonia_ppm", "ppm", None, 10.0, None, 20.0, "ICAR-DPR Standards (Semi-Open Shed)"),

    # Turkey
    ("turkey", "indoor_temperature", "°C", 16.0, 24.0, 12.0, 28.0, "ICAR-CARI Technical Bulletins (High Body Mass)"),
    ("turkey", "relative_humidity", "%", 45.0, 65.0, 35.0, 75.0, "ICAR-CARI Turkey Housing Norms"),
    ("turkey", "ammonia_ppm", "ppm", None, 15.0, None, 25.0, "ICAR-CARI Standards"),

    # --------------------------------------------------------------------------
    # MUSHROOM (Domain 3): 5 Parameters for all 4 species
    # --------------------------------------------------------------------------
    # Oyster Mushroom
    ("oyster_mushroom", "indoor_temperature", "°C", 18.0, 26.0, 14.0, 30.0, "ICAR-DMR Solan / Elsevier ATECH 2024"),
    ("oyster_mushroom", "relative_humidity", "%", 80.0, 95.0, 70.0, 99.0, "ICAR-DMR Standards"),
    ("oyster_mushroom", "substrate_moisture_index", "index", 60.0, 80.0, 50.0, 88.0, "ICAR-DMR (Substrate Moisture Index)"),
    ("oyster_mushroom", "air_quality_index", "index", None, 50.0, None, 80.0, "Agrisense MQ-135 Gas Index Baseline"),
    ("oyster_mushroom", "co2_ppm", "ppm", None, 900.0, None, 1500.0, "ICAR-DMR Standards (<800-1000 ppm during fruiting)"),

    # Button Mushroom
    ("button_mushroom", "indoor_temperature", "°C", 14.0, 20.0, 10.0, 24.0, "ICAR-DMR Solan Guidelines (Cool-Season Species)"),
    ("button_mushroom", "relative_humidity", "%", 82.0, 92.0, 75.0, 98.0, "ICAR-DMR Cropping Specifications"),
    ("button_mushroom", "substrate_moisture_index", "index", 62.0, 72.0, 55.0, 78.0, "ICAR-DMR Compost Standards"),
    ("button_mushroom", "air_quality_index", "index", None, 50.0, None, 80.0, "Agrisense MQ-135 Gas Index Baseline"),
    ("button_mushroom", "co2_ppm", "ppm", None, 1000.0, None, 1800.0, "ICAR-DMR Standards (Cropping Phase Venting)"),

    # Milky Mushroom
    ("milky_mushroom", "indoor_temperature", "°C", 28.0, 35.0, 24.0, 38.0, "TNAU & ICAR-DMR Tropical Mushroom Package"),
    ("milky_mushroom", "relative_humidity", "%", 78.0, 88.0, 70.0, 95.0, "TNAU / ICAR-DMR Standards"),
    ("milky_mushroom", "substrate_moisture_index", "index", 58.0, 70.0, 50.0, 78.0, "ICAR-DMR Casing Norms"),
    ("milky_mushroom", "air_quality_index", "index", None, 55.0, None, 85.0, "Agrisense MQ-135 Gas Index Baseline"),
    ("milky_mushroom", "co2_ppm", "ppm", None, 1200.0, None, 2000.0, "TNAU Package of Practices (Tropical Fruiting)"),

    # Shiitake
    ("shiitake", "indoor_temperature", "°C", 16.0, 22.0, 12.0, 26.0, "ICAR-DMR Hardwood Block Manual"),
    ("shiitake", "relative_humidity", "%", 80.0, 90.0, 70.0, 95.0, "ICAR-DMR Fruiting Standards"),
    ("shiitake", "substrate_moisture_index", "index", 55.0, 68.0, 48.0, 75.0, "Hardwood Substrate Standards"),
    ("shiitake", "air_quality_index", "index", None, 50.0, None, 80.0, "Agrisense MQ-135 Gas Index Baseline"),
    ("shiitake", "co2_ppm", "ppm", None, 1000.0, None, 1600.0, "Commercial Hardwood Fruiting Guidelines"),
]

def seed_thresholds():
    session_factory = get_session_factory()
    session = session_factory()
    try:
        inserted = 0
        updated = 0
        for item in THRESHOLDS_DATA:
            species_id, param_id, unit, w_low, w_high, c_low, c_high, prov = item
            sql = text("""
                INSERT INTO alert_thresholds
                (species_id, parameter_id, unit, warning_low, warning_high, critical_low, critical_high, provenance_source)
                VALUES (:species_id, :param_id, :unit, :w_low, :w_high, :c_low, :c_high, :prov)
                ON DUPLICATE KEY UPDATE
                    unit = VALUES(unit),
                    warning_low = VALUES(warning_low),
                    warning_high = VALUES(warning_high),
                    critical_low = VALUES(critical_low),
                    critical_high = VALUES(critical_high),
                    provenance_source = VALUES(provenance_source)
            """)
            session.execute(sql, {
                "species_id": species_id,
                "param_id": param_id,
                "unit": unit,
                "w_low": w_low,
                "w_high": w_high,
                "c_low": c_low,
                "c_high": c_high,
                "prov": prov,
            })
            inserted += 1
        session.commit()
        print(f"Successfully processed {inserted} standardized thresholds across all 12 species.")
        
        # Check total thresholds now
        total = session.execute(text("SELECT COUNT(*) FROM alert_thresholds")).scalar()
        print(f"Total alert_thresholds count in MySQL: {total}")
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()

if __name__ == "__main__":
    seed_thresholds()

