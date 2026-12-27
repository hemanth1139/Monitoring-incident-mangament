from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, HttpUrl


class ServiceCreate(BaseModel):
    """Payload to register a new service for monitoring."""

    name: str
    url: HttpUrl


class ServiceResponse(BaseModel):
    """Response model for a monitored service."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    url: str
    status: str
    last_checked_at: Optional[datetime] = None
    last_response_time_ms: Optional[float] = None
    last_status_code: Optional[int] = None
    created_at: datetime


class IncidentResponse(BaseModel):
    """Response model for a recorded incident."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    service_id: int
    incident_type: str
    severity: str
    status: str
    details: Optional[str] = None
    first_detected_at: datetime
    last_updated_at: datetime
    recovered_at: Optional[datetime] = None
