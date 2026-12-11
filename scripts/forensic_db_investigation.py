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

print("=" * 70)
print("1. OVERALL TABLE ROW COUNTS & ID RANGES")
print("=" * 70)
cur.execute("SHOW TABLES;")
tables = [t[0] for t in cur.fetchall()]
for table in tables:
    cur.execute(f"SELECT COUNT(*) FROM `{table}`;")
    cnt = cur.fetchone()[0]
    id_info = ""
    try:
        cur.execute(f"SELECT MIN(id), MAX(id) FROM `{table}`;")
        min_id, max_id = cur.fetchone()
        if min_id is not None:
            id_info = f" | IDs: {min_id} - {max_id}"
    except Exception:
        pass
    print(f"Table `{table}`: {cnt} rows{id_info}")

print("\n" + "=" * 70)
print("2. DISCREPANCY INVESTIGATION: 78 vs 388 ROWS")
print("=" * 70)

# Total rows in telemetry_readings
cur.execute("SELECT COUNT(*), MIN(id), MAX(id) FROM telemetry_readings;")
total_cnt, min_id, max_id = cur.fetchone()
print(f"Total rows in `telemetry_readings`: {total_cnt} (ID {min_id} to {max_id})")

# Breakdown by created_at dates
cur.execute("""
    SELECT DATE(created_at) as dt, COUNT(*), MIN(id), MAX(id)
    FROM telemetry_readings
    GROUP BY dt
    ORDER BY dt;
""")
print("\nBy Creation Date:")
for r in cur.fetchall():
    print(f"  Date {r[0]}: {r[1]} rows (IDs {r[2]} to {r[3]})")

# All clusters on 2026-10-27
cur.execute("""
    SELECT 
        DATE_FORMAT(created_at, '%Y-%m-%d %H:%i') as cluster_time,
        COUNT(*) as row_count,
        MIN(id) as min_id,
        MAX(id) as max_id,
        GROUP_CONCAT(DISTINCT parameter_id ORDER BY parameter_id SEPARATOR ', ') as params,
        GROUP_CONCAT(DISTINCT source_type SEPARATOR ', ') as sources,
        GROUP_CONCAT(DISTINCT is_simulated SEPARATOR ', ') as sim_flags
    FROM telemetry_readings
    WHERE created_at >= '2026-10-27 00:00:00'
    GROUP BY cluster_time
    ORDER BY cluster_time;
""")
clusters = cur.fetchall()
print("\nIngestion Batches/Clusters on 2026-10-27:")
running_total = 0
for c in clusters:
    running_total += c[1]
    print(f"  [{c[0]}] {c[1]} rows (IDs {c[2]}-{c[3]}) | Params: {c[4]} | Sources: {c[5]} (sim={c[6]}) | Cumulative: {running_total}")

print("\n" + "=" * 70)
print("3. EXPLAINING THE 78 COUNT vs 388 COUNT")
print("=" * 70)
# Let's see: where did 78 come from?
# 1) Count of rows from 16:09:52 to 17:45:48? (IDs 684 to 841)?
# 2) Let's check IDs 718 to 841: count = 21 + 22 + 22 + 1 = 66
# 3) Let's check IDs 651 to 841: count = 21 + 22 + 21 + 22 + 22 + 1 = 109
# 4) What about simulated rows on 2026-10-27?
cur.execute("SELECT COUNT(*) FROM telemetry_readings WHERE created_at >= '2026-10-27 00:00:00' AND (source_type = 'simulation' OR is_simulated = 1);")
sim_today = cur.fetchone()[0]
print(f"Simulated rows created on 2026-10-27: {sim_today}")

# 5) What about rows created during the 'Hardening Pass' session?
# In the previous conversation, the user's prompt 10 said:
# "rows in telemetry_readings with source_type='simulation' or is_simulated=1... and rows created by tests or debugging commands during this session"
# Earlier in query_db_contamination.py, we saw:
# "Total simulated rows: 72" or "76"?
cur.execute("SELECT COUNT(*) FROM telemetry_readings WHERE source_type = 'simulation' OR is_simulated = 1;")
sim_all = cur.fetchone()[0]
print(f"Total simulated rows in entire table: {sim_all}")

# How did 78 get calculated in the previous assistant's message?
# In the previous message:
# "The most recent debugging pass (16:15 to 17:45) generated 78 rows (IDs 718-841)"
# Let's count rows between 718 and 841:
cur.execute("SELECT COUNT(*) FROM telemetry_readings WHERE id >= 718 AND id <= 841;")
cnt_718_841 = cur.fetchone()[0]
print(f"Actual count of rows with ID between 718 and 841: {cnt_718_841}")

# What range of IDs actually has exactly 78 rows?
# Let's check:
for start_id in [618, 651, 684, 718, 743]:
    cur.execute(f"SELECT COUNT(*) FROM telemetry_readings WHERE id >= {start_id} AND id <= 841;")
    c = cur.fetchone()[0]
    print(f"  Rows from ID {start_id} to 841: {c}")

# What about rows created after 16:10:00?
cur.execute("SELECT COUNT(*) FROM telemetry_readings WHERE created_at >= '2026-10-27 16:10:00';")
print(f"  Rows with created_at >= 16:10:00: {cur.fetchone()[0]}")

# What about rows created after 16:05:00?
cur.execute("SELECT COUNT(*) FROM telemetry_readings WHERE created_at >= '2026-10-27 16:05:00';")
print(f"  Rows with created_at >= 16:05:00: {cur.fetchone()[0]}")

print("\n" + "=" * 70)
print("4. DETAILED BREAKDOWN OF ALL PRE-SESSION vs SESSION ROWS")
print("=" * 70)
# Rows before 2026-10-27:
cur.execute("SELECT COUNT(*), MIN(id), MAX(id) FROM telemetry_readings WHERE created_at < '2026-10-27 00:00:00';")
pre_today = cur.fetchone()
print(f"Historical records before today: {pre_today[0]} rows (IDs {pre_today[1]}-{pre_today[2]})")

# Rows created today before noon:
cur.execute("SELECT COUNT(*), MIN(id), MAX(id) FROM telemetry_readings WHERE created_at >= '2026-10-27 00:00:00' AND created_at < '2026-10-27 12:00:00';")
today_morning = cur.fetchone()
print(f"Morning session records (Phase 11A.6/7): {today_morning[0]} rows (IDs {today_morning[1]}-{today_morning[2]})")

# Rows created today after noon:
cur.execute("SELECT COUNT(*), MIN(id), MAX(id) FROM telemetry_readings WHERE created_at >= '2026-10-27 12:00:00';")
today_afternoon = cur.fetchone()
print(f"Afternoon session records (Phase 11A.7 / UI redesign / hardening): {today_afternoon[0]} rows (IDs {today_afternoon[1]}-{today_afternoon[2]})")

conn.close()
