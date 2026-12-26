from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

from app.models.rhm_event import EventType, EventSeverity, EventStatus, EventContext
from app.models.rhm_config import GeolocationMode

class RHMEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_session_id: str
    event_type: EventType
    severity: EventSeverity
    status: EventStatus
    context: EventContext
    contributing_signals: list[str] | None
    description: str
    created_at: datetime
    resolved_at: datetime | None
    acknowledged_at: datetime | None = None
    escalation_due_at: datetime | None = None
    escalation_state: str = "CONTACTS_PENDING"
    updated_at: datetime

class RHMEmergencyContactCreate(BaseModel):
    name: str = Field(..., max_length=200)
    relationship: str = Field(..., max_length=100)
    phone: str = Field(..., min_length=9, max_length=16, pattern=r"^\+[1-9]\d{7,14}$")
    email: str | None = Field(None, max_length=255)
    priority: int = Field(..., ge=1, le=5)
    is_enabled: bool = True

class RHMEmergencyContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_session_id: str
    name: str
    relationship: str
    phone: str
    email: str | None
    priority: int
    is_verified: bool
    is_enabled: bool
    created_at: datetime
    updated_at: datetime

class RHMConfigUpdate(BaseModel):
    check_in_interval_hours: int | None = None
    inactivity_threshold_minutes: int | None = None
    geolocation_mode: GeolocationMode | None = None
    fall_detection_enabled: bool | None = None
    caregiver_emergency_enabled: bool | None = None
    patient_age: int | None = Field(None, ge=18, le=120)

class RHMConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    user_session_id: str
    check_in_interval_hours: int
    next_check_in_at: datetime | None
    inactivity_threshold_minutes: int
    patient_age: int | None = None
    geolocation_mode: GeolocationMode
    fall_detection_enabled: bool
    caregiver_emergency_enabled: bool = False
    created_at: datetime
    updated_at: datetime

class RHMBaselineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_session_id: str
    vital_type: str
    baseline_value: float
    variance: float | None
    data_points_used: int
    calculated_at: datetime
    created_at: datetime

class RHMLocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_session_id: str
    event_id: UUID | None
    latitude: float
    longitude: float
    accuracy: float | None
    recorded_at: datetime
    created_at: datetime

class CheckInConfirmRequest(BaseModel):
    status: Literal['OK', 'HELP']

class FallConfirmRequest(BaseModel):
    status: Literal['OK', 'HELP']
