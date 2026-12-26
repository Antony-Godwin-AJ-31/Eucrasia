from uuid import UUID
from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel
from app.models.virtual_consultation_request import VCRequestStatus

class VirtualConsultationRequestCreate(BaseModel):
    consultation_id: str
    requested_specialty: str
    ai_recommended_specialty: Optional[str] = None
    preferred_date: Optional[date] = None
    preferred_time_window: Optional[str] = None  # immediate, morning, afternoon, evening
    assessment_summary: Optional[str] = None
    urgency_level: str = 'routine'

class VirtualConsultationRequestResponse(BaseModel):
    id: UUID
    consultation_id: UUID
    patient_session_id: UUID
    requested_specialty: str
    ai_recommended_specialty: Optional[str]
    preferred_date: Optional[date]
    preferred_time_window: Optional[str]
    status: VCRequestStatus
    assigned_practitioner_id: Optional[UUID]
    assigned_practitioner_name: Optional[str] = None
    assessment_summary: Optional[str]
    urgency_level: str
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}

class VirtualConsultationRequestListItem(BaseModel):
    id: UUID
    consultation_id: UUID
    requested_specialty: str
    ai_recommended_specialty: Optional[str]
    preferred_date: Optional[date]
    preferred_time_window: Optional[str]
    status: VCRequestStatus
    assessment_summary: Optional[str]
    urgency_level: str
    created_at: datetime
    
    model_config = {"from_attributes": True}

class VCStatusUpdate(BaseModel):
    status: VCRequestStatus
