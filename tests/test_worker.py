from unittest.mock import MagicMock, patch

import httpx

from worker.worker import evaluate_service_health, run_cycle


def test_evaluate_service_health_success():
    mock_response = MagicMock(status_code=200)
    with patch("worker.worker.httpx.get", return_value=mock_response):
        is_healthy, elapsed_ms, status_code, inc_type, _, _ = (
            evaluate_service_health("http://example.com/health")
        )

    assert is_healthy is True
    assert status_code == 200
    assert inc_type is None
    assert elapsed_ms >= 0


def test_evaluate_service_health_http_error():
    mock_response = MagicMock(status_code=500)
    with patch("worker.worker.httpx.get", return_value=mock_response):
        is_healthy, _, status_code, inc_type, severity, details = (
            evaluate_service_health("http://example.com/health")
        )

    assert is_healthy is False
    assert status_code == 500
    assert inc_type == "HTTP_ERROR"
    assert severity == "HIGH"
    assert "500" in details


def test_evaluate_service_health_unreachable():
    with patch(
        "worker.worker.httpx.get",
        side_effect=httpx.ConnectError("Connection refused"),
    ):
        is_healthy, _, status_code, inc_type, severity, _ = (
            evaluate_service_health("http://unreachable:9999/health")
        )

    assert is_healthy is False
    assert status_code is None
    assert inc_type == "SERVICE_UNREACHABLE"
    assert severity == "CRITICAL"


def test_worker_run_cycle_checks_all_services():
    mock_session = MagicMock()
    mock_session.__enter__.return_value = mock_session
    mock_session.scalars.return_value.all.return_value = [MagicMock(), MagicMock()]
    mock_session.scalar.return_value = 0

    with patch("worker.worker.check_db_connection", return_value=True), patch(
        "worker.worker.SessionLocal", return_value=mock_session
    ), patch("worker.worker.process_service_check", return_value=True) as mock_check:
        count = run_cycle()

    assert count == 2
    assert mock_check.call_count == 2
