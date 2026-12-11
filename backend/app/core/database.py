"""
Database Connection & Session Management
Manages SQLAlchemy connection pools, declarative base, and safe session dependencies.
"""
import logging
from typing import Generator, Tuple, Optional
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from backend.app.core.config import settings

logger = logging.getLogger("uvicorn.error")

Base = declarative_base()

_engine = None
_SessionFactory = None


def get_engine():
    global _engine, _SessionFactory
    if _engine is None:
        try:
            _engine = create_engine(
                settings.sync_database_url,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                pool_recycle=settings.DB_POOL_RECYCLE,
                pool_pre_ping=True,
                echo=False,
            )
            _SessionFactory = sessionmaker(
                autocommit=False, autoflush=False, bind=_engine
            )
        except Exception as e:
            logger.warning(f"Could not initialize database engine: {e}")
            _engine = None
            _SessionFactory = None
    return _engine


def get_session_factory():
    get_engine()
    return _SessionFactory


def check_database_connection() -> Tuple[bool, Optional[str]]:
    """
    Safely ping the database without throwing uncaught exceptions or leaking passwords.
    Returns (is_connected: bool, message: Optional[str]).
    """
    engine = get_engine()
    if engine is None:
        return False, "Database engine not initialized. Check credentials in .env."
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1;"))
            return True, "Connected to MySQL 8.0"
    except OperationalError as oe:
        # Avoid leaking credentials in logs or output
        err_str = str(oe.orig) if hasattr(oe, "orig") else str(oe)
        clean_msg = "Database operational error: check host/credentials."
        if "Access denied" in err_str:
            clean_msg = "Access denied: check credentials in .env."
        elif "Can't connect to MySQL server" in err_str:
            clean_msg = "Cannot connect to MySQL server on host/port."
        elif "Unknown database" in err_str:
            clean_msg = "Database smart_farming_db not found. Execute database/schema.sql."
        return False, clean_msg
    except Exception as e:
        return False, f"Database connection error: {type(e).__name__}"


def get_db() -> Generator[Optional[Session], None, None]:
    """
    FastAPI dependency yielding an active SQLAlchemy session.
    Yields None if the database is currently unreachable.
    """
    session_factory = get_session_factory()
    if session_factory is None:
        yield None
        return

    session: Optional[Session] = None
    try:
        session = session_factory()
        yield session
    except SQLAlchemyError as se:
        if session:
            session.rollback()
        raise se
    finally:
        if session:
            session.close()
