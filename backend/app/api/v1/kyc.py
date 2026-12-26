from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta, timezone
from app.db.session import get_db
from app.api.v1.auth import get_current_practitioner, get_practitioner_by_id
from app.schemas.auth import PractitionerResponse
from app.models.practitioner import Practitioner, KYCStatus
from app.models.otp import OTP
from app.schemas.kyc import (
    SendOTPRequest, VerifyOTPRequest, IdentityVerificationRequest, 
    ProfessionalVerificationRequest, KYCStatusResponse
)
from app.services.kyc_provider import kyc_provider
from app.core.security import hash_password
import random
import string

router = APIRouter()

def generate_otp() -> str:
    return "".join(random.choices(string.digits, k=6))

@router.post("/phone/send-otp")
async def send_phone_otp(
    request: SendOTPRequest,
    current_user: PractitionerResponse = Depends(get_current_practitioner),
    db: AsyncSession = Depends(get_db)
):
    recent_otps = await db.execute(
        select(OTP)
        .where(OTP.phone_number == request.phone_number)
        .where(OTP.created_at >= datetime.now(timezone.utc) - timedelta(minutes=10))
    )
    if len(recent_otps.scalars().all()) >= 3:
        raise HTTPException(status_code=429, detail="Too many attempts. Please try again later.")

    otp_code = generate_otp()
    otp_hash = hash_password(otp_code)
    
    otp_record = OTP(
        phone_number=request.phone_number,
        otp_hash=otp_hash,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10)
    )
    db.add(otp_record)
    await db.commit()

    await kyc_provider.send_sms_otp(request.phone_number, otp_code)
    return {"message": "OTP sent successfully"}

@router.post("/phone/verify-otp")
async def verify_phone_otp(
    request: VerifyOTPRequest,
    current_user: PractitionerResponse = Depends(get_current_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(OTP)
        .where(OTP.phone_number == request.phone_number)
        .where(OTP.expires_at > datetime.now(timezone.utc))
        .order_by(OTP.created_at.desc())
    )
    otp_record = result.scalars().first()
    
    if not otp_record:
        raise HTTPException(status_code=400, detail="OTP expired or not found.")
        
    if otp_record.attempts >= 3:
        raise HTTPException(status_code=400, detail="Too many invalid attempts. Request a new OTP.")

    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    if not pwd_context.verify(request.otp, otp_record.otp_hash):
        otp_record.attempts += 1
        await db.commit()
        raise HTTPException(status_code=400, detail="Invalid OTP")
        
    current_practitioner = await get_practitioner_by_id(db, str(current_user.id))
    current_practitioner.phone_number = request.phone_number
    current_practitioner.phone_verified = True
    await db.commit()
    
    return {"message": "Phone number verified successfully"}

@router.post("/identity/verify")
async def verify_identity(
    request: IdentityVerificationRequest,
    current_user: PractitionerResponse = Depends(get_current_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await kyc_provider.verify_identity_and_liveness(
        request.document_type, request.document_number, request.document_image_base64, request.selfie_image_base64
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail="Identity verification failed")
        
    current_practitioner = await get_practitioner_by_id(db, str(current_user.id))
    current_practitioner.country = request.country
    current_practitioner.identity_document_type = request.document_type
    current_practitioner.identity_document_number = request.document_number
    current_practitioner.liveness_score = result["liveness_score"]
    current_practitioner.identity_verified = True
    current_practitioner.liveness_verified = True
    
    await db.commit()
    return {"message": "Identity verified successfully"}

@router.post("/professional/verify")
async def verify_professional(
    request: ProfessionalVerificationRequest,
    current_user: PractitionerResponse = Depends(get_current_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await kyc_provider.verify_professional_registration(
        request.medical_council, request.registration_number
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
        
    current_practitioner = await get_practitioner_by_id(db, str(current_user.id))
    current_practitioner.medical_council = request.medical_council
    current_practitioner.mci_registration_number = request.registration_number
    current_practitioner.specialty = request.specialty
    current_practitioner.degree = request.degree
    current_practitioner.education = request.education
    current_practitioner.years_of_experience = request.years_of_experience
    current_practitioner.clinic_name = request.clinic_name
    current_practitioner.clinic_address = request.clinic_address
    current_practitioner.consultation_fee = request.consultation_fee
    current_practitioner.consultation_modes = request.consultation_modes
    current_practitioner.bio = request.bio
    
    current_practitioner.professional_registration_verified = True
    current_practitioner.kyc_status = KYCStatus.VERIFIED
    current_practitioner.verification_status = "verified" # Legacy
    current_practitioner.onboarding_complete = True
    current_practitioner.verified_at = datetime.now(timezone.utc)
    
    await db.commit()
    return {"message": "Professional registration verified successfully"}

@router.get("/status", response_model=KYCStatusResponse)
async def get_kyc_status(
    current_user: PractitionerResponse = Depends(get_current_practitioner),
    db: AsyncSession = Depends(get_db)
):
    current_practitioner = await get_practitioner_by_id(db, str(current_user.id))
    return KYCStatusResponse(
        phone_verified=current_practitioner.phone_verified,
        identity_verified=current_practitioner.identity_verified,
        liveness_verified=current_practitioner.liveness_verified,
        professional_registration_verified=current_practitioner.professional_registration_verified,
        kyc_status=current_practitioner.kyc_status.value if hasattr(current_practitioner.kyc_status, 'value') else current_practitioner.kyc_status,
        onboarding_complete=current_practitioner.onboarding_complete
    )
