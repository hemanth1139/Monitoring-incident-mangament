import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import check_db_connection, get_db, init_db
from app.metrics import (
    active_incidents_count,
    api_request_duration_seconds,
    api_requests_total,
)
from app.models.monitoring import Incident, MonitoredService
from app.schemas import IncidentResponse, ServiceCreate, ServiceResponse

logging.basicConfig(
    level=settings.log_level.upper(),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("monitoring-api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables on application startup."""
    logger.info("Initializing database schema")
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)


@app.middleware("http")
async def record_request_metrics(request: Request, call_next):
    """Track request count and latency for Prometheus."""
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    endpoint = request.url.path

    api_requests_total.labels(
        method=request.method,
        endpoint=endpoint,
        status_code=str(response.status_code),
    ).inc()
    api_request_duration_seconds.labels(
        method=request.method,
        endpoint=endpoint,
    ).observe(elapsed)
    return response


@app.get("/")
def root() -> dict:
    """Return basic application information."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "status": "running",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health")
def health() -> dict:
    """Report whether the API process is healthy and able to serve requests."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/ready")
def ready():
    """Report whether the API and PostgreSQL database are ready."""
    try:
        check_db_connection()
        return {
            "status": "ready",
            "database": "connected",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as exc:
        logger.warning("Readiness check failed: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "database": "unavailable",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )


@app.post(
    "/services",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_service(
    payload: ServiceCreate, db: Session = Depends(get_db)
) -> MonitoredService:
    """Register a new service URL to monitor."""
    existing = db.scalar(
        select(MonitoredService).where(MonitoredService.name == payload.name)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Service '{payload.name}' is already registered.",
        )

    service = MonitoredService(name=payload.name, url=str(payload.url))
    db.add(service)
    db.commit()
    db.refresh(service)
    logger.info("Registered service | name=%s url=%s", service.name, service.url)
    return service


@app.get("/services", response_model=list[ServiceResponse])
def list_services(db: Session = Depends(get_db)) -> list[MonitoredService]:
    """List all configured services and their latest monitoring status."""
    return list(db.scalars(select(MonitoredService).order_by(MonitoredService.id)).all())


@app.get("/incidents", response_model=list[IncidentResponse])
def list_incidents(
    incident_status: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[Incident]:
    """List recorded incidents, optionally filtered by status (OPEN or RECOVERED)."""
    stmt = select(Incident).order_by(Incident.first_detected_at.desc())
    if incident_status:
        stmt = stmt.where(Incident.status == incident_status.upper())
    return list(db.scalars(stmt).all())


@app.get("/metrics")
def metrics(db: Session = Depends(get_db)) -> Response:
    """Expose Prometheus-compatible application metrics."""
    try:
        open_count = (
            db.scalar(
                select(func.count())
                .select_from(Incident)
                .where(Incident.status == "OPEN")
            )
            or 0
        )
        active_incidents_count.set(open_count)
    except Exception as exc:
        logger.warning("Failed to refresh active_incidents_count metric: %s", exc)

    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
