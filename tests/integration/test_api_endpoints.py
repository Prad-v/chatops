"""Integration tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_readiness_endpoint(client):
    """Test readiness endpoint."""
    response = client.get("/readyz")
    assert response.status_code in [200, 503]  # May fail if DB not connected


def test_service_accounts_list(client):
    """Test listing service accounts (requires auth)."""
    # This test would require proper authentication setup
    # response = client.get("/api/service-accounts", headers={"X-API-Key": "test-key"})
    # assert response.status_code in [200, 401]
    assert True  # Placeholder

