"""
Pytest Configuration & Database Isolation Fixture
Prevents automated test runs from writing to or contaminating the production MySQL database (smart_farming_db).
"""
import pytest
from backend.main import app
from backend.app.core.database import get_db
from backend.app.repositories.telemetry_repository import _IN_MEMORY_TELEMETRY


@pytest.fixture(autouse=True)
def isolate_test_database(request):
    """
    Autouse fixture that isolates database state for all test cases.
    - Tests in 'test_phase11a4_mysql_persistence.py' and 'test_mysql_persistence_regression.py'
      retain real MySQL access to test live database transactions (and perform isolated teardown).
    - All other tests run in isolated in-memory mode (_IN_MEMORY_TELEMETRY fallback),
      preventing test contamination of smart_farming_db.
    """
    module_name = request.module.__name__ if request.module else ""
    live_modules = (
        "mysql_persistence",
        "test_phase11a5_dashboard_hardware",
        "test_phase7_security_reliability",
    )
    is_live_mysql_test = any(m in module_name for m in live_modules) or (request.node.get_closest_marker("mysql") is not None)

    if not is_live_mysql_test:
        app.dependency_overrides[get_db] = lambda: None
        _IN_MEMORY_TELEMETRY.clear()
        try:
            yield
        finally:
            app.dependency_overrides.pop(get_db, None)
            _IN_MEMORY_TELEMETRY.clear()
    else:
        app.dependency_overrides.pop(get_db, None)
        yield
