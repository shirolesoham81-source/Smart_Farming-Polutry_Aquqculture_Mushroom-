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
cur.execute('SHOW TABLES;')
tables = [t[0] for t in cur.fetchall()]
print('=== Database Tables and Row Counts ===')
for table in tables:
    cur.execute(f'SELECT count(*) FROM {table}')
    cnt = cur.fetchone()[0]
    print(f'Table {table}: {cnt} rows')

cur.execute('SELECT min(id), max(id) FROM telemetry_readings')
min_id, max_id = cur.fetchone()
print(f'telemetry_readings ID range: min={min_id}, max={max_id}')

cur.execute("SELECT source_type, is_simulated, count(*) FROM telemetry_readings GROUP BY source_type, is_simulated")
for r in cur.fetchall():
    print(f'  source_type={r[0]}, is_simulated={r[1]}: {r[2]} rows')

cur.execute("""
    SELECT count(*) FROM telemetry_readings 
    WHERE farm_unit_id = 3 AND parameter_id = 'substrate_temperature'
""")
sub_cnt = cur.fetchone()[0]
print(f'telemetry_readings substrate_temperature on unit 3: {sub_cnt} rows')

conn.close()
