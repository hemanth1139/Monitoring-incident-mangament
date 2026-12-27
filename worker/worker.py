import logging
import signal
import time
from typing import Optional

import httpx
from prometheus_client import start_http_server
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import SessionLocal, check_db_connection, init_db
from app.metrics import (
    active_incidents_count,
    health_checks_total,
    worker_check_duration_seconds,
    worker_check_failures_total,
)
from app.models.monitoring import Incident, MonitoredService, utc_now

logging.basicConfig(
    level=settings.log_level.upper(),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("monitoring-worker")

_running = True


def _handle_shutdown(signum: int, _frame) -> None:
    global _running
    logger.info("Received signal %s, shutting down worker...", signum)
    _running = False


def evaluate_service_health(
    url: str,
) -> tuple[bool, float, Optional[int], Optional[str], str, Optional[str]]:
    """Ping a service URL and classify its health and response latency."""
    start = time.perf_counter()
    try:
        response = httpx.get(url, timeout=settings.request_timeout_seconds)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
    except httpx.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return (
            False,
            elapsed_ms,
            None,
            "SERVICE_UNREACHABLE",
            "CRITICAL",
            f"Request failed: {exc}",
        )

    if response.status_code >= 400:
        return (
            False,
            elapsed_ms,
            response.status_code,
            "HTTP_ERROR",
            "HIGH",
            f"Returned HTTP {response.status_code}",
        )

    if elapsed_ms > settings.latency_threshold_ms:
        return (
            False,
            elapsed_ms,
            response.status_code,
            "HIGH_LATENCY",
            "MEDIUM",
            f"Response time {elapsed_ms:.1f}ms exceeded threshold {settings.latency_threshold_ms:.1f}ms",
        )

    return True, elapsed_ms, response.status_code, None, "LOW", None


def process_service_check(session: Session, service: MonitoredService) -> bool:
    """Check one service, update its status, and manage its incident lifecycle."""
    now = utc_now()
    (
        is_healthy,
        elapsed_ms,
        status_code,
        incident_type,
        severity,
        details,
    ) = evaluate_service_health(service.url)

    service.last_checked_at = now
    service.last_response_time_ms = round(elapsed_ms, 2)
    service.last_status_code = status_code

    worker_check_duration_seconds.labels(service=service.name).observe(
        elapsed_ms / 1000.0
    )

    open_incident = session.scalar(
        select(Incident).where(
            Incident.service_id == service.id,
            Incident.status == "OPEN",
        )
    )

    if is_healthy:
        service.status = "HEALTHY"
        health_checks_total.labels(service=service.name, outcome="success").inc()

        if open_incident is not None:
            open_incident.status = "RECOVERED"
            open_incident.recovered_at = now
            open_incident.last_updated_at = now
            logger.info(
                "Incident recovered | service=%s incident_id=%d",
                service.name,
                open_incident.id,
            )
    else:
        service.status = "UNHEALTHY"
        failure_type = incident_type or "UNKNOWN"
        health_checks_total.labels(service=service.name, outcome="failure").inc()
        worker_check_failures_total.labels(
            service=service.name, incident_type=failure_type
        ).inc()

        if open_incident is not None:
            # Update the existing open incident instead of creating duplicates
            open_incident.incident_type = failure_type
            open_incident.severity = severity
            open_incident.details = details
            open_incident.last_updated_at = now
            logger.warning(
                "Ongoing incident updated | service=%s incident_id=%d type=%s",
                service.name,
                open_incident.id,
                failure_type,
            )
        else:
            new_incident = Incident(
                service_id=service.id,
                incident_type=failure_type,
                severity=severity,
                status="OPEN",
                details=details,
                first_detected_at=now,
                last_updated_at=now,
            )
            session.add(new_incident)
            logger.error(
                "New incident opened | service=%s type=%s severity=%s details=%s",
                service.name,
                failure_type,
                severity,
                details,
            )

    return is_healthy


def run_cycle() -> int:
    """Execute one polling cycle across all configured services."""
    check_db_connection()
    with SessionLocal() as session:
        services = list(
            session.scalars(
                select(MonitoredService).order_by(MonitoredService.id)
            ).all()
        )
        for service in services:
            process_service_check(session, service)

        session.commit()

        open_count = (
            session.scalar(
                select(func.count())
                .select_from(Incident)
                .where(Incident.status == "OPEN")
            )
            or 0
        )
        active_incidents_count.set(open_count)

    logger.info(
        "Worker check cycle completed | checked_services=%d open_incidents=%d",
        len(services),
        open_count,
    )
    return len(services)


def main() -> None:
    """Start the background monitoring worker and its Prometheus metrics server."""
    signal.signal(signal.SIGINT, _handle_shutdown)
    signal.signal(signal.SIGTERM, _handle_shutdown)

    logger.info(
        "Starting monitoring worker (interval=%ss, metrics_port=%d)",
        settings.worker_interval_seconds,
        settings.worker_metrics_port,
    )
    init_db()
    start_http_server(settings.worker_metrics_port)

    while _running:
        try:
            run_cycle()
        except Exception as exc:
            logger.error("Worker cycle failed: %s", exc)

        for _ in range(settings.worker_interval_seconds):
            if not _running:
                break
            time.sleep(1)

    logger.info("Monitoring worker stopped")


if __name__ == "__main__":
    main()
