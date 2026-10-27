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

print("=== 1. ROWS ON farm_unit_id=3 WITH source_type='simulation' OR is_simulated=1 ===")
cur.execute("""
    SELECT id, farm_unit_id, parameter_id, source_type, is_simulated, recorded_at, created_at
    FROM telemetry_readings
    WHERE farm_unit_id = 3 AND (source_type = 'simulation' OR is_simulated = 1)
    ORDER BY id ASC
""")
rows = cur.fetchall()
print(f"Total matching rows: {len(rows)}")
for r in rows:
    print(f"id={r[0]}, unit={r[1]}, parameter={r[2]}, source_type={r[3]}, is_simulated={r[4]}, recorded_at={r[5]}, created_at={r[6]}")

print("\n=== 2. ALL ROWS ON farm_unit_id=3 WITH parameter_id='substrate_temperature' ===")
cur.execute("""
    SELECT id, farm_unit_id, parameter_id, source_type, is_simulated, recorded_at, created_at
    FROM telemetry_readings
    WHERE farm_unit_id = 3 AND parameter_id = 'substrate_temperature'
    ORDER BY id ASC
""")
rows = cur.fetchall()
print(f"Total matching rows: {len(rows)}")
for r in rows:
    print(f"id={r[0]}, unit={r[1]}, parameter={r[2]}, source_type={r[3]}, is_simulated={r[4]}, recorded_at={r[5]}, created_at={r[6]}")

print("\n=== 3. ALL ROWS IN telemetry_readings WITH source_type='simulation' OR is_simulated=1 ===")
cur.execute("""
    SELECT id, farm_unit_id, parameter_id, source_type, is_simulated, recorded_at, created_at
    FROM telemetry_readings
    WHERE source_type = 'simulation' OR is_simulated = 1
    ORDER BY id ASC
""")
all_sim = cur.fetchall()
print(f"Total simulated rows: {len(all_sim)}")
for r in all_sim:
    print(f"id={r[0]}, unit={r[1]}, parameter={r[2]}, source_type={r[3]}, is_simulated={r[4]}, recorded_at={r[5]}, created_at={r[6]}")

print("\n=== 4. ROWS CREATED DURING THIS SESSION (created_at >= '2026-10-27 00:00:00') ===")
cur.execute("""
    SELECT id, farm_unit_id, parameter_id, source_type, is_simulated, recorded_at, created_at
    FROM telemetry_readings
    WHERE created_at >= '2026-10-27 00:00:00'
    ORDER BY id ASC
""")
session_rows = cur.fetchall()
print(f"Total session rows created: {len(session_rows)}")
for r in session_rows:
    print(f"id={r[0]}, unit={r[1]}, parameter={r[2]}, source_type={r[3]}, is_simulated={r[4]}, recorded_at={r[5]}, created_at={r[6]}")

conn.close()
