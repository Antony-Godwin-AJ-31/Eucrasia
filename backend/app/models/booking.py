import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class BookingStatus(str, enum.Enum):
    CONFIRMED = 'CONFIRMED'
    IN_PROGRESS = 'IN_PROGRESS'
    COMPLETED = 'COMPLETED'
    CANCELLED = 'CANCELLED'

class Booking(Base):
    __tablename__ = 'bookings'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    consultation_id: Mapped[UUID | None] = mapped_column(ForeignKey('consultations.id'), nullable=True)
    patient_session_id: Mapped[UUID] = mapped_column(ForeignKey('patient_sessions.id'), nullable=False)
    practitioner_id: Mapped[UUID] = mapped_column(ForeignKey('practitioners.id'), nullable=False)
    
    patient_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    patient_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    patient_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    consultation_mode: Mapped[str] = mapped_column(String(50), nullable=False)
    scheduled_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    meeting_link: Mapped[str] = mapped_column(String(500), nullable=False)
    assessment_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    status: Mapped[BookingStatus] = mapped_column(default=BookingStatus.CONFIRMED, nullable=False)
    practitioner_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    prescription_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    
    practitioner = relationship('Practitioner', foreign_keys=[practitioner_id])
