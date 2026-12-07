"""
API v1 Router Aggregator
Combines health, domains, species, telemetry, weather, and dashboard routers.
"""
from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    health, domains, species, telemetry, weather, dashboard, prediction, prototype_mode, alerts
)

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(domains.router)
api_router.include_router(species.router)
api_router.include_router(telemetry.router)
api_router.include_router(weather.router)
api_router.include_router(dashboard.router)
api_router.include_router(prediction.router)
api_router.include_router(prototype_mode.router)
api_router.include_router(alerts.router)

