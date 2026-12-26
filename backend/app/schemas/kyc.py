from pydantic import BaseModel, Field
from typing import Optional

class SendOTPRequest(BaseModel):
    phone_number: str = Field(..., description="E.164 formatted phone number")

class VerifyOTPRequest(BaseModel):
    phone_number: str
    otp: str

class IdentityVerificationRequest(BaseModel):
    country: str
    document_type: str
    document_number: str
    document_image_base64: str = Field(..., description="Base64 encoded image of the identity document")
    selfie_image_base64: str = Field(..., description="Base64 encoded selfie image for liveness")

class ProfessionalVerificationRequest(BaseModel):
    medical_council: str
    registration_number: str
    specialty: str
    degree: str
    education: Optional[str] = None
    years_of_experience: Optional[int] = None
    clinic_name: Optional[str] = None
    clinic_address: Optional[str] = None
    consultation_fee: Optional[int] = 500
    consultation_modes: Optional[str] = "Video Call"
    bio: Optional[str] = None

class KYCStatusResponse(BaseModel):
    phone_verified: bool
    identity_verified: bool
    liveness_verified: bool
    professional_registration_verified: bool
    kyc_status: str
    onboarding_complete: bool

