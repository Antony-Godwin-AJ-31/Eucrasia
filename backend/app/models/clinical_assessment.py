import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class AIAlignment(str, enum.Enum):
    ACCEPTED = 'accepted'
    MODIFIED = 'modified'
    OVERRIDDEN = 'overridden'
    IGNORED = 'ignored'

class ClinicalAssessment(Base):
    __tablename__ = 'clinical_assessments'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    consultation_id: Mapped[UUID] = mapped_column(ForeignKey('consultations.id', ondelete='CASCADE'), unique=True, nullable=False)
    practitioner_id: Mapped[UUID] = mapped_column(ForeignKey('practitioners.id'), nullable=False)

    diagnostic_impression: Mapped[str] = mapped_column(String(500), nullable=False)
    clinical_observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    treatment_plan: Mapped[str] = mapped_column(Text, nullable=False)
    patient_instructions: Mapped[str] = mapped_column(Text, nullable=False)

    ai_alignment: Mapped[AIAlignment] = mapped_column(SQLEnum(AIAlignment), default=AIAlignment.ACCEPTED, nullable=False)
    ai_override_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=None)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), server_default=None)

    consultation = relationship("Consultation", back_populates="clinical_assessment")
    practitioner = relationship("Practitioner")