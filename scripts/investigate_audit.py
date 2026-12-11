import json
from backend.app.core.database import get_db, settings
from sqlalchemy import text

db = next(get_db())

# 1. Active connection identity
conn_info = db.execute(text("SELECT DATABASE(), USER(), @@hostname, @@port, VERSION()")).first()
print("=== ACTIVE MYSQL CONNECTION IDENTITY ===")
print(f"Database Name: {conn_info[0]}")
print(f"Current User:  {conn_info[1]}")
print(f"Server Host:   {conn_info[2]}")
print(f"Server Port:   {conn_info[3]}")
print(f"MySQL Version: {conn_info[4]}")
print(f"Settings DB URL: host={settings.DB_HOST}, port={settings.DB_PORT}, db={settings.DB_NAME}, user={settings.DB_USER}")

# 2. Live MySQL MIN, MAX, COUNT
sql_stats = db.execute(text("SELECT MIN(id), MAX(id), COUNT(*) FROM telemetry_readings")).first()
print("\n=== LIVE MYSQL `telemetry_readings` STATS ===")
print(f"MIN(id):  {sql_stats[0]}")
print(f"MAX(id):  {sql_stats[1]}")
print(f"COUNT(*): {sql_stats[2]}")

# 3. Check backup_pre_migration.json
with open("database/backup_pre_migration.json", "r", encoding="utf-8") as f:
    backup_data = json.load(f)

backup_records = backup_data["telemetry_readings"]
print("\n=== PRE-MIGRATION BACKUP `telemetry_readings` STATS ===")
print(f"COUNT: {len(backup_records)}")
print(f"First record raw: id={backup_records[0]['id']} (type: {type(backup_records[0]['id']).__name__})")
print(f"Last record raw:  id={backup_records[-1]['id']} (type: {type(backup_records[-1]['id']).__name__})")

# String comparison vs Integer comparison demonstration
str_min = min(r["id"] for r in backup_records)
str_max = max(r["id"] for r in backup_records)
int_min = min(int(r["id"]) for r in backup_records)
int_max = max(int(r["id"]) for r in backup_records)

print(f"String comparison (LEXICOGRAPHICAL): min='{str_min}', max='{str_max}'")
print(f"Integer comparison (NUMERICAL):       MIN(id)={int_min}, MAX(id)={int_max}")

# Verify exact ID correspondence for all 558 backup records in live MySQL
all_backup_ids = [int(r["id"]) for r in backup_records]
live_rows_for_backup = db.execute(
    text("SELECT id FROM telemetry_readings WHERE id IN :ids"),
    {"ids": tuple(all_backup_ids)}
).scalars().all()

print(f"\nExact 558 ID match in live DB: {len(live_rows_for_backup)} / {len(all_backup_ids)}")
print(f"Are all backup IDs present in live DB? {set(all_backup_ids) == set(live_rows_for_backup)}")

db.close()

