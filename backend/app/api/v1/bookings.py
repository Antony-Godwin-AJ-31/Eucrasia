from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from uuid import UUID, uuid4
from app.db.session import get_db
from app.models.booking import Booking, BookingStatus
from app.models.practitioner import Practitioner
from app.models.patient_session import PatientSession
from app.schemas.booking import BookingCreate, BookingResponse, BookingStatusUpdate, PrescriptionUpdate
from app.schemas.auth import PractitionerResponse
from app.services.rbac import require_practitioner
from app.api.v1.consultations import get_patient_session
from app.services.email_service import send_booking_confirmation, send_prescription_summary

router = APIRouter()

@router.post("", response_model=BookingResponse)
async def create_booking(
    booking_in: BookingCreate,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    # Verify practitioner exists
    practitioner_id_uuid = UUID(booking_in.practitioner_id)
    practitioner = await db.scalar(select(Practitioner).where(Practitioner.id == practitioner_id_uuid))
    if not practitioner:
        raise HTTPException(status_code=404, detail="Practitioner not found")
        
    booking_id = uuid4()
    first_16 = str(booking_id)[:16]
    meeting_link = f"https://meet.jit.si/eucrasia-{first_16}"
    
    booking = Booking(
        id=booking_id,
        consultation_id=UUID(booking_in.consultation_id) if booking_in.consultation_id else None,
        patient_session_id=session.id,
        practitioner_id=practitioner_id_uuid,
        patient_name=booking_in.patient_name,
        patient_phone=booking_in.patient_phone,
        patient_email=booking_in.patient_email,
        consultation_mode=booking_in.consultation_mode,
        scheduled_time=booking_in.scheduled_time,
        assessment_summary=booking_in.assessment_summary,
        meeting_link=meeting_link,
        status=BookingStatus.CONFIRMED
    )
    
    db.add(booking)
    if booking.consultation_id:
        from app.models.consultation import Consultation, CaseStatus
        c = await db.get(Consultation, booking.consultation_id)
        if c:
            c.assigned_practitioner_id = practitioner_id_uuid
            c.share_with_practitioner = True
            if c.case_status == CaseStatus.NEW:
                c.case_status = CaseStatus.UNDER_REVIEW
    await db.commit()
    await db.refresh(booking)
    
    if booking.patient_email:
        await send_booking_confirmation(
            to_email=booking.patient_email,
            practitioner_name=practitioner.full_name,
            meeting_link=meeting_link,
            scheduled_time=booking.scheduled_time
        )
        
    # Return response mapped
    booking.practitioner_name = practitioner.full_name
    return booking

@router.get("/{id}", response_model=BookingResponse)
async def get_booking(
    id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Booking)
        .options(joinedload(Booking.practitioner))
        .where(Booking.id == id, Booking.patient_session_id == session.id)
    )
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
        
    booking.practitioner_name = booking.practitioner.full_name if booking.practitioner else None
    return booking

@router.get("/practitioner/my-bookings", response_model=list[BookingResponse])
async def get_practitioner_bookings(
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Booking)
        .options(joinedload(Booking.practitioner))
        .where(Booking.practitioner_id == current_user.id)
        .order_by(Booking.created_at.desc())
    )
    bookings = result.scalars().all()
    for b in bookings:
        b.practitioner_name = b.practitioner.full_name if b.practitioner else None
    return bookings

@router.get("/practitioner/my-bookings/{id}", response_model=BookingResponse)
async def get_practitioner_booking_by_id(
    id: UUID,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Booking)
        .options(joinedload(Booking.practitioner))
        .where(Booking.id == id, Booking.practitioner_id == current_user.id)
    )
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
        
    booking.practitioner_name = booking.practitioner.full_name if booking.practitioner else None
    return booking

@router.patch("/{id}/status", response_model=BookingResponse)
async def update_booking_status(
    id: UUID,
    status_update: BookingStatusUpdate,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Booking)
        .options(joinedload(Booking.practitioner))
        .where(Booking.id == id, Booking.practitioner_id == current_user.id)
    )
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
        
    booking.status = status_update.status
    await db.commit()
    await db.refresh(booking)
    
    booking.practitioner_name = booking.practitioner.full_name if booking.practitioner else None
    return booking

@router.patch("/{id}/prescription", response_model=BookingResponse)
async def update_prescription(
    id: UUID,
    prescription_update: PrescriptionUpdate,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Booking)
        .options(joinedload(Booking.practitioner))
        .where(Booking.id == id, Booking.practitioner_id == current_user.id)
    )
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
        
    booking.prescription_summary = prescription_update.prescription_summary

    # Linkage 2: ensure booked consultation also gets a structured Prescription record
    if booking.consultation_id and prescription_update.prescription_summary and prescription_update.prescription_summary.strip():
        from app.models.prescription import Prescription, PrescriptionItem, PrescriptionStatus
        from datetime import datetime, timezone, timedelta
        existing_rx = await db.execute(
            select(Prescription).where(Prescription.consultation_id == booking.consultation_id)
        )
        if not existing_rx.scalars().first():
            rx = Prescription(
                consultation_id=booking.consultation_id,
                practitioner_id=current_user.id,
                status=PrescriptionStatus.ACTIVE,
                notes=prescription_update.prescription_summary.strip(),
                valid_until=datetime.now(timezone.utc) + timedelta(days=30),
            )
            db.add(rx)
            await db.flush()
            db.add(PrescriptionItem(
                prescription_id=rx.id,
                medication_name=prescription_update.prescription_summary.strip()[:255],
                dosage="As prescribed",
                frequency="As directed",
                duration_days=5,
                quantity=1,
                instructions=prescription_update.prescription_summary.strip(),
            ))

    await db.commit()
    await db.refresh(booking)
    
    if booking.status == BookingStatus.COMPLETED and booking.patient_email:
        await send_prescription_summary(
            to_email=booking.patient_email,
            prescription_text=booking.prescription_summary,
            practitioner_name=booking.practitioner.full_name
        )
        
    booking.practitioner_name = booking.practitioner.full_name if booking.practitioner else None
    return booking

@router.delete("/{id}")
async def cancel_booking(
    id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Booking)
        .where(Booking.id == id, Booking.patient_session_id == session.id)
    )
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
        
    if booking.status != BookingStatus.CONFIRMED:
        raise HTTPException(status_code=400, detail="Only confirmed bookings can be cancelled")
        
    booking.status = BookingStatus.CANCELLED
    await db.commit()
    return {"status": "cancelled"}
