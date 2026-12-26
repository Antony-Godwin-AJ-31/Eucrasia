from pydantic import BaseModel, EmailStr
from uuid import UUID

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class GoogleLoginRequest(BaseModel):
    credential: str
    role: str = "practitioner"  # "practitioner", "caregiver", or "delivery_partner"

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str | None = None
    role: str | None = None

class RefreshRequest(BaseModel):
    refresh_token: str

class PractitionerResponse(BaseModel):
    id: UUID
    email: EmailStr
    full_name: str
    role: str
    specialty: str | None = None
    is_active: bool = True
    mfa_enabled: bool = False

    model_config = {'from_attributes': True}

class MFASetupResponse(BaseModel):
    secret: str
    provisioning_uri: str
    backup_codes: list[str]

class MFAVerifyRequest(BaseModel):
    code: str

class RequestOTPRequest(BaseModel):
    email: EmailStr
    role: str = "practitioner"  # "practitioner" or "caregiver"

class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str
    role: str = "practitioner"  # "practitioner" or "caregiver"

class AuthUserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool = True

