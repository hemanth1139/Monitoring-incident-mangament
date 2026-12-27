from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.database.session import get_db
from app.main import app


def test_root_returns_service_info():
    with patch("app.main.init_db"):
        with TestClient(app) as client:
            response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "running"
    assert "service" in data
    assert "version" in data


def test_health_returns_healthy():
    with patch("app.main.init_db"):
        with TestClient(app) as client:
            response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_ready_returns_200_when_db_connected():
    with patch("app.main.init_db"), patch(
        "app.main.check_db_connection", return_value=True
    ):
        with TestClient(app) as client:
            response = client.get("/ready")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["database"] == "connected"


def test_ready_returns_503_when_db_unavailable():
    with patch("app.main.init_db"), patch(
        "app.main.check_db_connection", side_effect=RuntimeError("db down")
    ):
        with TestClient(app) as client:
            response = client.get("/ready")

    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "not_ready"
    assert data["database"] == "unavailable"


def test_register_service_rejects_invalid_url():
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        with patch("app.main.init_db"):
            with TestClient(app) as client:
                response = client.post(
                    "/services", json={"name": "bad", "url": "not-a-url"}
                )
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_list_services_returns_services():
    now = datetime.now(timezone.utc)
    fake_service = SimpleNamespace(
        id=1,
        name="api-self",
        url="http://api:8000/health",
        status="HEALTHY",
        last_checked_at=now,
        last_response_time_ms=12.5,
        last_status_code=200,
        created_at=now,
    )
    mock_db = MagicMock()
    mock_db.scalars.return_value.all.return_value = [fake_service]

    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        with patch("app.main.init_db"):
            with TestClient(app) as client:
                response = client.get("/services")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "api-self"
        assert data[0]["status"] == "HEALTHY"
    finally:
        app.dependency_overrides.clear()


def test_metrics_endpoint_returns_prometheus_text():
    mock_db = MagicMock()
    mock_db.scalar.return_value = 2
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        with patch("app.main.init_db"):
            with TestClient(app) as client:
                response = client.get("/metrics")
        assert response.status_code == 200
        assert "active_incidents_count 2.0" in response.text
        assert "api_requests_total" in response.text
    finally:
        app.dependency_overrides.clear()
