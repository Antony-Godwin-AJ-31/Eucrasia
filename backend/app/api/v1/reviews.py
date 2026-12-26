from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import joinedload
from uuid import UUID, uuid4
from app.db.session import get_db
from app.models.booking import Booking, BookingStatus
from app.models.review import Review
from app.models.practitioner import Practitioner
from app.models.patient_session import PatientSession
from app.schemas.review import ReviewCreate, ReviewResponse
from app.api.v1.consultations import get_patient_session

router = APIRouter()

@router.post("/", response_model=ReviewResponse)
async def create_review(
    review_in: ReviewCreate,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    booking_id_uuid = UUID(review_in.booking_id)
    
    # Verify booking exists, is COMPLETED, and belongs to patient session
    result = await db.execute(
        select(Booking)
        .where(Booking.id == booking_id_uuid, Booking.patient_session_id == session.id)
    )
    booking = result.scalar_one_or_none()
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found or access denied")
        
    if booking.status != BookingStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Can only review completed bookings")
        
    # Check if review already exists
    existing_review = await db.scalar(
        select(Review).where(Review.booking_id == booking.id)
    )
    if existing_review:
        raise HTTPException(status_code=400, detail="Review already exists for this booking")
        
    review = Review(
        id=uuid4(),
        booking_id=booking.id,
        patient_session_id=session.id,
        practitioner_id=booking.practitioner_id,
        rating=review_in.rating,
        comment=review_in.comment
    )
    
    db.add(review)
    
    # Update practitioner avg_rating and total_reviews
    practitioner = await db.scalar(select(Practitioner).where(Practitioner.id == booking.practitioner_id))
    if practitioner:
        # Calculate new avg
        current_total = practitioner.total_reviews
        current_avg = practitioner.avg_rating
        
        new_total = current_total + 1
        new_avg = ((current_avg * current_total) + review_in.rating) / new_total
        
        practitioner.total_reviews = new_total
        practitioner.avg_rating = new_avg
        
    await db.commit()
    await db.refresh(review)
    
    return review

@router.get("/practitioner/{practitioner_id}", response_model=list[ReviewResponse])
async def get_practitioner_reviews(
    practitioner_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Review)
        .where(Review.practitioner_id == practitioner_id)
        .order_by(Review.created_at.desc())
    )
    return result.scalars().all()
