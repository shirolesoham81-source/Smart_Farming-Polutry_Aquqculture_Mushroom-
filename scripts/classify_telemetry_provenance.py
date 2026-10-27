import pymysql
from backend.app.core.config import settings

conn = pymysql.connect(
    host=settings.DB_HOST,
    user=settings.DB_USER,
    password=settings.DB_PASSWORD,
    database=settings.DB_NAME,
    port=settings.DB_PORT
)
cur = conn.cursor()

print("=" * 80)
print("CLASSIFICATION OF ALL TELEMETRY RECORDS (IDs 5 to 841)")
print("=" * 80)

# Check distinct historical periods
cur.execute("""
    SELECT 
        CASE 
            WHEN id < 154 THEN 'Period 1: Initial Seed/Provisioning (2026-10-14)'
            WHEN id >= 154 AND id < 176 THEN 'Period 2: Early Hardware Integration Testing (12:02-12:07)'
            WHEN id >= 176 AND id < 618 THEN 'Period 3: UI Redesign & Component Polling (12:24-15:36)'
            WHEN id >= 618 AND id <= 841 THEN 'Period 4: Hardening Pass & Validation Runs (16:02-17:45)'
        END as period,
        COUNT(*) as total_rows,
        MIN(id) as min_id,
        MAX(id) as max_id,
        MIN(created_at) as start_created,
        MAX(created_at) as end_created,
        SUM(CASE WHEN source_type = 'hardware' AND is_simulated = 0 THEN 1 ELSE 0 END) as hw_rows,
        SUM(CASE WHEN source_type = 'simulation' OR is_simulated = 1 THEN 1 ELSE 0 END) as sim_rows
    FROM telemetry_readings
    GROUP BY period
    ORDER BY MIN(id);
""")
periods = cur.fetchall()
for p in periods:
    print(f"\n{p[0]}:")
    print(f"  Count: {p[1]} rows | IDs: {p[2]} - {p[3]} | Created: {p[4]} to {p[5]}")
    print(f"  Hardware: {p[6]} rows | Simulation: {p[7]} rows")

print("\n" + "=" * 80)
print("DETAILED BREAKDOWN BY FARM UNIT & PARAMETER FOR EACH PERIOD")
print("=" * 80)

cur.execute("""
    SELECT 
        CASE 
            WHEN id < 154 THEN 'Period 1 (IDs 5-153)'
            WHEN id >= 154 AND id < 176 THEN 'Period 2 (IDs 154-175)'
            WHEN id >= 176 AND id < 618 THEN 'Period 3 (IDs 176-617)'
            WHEN id >= 618 AND id <= 841 THEN 'Period 4 (IDs 618-841)'
        END as period,
        farm_unit_id,
        species_id,
        parameter_id,
        source_type,
        is_simulated,
        COUNT(*) as cnt,
        ROUND(MIN(numeric_value), 2) as min_val,
        ROUND(MAX(numeric_value), 2) as max_val,
        MIN(unit) as unit
    FROM telemetry_readings
    GROUP BY period, farm_unit_id, species_id, parameter_id, source_type, is_simulated
    ORDER BY MIN(id), farm_unit_id, parameter_id;
""")
rows = cur.fetchall()
current_period = ""
for r in rows:
    if r[0] != current_period:
        current_period = r[0]
        print(f"\n--- {current_period} ---")
    sim_label = "SIM" if r[5] == 1 else "HW"
    print(f"  Unit {r[1]} ({r[2]:<16}) | {r[3]:<26} [{sim_label}] : {r[6]:>3} rows | {r[7]} to {r[8]} {r[9]}")

conn.close()
