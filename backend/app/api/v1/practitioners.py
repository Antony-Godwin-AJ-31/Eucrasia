from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.schemas.auth import PractitionerResponse
from app.schemas.practitioner import (
    PractitionerProfileResponse, PractitionerUpdateRequest,
    PractitionerOnboardingRequest
)
from app.services.rbac import require_practitioner, require_admin
from app.models.practitioner import Practitioner
from typing import Optional
from app.schemas.practitioner import PractitionerPublicProfile
from sqlalchemy import or_
from pydantic import BaseModel
from datetime import datetime, timezone

router = APIRouter()

@router.get("/me", response_model=PractitionerProfileResponse)
async def get_me(current_user: PractitionerResponse = Depends(require_practitioner), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Practitioner).where(Practitioner.id == current_user.id))
    return result.scalar_one_or_none()

@router.patch("/me", response_model=PractitionerProfileResponse)
async def update_me(
    update: PractitionerUpdateRequest,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Practitioner).where(Practitioner.id == current_user.id))
    practitioner = result.scalar_one_or_none()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Practitioner not found")

    for field, value in update.model_dump(exclude_none=True).items():
        setattr(practitioner, field, value)

    await db.commit()
    await db.refresh(practitioner)
    return practitioner

@router.post("/me/onboarding", response_model=PractitionerProfileResponse)
async def complete_onboarding(
    data: PractitionerOnboardingRequest,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Practitioner).where(Practitioner.id == current_user.id))
    practitioner = result.scalar_one_or_none()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Practitioner not found")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(practitioner, field, value)

    # Mark onboarding done and move to under_review
    practitioner.onboarding_complete = True
    practitioner.verification_status = "under_review"

    # Auto-verify if MCI number is provided (simulate verification)
    if data.mci_registration_number and len(data.mci_registration_number) >= 5:
        practitioner.verification_status = "verified"
        practitioner.verified_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(practitioner)
    return practitioner

@router.get("/", response_model=list[PractitionerProfileResponse])
async def list_practitioners(
    admin_user: PractitionerResponse = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Practitioner))
    return result.scalars().all()

@router.patch("/me/availability")
async def update_availability(
    update: dict,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Practitioner).where(Practitioner.id == current_user.id))
    practitioner = result.scalar_one_or_none()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Practitioner not found")

    if "is_available_for_virtual" in update:
        practitioner.is_available_for_virtual = update["is_available_for_virtual"]
    if "available_days" in update:
        practitioner.available_days = update["available_days"]
    if "available_time_windows" in update:
        practitioner.available_time_windows = update["available_time_windows"]

    await db.commit()
    await db.refresh(practitioner)
    return practitioner

@router.get("/public", response_model=list[PractitionerPublicProfile])
async def get_public_practitioners(
    specialty: Optional[str] = None,
    min_rating: Optional[float] = None,
    max_fee: Optional[int] = None,
    language: Optional[str] = None,
    gender: Optional[str] = None,
    consultation_mode: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Practitioner).where(
        Practitioner.is_active == True,
        Practitioner.verification_status == "verified"
    )

    if specialty:
        query = query.where(Practitioner.specialty.ilike(f"%{specialty}%"))
    if min_rating is not None:
        query = query.where(Practitioner.avg_rating >= min_rating)
    if max_fee is not None:
        query = query.where(Practitioner.consultation_fee <= max_fee)
    if language:
        query = query.where(Practitioner.languages.ilike(f"%{language}%"))
    if gender:
        query = query.where(Practitioner.gender == gender)
    if consultation_mode:
        query = query.where(Practitioner.consultation_modes.ilike(f"%{consultation_mode}%"))
    if status:
        query = query.where(Practitioner.online_status == status)

    result = await db.execute(query)
    return result.scalars().all()

class StatusUpdate(BaseModel):
    online_status: str

@router.patch("/me/status", response_model=PractitionerProfileResponse)
async def update_status(
    status_update: StatusUpdate,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Practitioner).where(Practitioner.id == current_user.id))
    practitioner = result.scalar_one_or_none()
    if not practitioner:
        raise HTTPException(status_code=404, detail="Practitioner not found")

    practitioner.online_status = status_update.online_status
    await db.commit()
    await db.refresh(practitioner)
    return practitioner
