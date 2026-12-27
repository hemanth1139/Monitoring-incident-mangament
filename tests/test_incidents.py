from unittest.mock import patch

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.database.session import Base
from app.models.monitoring import Incident, MonitoredService
from worker.worker import process_service_check


def _make_in_memory_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    return Session()


def test_incident_lifecycle_open_no_duplicate_and_recover():
    session = _make_in_memory_session()
    service = MonitoredService(name="orders", url="http://orders:8080/health")
    session.add(service)
    session.commit()
    session.refresh(service)

    # 1. First failure -> creates 1 OPEN incident
    with patch(
        "worker.worker.evaluate_service_health",
        return_value=(False, 25.0, 500, "HTTP_ERROR", "HIGH", "Returned HTTP 500"),
    ):
        assert process_service_check(session, service) is False
        session.commit()

    incidents = list(session.scalars(select(Incident)).all())
    assert len(incidents) == 1
    assert incidents[0].status == "OPEN"
    assert service.status == "UNHEALTHY"

    # 2. Repeated failure -> updates existing OPEN incident, no duplicate
    with patch(
        "worker.worker.evaluate_service_health",
        return_value=(False, 30.0, 503, "HTTP_ERROR", "HIGH", "Returned HTTP 503"),
    ):
        assert process_service_check(session, service) is False
        session.commit()

    incidents = list(session.scalars(select(Incident)).all())
    assert len(incidents) == 1
    assert incidents[0].status == "OPEN"
    assert incidents[0].details == "Returned HTTP 503"

    # 3. Healthy check -> marks incident RECOVERED
    with patch(
        "worker.worker.evaluate_service_health",
        return_value=(True, 10.0, 200, None, "LOW", None),
    ):
        assert process_service_check(session, service) is True
        session.commit()

    incidents = list(session.scalars(select(Incident)).all())
    assert len(incidents) == 1
    assert incidents[0].status == "RECOVERED"
    assert incidents[0].recovered_at is not None
    assert service.status == "HEALTHY"
