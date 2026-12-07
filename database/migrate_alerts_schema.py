"""
Safe, Repeatable Database Schema Migration for Alert Notifications
Adds lifecycle tracking (is_resolved, resolved_at, resolved_by, is_simulated)
and structured explanation fields (reason, impact, action) non-destructively.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.app.core.database import get_session_factory
from sqlalchemy import text

def run_migration():
    session_factory = get_session_factory()
    if session_factory is None:
        raise RuntimeError("Database engine not initialized")
    session = session_factory()
    try:
        # Check existing columns in alert_notifications
        result = session.execute(text(
            "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = 'smart_farming_db' AND TABLE_NAME = 'alert_notifications'"
        )).fetchall()
        existing_cols = {r[0] for r in result}
        print(f"Existing columns in alert_notifications: {sorted(list(existing_cols))}")

        columns_to_add = [
            ("is_resolved", "BOOLEAN NOT NULL DEFAULT FALSE"),
            ("resolved_at", "TIMESTAMP NULL"),
            ("resolved_by", "VARCHAR(100) NULL"),
            ("is_simulated", "BOOLEAN NOT NULL DEFAULT FALSE"),
            ("reason", "TEXT NULL"),
            ("impact", "TEXT NULL"),
            ("action", "TEXT NULL"),
        ]

        for col_name, col_def in columns_to_add:
            if col_name not in existing_cols:
                print(f"Adding column '{col_name}'...")
                session.execute(text(f"ALTER TABLE `alert_notifications` ADD COLUMN `{col_name}` {col_def}"))
            else:
                print(f"Column '{col_name}' already exists, skipping.")

        # Check existing indexes
        idx_result = session.execute(text(
            "SELECT INDEX_NAME FROM INFORMATION_SCHEMA.STATISTICS "
            "WHERE TABLE_SCHEMA = 'smart_farming_db' AND TABLE_NAME = 'alert_notifications'"
        )).fetchall()
        existing_indexes = {r[0] for r in idx_result}

        if "idx_alert_resolved" not in existing_indexes:
            print("Adding index 'idx_alert_resolved'...")
            session.execute(text("ALTER TABLE `alert_notifications` ADD INDEX `idx_alert_resolved` (`is_resolved`)"))
        if "idx_alert_sim" not in existing_indexes:
            print("Adding index 'idx_alert_sim'...")
            session.execute(text("ALTER TABLE `alert_notifications` ADD INDEX `idx_alert_sim` (`is_simulated`)"))

        session.commit()

        # Verify final columns
        final_cols = session.execute(text(
            "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = 'smart_farming_db' AND TABLE_NAME = 'alert_notifications'"
        )).fetchall()
        print(f"Migration completed successfully. Final columns: {[r[0] for r in final_cols]}")
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()

if __name__ == "__main__":
    run_migration()
