"""
FastAPI Main Application Entrypoint
AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming
"""
from contextlib import asynccontextmanager
import logging
from pathlib import Path
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.core.config import settings
from backend.app.core.database import check_database_connection
from backend.app.api.v1.api_router import api_router
from backend.app.schemas.common import ErrorResponse

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logging
    logger.info(f"Starting {settings.APP_NAME} in [{settings.APP_ENV}] mode.")
    is_connected, msg = check_database_connection()
    if is_connected:
        logger.info(f"MySQL 8.0 connection verified: {msg}")
    else:
        logger.warning(f"MySQL 8.0 not reachable at startup: {msg}. Operating with resilient memory cache.")
    yield
    # Shutdown logging
    logger.info(f"Shutting down {settings.APP_NAME}.")


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Production-grade REST API backend for integrated precision agriculture monitoring "
        "spanning Aquaculture (Tilapia, Rohu, Catla, Carp), Poultry (Broiler, Layer, Desi, Turkey), "
        "and Mushroom Farming (Oyster, Button, Milky, Shiitake) with IoT telemetry and weather intelligence."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/api/v1/openapi.json",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security Response Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    # Prevent stale HTML/CSS/JS caching on UI routes so navigation/layout changes appear immediately
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


# Custom validation exception handler for clear error responses
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    clean_errors = []
    for err in errors:
        loc = [str(x) for x in err.get("loc", [])]
        clean_errors.append({
            "field": ".".join(loc),
            "message": err.get("msg", "Validation error"),
            "type": err.get("type", "value_error"),
        })
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse(
            success=False,
            error="Validation Error: Invalid payload attributes",
            details=clean_errors,
        ).model_dump(),
    )


# Global unhandled exception handler to prevent traceback and credential leaks
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            success=False,
            error="Internal Server Error: An unexpected error occurred while processing the request.",
            details=[{"type": type(exc).__name__, "message": "Internal error occurred. Details logged safely."}],
        ).model_dump(),
    )


# Attach API v1 Router
app.include_router(api_router, prefix="/api/v1")

# Resolve Frontend Directory
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

# Mount Static Asset Directories (configured without shadowing API endpoints)
if (FRONTEND_DIR / "css").exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
if (FRONTEND_DIR / "js").exists():
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


# Dashboard UI Page Routes
@app.get("/", tags=["Dashboard UI"])
def get_overview_page():
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "Overview frontend page not found"}


@app.get("/overview", tags=["Dashboard UI"], include_in_schema=False)
@app.get("/index.html", tags=["Dashboard UI"], include_in_schema=False)
def get_overview_alias():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/aquaculture", tags=["Dashboard UI"])
@app.get("/aquaculture.html", tags=["Dashboard UI"], include_in_schema=False)
def get_aquaculture_page():
    return FileResponse(FRONTEND_DIR / "aquaculture.html")


@app.get("/poultry", tags=["Dashboard UI"])
@app.get("/poultry.html", tags=["Dashboard UI"], include_in_schema=False)
def get_poultry_page():
    return FileResponse(FRONTEND_DIR / "poultry.html")


@app.get("/mushroom", tags=["Dashboard UI"])
@app.get("/mushroom.html", tags=["Dashboard UI"], include_in_schema=False)
def get_mushroom_page():
    return FileResponse(FRONTEND_DIR / "mushroom.html")


@app.get("/alerts", tags=["Dashboard UI"])
@app.get("/alerts.html", tags=["Dashboard UI"], include_in_schema=False)
def get_alerts_page():
    alerts_file = FRONTEND_DIR / "alerts.html"
    if alerts_file.exists():
        return FileResponse(alerts_file)
    return {"message": "Alerts frontend page not found"}


@app.get("/api", tags=["Root"])
def root_api_info():
    return {
        "app": settings.APP_NAME,
        "version": "1.0.0",
        "status": "online",
        "documentation": "/docs",
        "health_check": "/api/v1/health",
        "domains_api": "/api/v1/domains",
        "species_api": "/api/v1/species",
        "telemetry_api": "/api/v1/telemetry",
        "weather_api": "/api/v1/weather/current",
        "dashboard_api": "/api/v1/dashboard/summary",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
    )
