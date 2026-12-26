import enum
from datetime import datetime, date, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, DateTime, ForeignKey, Date, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class VCRequestStatus(str, enum.Enum):
    OPEN = 'OPEN'
    ACCEPTED = 'ACCEPTED'
    IN_PROGRESS = 'IN_PROGRESS'
    COMPLETED = 'COMPLETED'
    CANCELLED = 'CANCELLED'

class VirtualConsultationRequest(Base):
    __tablename__ = 'virtual_consultation_requests'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    consultation_id: Mapped[UUID] = mapped_column(ForeignKey('consultations.id'), nullable=False)
    patient_session_id: Mapped[UUID] = mapped_column(ForeignKey('patient_sessions.id'), nullable=False)
    requested_specialty: Mapped[str] = mapped_column(String(255), nullable=False)
    ai_recommended_specialty: Mapped[str | None] = mapped_column(String(255), nullable=True)
    preferred_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    preferred_time_window: Mapped[str | None] = mapped_column(String(50), nullable=True)
    status: Mapped[VCRequestStatus] = mapped_column(String(50), default=VCRequestStatus.OPEN, nullable=False)
    assigned_practitioner_id: Mapped[UUID | None] = mapped_column(ForeignKey('practitioners.id'), nullable=True)
    assessment_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    urgency_level: Mapped[str] = mapped_column(String(50), default='routine', nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    assigned_practitioner = relationship('Practitioner', foreign_keys=[assigned_practitioner_id])
