from fastapi.testclient import TestClient
from backend.main import app
def test_expected_api_routes_exist():
    paths={r.path for r in app.routes}
    assert {"/api/health","/api/orders","/api/chaos/experiments","/api/reports/latest"} <= paths
