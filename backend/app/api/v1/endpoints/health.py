"""
Health Endpoint
Reports system status, runtime environment, and database connectivity.
Strictly safeguards security: never exposes passwords, usernames, or internal paths.
"""
from fastapi import APIRouter
from backend.app.core.config import settings
from backend.app.core.database import check_database_connection
from backend.app.schemas.common import APIResponse

router = APIRouter(tags=["Health"])


@router.get("/health")
def get_health():
    is_db_connected, db_message = check_database_connection()

    storage_mode = "persistent_mysql" if is_db_connected else "ephemeral_memory"
    db_info = {
        "status": "connected" if is_db_connected else "disconnected",
        "storage_mode": storage_mode,
        "is_persistent": is_db_connected,
        "engine": "mysql-8.0",
        "host": settings.DB_HOST,
        "database": settings.DB_NAME,
        "note": db_message if not is_db_connected else "Operating normally with MySQL persistence",
    }

    status = "healthy" if is_db_connected else "degraded"

    return {
        "status": status,
        "storage_mode": storage_mode,
        "is_persistent": is_db_connected,
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database": db_info,
        "weather_service": {
            "mode": "mock" if settings.WEATHER_MOCK_MODE else "live",
            "provider": settings.WEATHER_API_PROVIDER,
        },
    }
