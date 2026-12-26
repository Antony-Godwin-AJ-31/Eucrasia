from pydantic import BaseModel, ConfigDict
from typing import Optional, Dict, Any, List
from uuid import UUID
from datetime import datetime

class IntakeResponseCreate(BaseModel):
    responses: Dict[str, Any]

class SymptomCreate(BaseModel):
    name: str
    severity: Optional[int] = None
    duration_days: Optional[int] = None
    notes: Optional[str] = None

class VitalsCreate(BaseModel):
    heart_rate: Optional[int] = None
    blood_pressure_systolic: Optional[int] = None
    blood_pressure_diastolic: Optional[int] = None
    temperature: Optional[float] = None
    weight_kg: Optional[float] = None

class ConsultationResponse(BaseModel):
    id: UUID
    patient_session_id: UUID
    status: str
    share_with_practitioner: bool = True
    assigned_practitioner_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
