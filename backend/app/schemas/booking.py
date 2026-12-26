from pydantic import BaseModel, EmailStr
from uuid import UUID
from datetime import datetime
from app.models.booking import BookingStatus

class BookingCreate(BaseModel):
    practitioner_id: str
    consultation_id: str | None = None
    patient_name: str | None = None
    patient_phone: str | None = None
    patient_email: EmailStr | None = None
    consultation_mode: str
    scheduled_time: datetime | None = None
    assessment_summary: str | None = None

class BookingResponse(BaseModel):
    id: UUID
    consultation_id: UUID | None
    patient_session_id: UUID
    practitioner_id: UUID
    patient_name: str | None
    patient_phone: str | None
    patient_email: str | None
    consultation_mode: str
    scheduled_time: datetime | None
    meeting_link: str
    assessment_summary: str | None
    status: BookingStatus
    practitioner_notes: str | None
    prescription_summary: str | None
    created_at: datetime
    updated_at: datetime
    practitioner_name: str | None = None
    
    model_config = {"from_attributes": True}

class BookingStatusUpdate(BaseModel):
    status: BookingStatus

class PrescriptionUpdate(BaseModel):
    prescription_summary: str
