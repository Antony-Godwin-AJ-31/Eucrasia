from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from app.models.practitioner import PractitionerRole

class PractitionerRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str

class PractitionerOnboardingRequest(BaseModel):
    specialty: Optional[str] = None
    degree: Optional[str] = None
    education: Optional[str] = None
    years_of_experience: Optional[int] = None
    medical_council: Optional[str] = None
    mci_registration_number: Optional[str] = None
    gender: Optional[str] = None
    languages: Optional[str] = None
    consultation_fee: Optional[int] = None
    consultation_modes: Optional[str] = None
    bio: Optional[str] = None
    phone_number: Optional[str] = None
    clinic_name: Optional[str] = None
    clinic_address: Optional[str] = None
    aadhaar_number: Optional[str] = None
    pan_number: Optional[str] = None

class PractitionerProfileResponse(BaseModel):
    id: UUID
    email: EmailStr
    full_name: str
    specialty: Optional[str] = None
    professional_info: Optional[str] = None
    role: PractitionerRole
    is_active: bool
    is_available_for_virtual: bool = True
    available_days: Optional[str] = None
    available_time_windows: Optional[str] = None
    profile_picture_url: Optional[str] = None
    gender: Optional[str] = None
    languages: Optional[str] = None
    consultation_fee: int = 0
    consultation_modes: Optional[str] = None
    bio: Optional[str] = None
    online_status: str
    avg_rating: float
    total_reviews: int
    total_consultations: int
    estimated_wait_minutes: int
    created_at: datetime
    phone_number: Optional[str] = None
    clinic_name: Optional[str] = None
    clinic_address: Optional[str] = None
    years_of_experience: Optional[int] = None
    education: Optional[str] = None
    degree: Optional[str] = None
    mci_registration_number: Optional[str] = None
    medical_council: Optional[str] = None
    aadhaar_number: Optional[str] = None
    pan_number: Optional[str] = None
    verification_status: str = "pending"
    onboarding_complete: bool = False
    verified_at: Optional[datetime] = None
    model_config = {"from_attributes": True}

class PractitionerUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    specialty: Optional[str] = None
    professional_info: Optional[str] = None
    is_available_for_virtual: Optional[bool] = None
    available_days: Optional[str] = None
    available_time_windows: Optional[str] = None
    profile_picture_url: Optional[str] = None
    gender: Optional[str] = None
    languages: Optional[str] = None
    consultation_fee: Optional[int] = None
    consultation_modes: Optional[str] = None
    bio: Optional[str] = None
    phone_number: Optional[str] = None
    clinic_name: Optional[str] = None
    clinic_address: Optional[str] = None
    years_of_experience: Optional[int] = None
    education: Optional[str] = None
    degree: Optional[str] = None

class PractitionerPublicProfile(BaseModel):
    id: UUID
    full_name: str
    specialty: Optional[str] = None
    bio: Optional[str] = None
    gender: Optional[str] = None
    languages: Optional[str] = None
    consultation_fee: int
    consultation_modes: Optional[str] = None
    online_status: str
    avg_rating: float
    total_reviews: int
    total_consultations: int
    estimated_wait_minutes: int
    profile_picture_url: Optional[str] = None
    available_days: Optional[str] = None
    available_time_windows: Optional[str] = None
    years_of_experience: Optional[int] = None
    degree: Optional[str] = None
    education: Optional[str] = None
    verification_status: str = "pending"
    model_config = {"from_attributes": True}

class NoteCreate(BaseModel):
    note_text: str = Field(min_length=1)
    is_private: bool = True

class NoteResponse(BaseModel):
    id: UUID
    consultation_id: UUID
    author_id: UUID
    note_text: str
    is_private: bool
    created_at: datetime
    model_config = {"from_attributes": True}

class CaseListItem(BaseModel):
    id: UUID
    case_status: str
    primary_concern: Optional[str] = None
    urgency: Optional[str] = None
    safety_state: Optional[str] = None
    assigned_practitioner_id: Optional[UUID] = None
    share_with_practitioner: bool = True
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class CaseStatusUpdate(BaseModel):
    case_status: str
