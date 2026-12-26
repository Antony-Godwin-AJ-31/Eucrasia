from uuid import UUID
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from app.models.clinical_assessment import AIAlignment
from app.models.prescription import PrescriptionStatus
from app.models.consultation import CaseStatus

# --- Clinical Assessment ---
class ClinicalAssessmentCreate(BaseModel):
    diagnostic_impression: str = Field(min_length=3, max_length=500)
    clinical_observations: Optional[str] = None
    treatment_plan: str = Field(min_length=3)
    patient_instructions: str = Field(min_length=3)
    ai_alignment: AIAlignment = AIAlignment.ACCEPTED
    ai_override_rationale: Optional[str] = None

class ClinicalAssessmentResponse(BaseModel):
    id: UUID
    consultation_id: UUID
    practitioner_id: UUID
    diagnostic_impression: str
    clinical_observations: Optional[str]
    treatment_plan: str
    patient_instructions: str
    ai_alignment: AIAlignment
    ai_override_rationale: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

# --- Follow-Up Plan ---
class FollowUpPlanCreate(BaseModel):
    is_required: bool = True
    timeframe_days: Optional[int] = Field(default=None, ge=1, le=365)
    recommended_date: Optional[datetime] = None
    reason: Optional[str] = None
    instructions: Optional[str] = None

class FollowUpPlanResponse(BaseModel):
    id: UUID
    consultation_id: UUID
    is_required: bool
    timeframe_days: Optional[int]
    recommended_date: Optional[datetime]
    reason: Optional[str]
    instructions: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}

# --- Prescription ---
class PrescriptionItemCreate(BaseModel):
    medicine_id: Optional[str] = None
    medication_name: str = Field(min_length=1, max_length=255)
    dosage: str = Field(min_length=1, max_length=100)
    frequency: str = Field(min_length=1, max_length=100)
    duration_days: int = Field(ge=1, le=365)
    quantity: int = Field(ge=1, le=1000)
    instructions: Optional[str] = None

class PrescriptionItemResponse(BaseModel):
    id: UUID
    medicine_id: Optional[str] = None
    medication_name: str
    dosage: str
    frequency: str
    duration_days: int
    quantity: int
    instructions: Optional[str]

    model_config = {"from_attributes": True}

class PrescriptionCreate(BaseModel):
    items: List[PrescriptionItemCreate] = Field(min_length=1)
    notes: Optional[str] = None
    validity_days: Optional[int] = Field(default=30, ge=1, le=365)
    valid_until: Optional[datetime] = None

class PrescriptionResponse(BaseModel):
    id: UUID
    consultation_id: UUID
    practitioner_id: UUID
    status: PrescriptionStatus
    notes: Optional[str]
    issued_at: datetime
    valid_until: datetime
    items: List[PrescriptionItemResponse]

    model_config = {"from_attributes": True}

class PrescriptionStatusUpdate(BaseModel):
    status: PrescriptionStatus

# --- Case Completion & Patient Outcome ---
class CompleteCaseRequest(BaseModel):
    final_notes: Optional[str] = None

class PatientOutcomeResponse(BaseModel):
    consultation_id: UUID
    case_status: CaseStatus
    reviewed_at: Optional[datetime]
    diagnostic_summary: Optional[str]
    patient_instructions: Optional[str]
    treatment_plan: Optional[str]
    follow_up: Optional[FollowUpPlanResponse]
    prescriptions: List[PrescriptionResponse] = []