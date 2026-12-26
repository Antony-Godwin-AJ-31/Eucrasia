from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import Integer, Text, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class Review(Base):
    __tablename__ = 'reviews'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    booking_id: Mapped[UUID] = mapped_column(ForeignKey('bookings.id'), unique=True, nullable=False)
    patient_session_id: Mapped[UUID] = mapped_column(ForeignKey('patient_sessions.id'), nullable=False)
    practitioner_id: Mapped[UUID] = mapped_column(ForeignKey('practitioners.id'), nullable=False)
    
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
