import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class ConsultationStatus(str, enum.Enum):
    DRAFT = 'draft'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'

class CaseStatus(str, enum.Enum):
    NEW = 'new'
    UNDER_REVIEW = 'under_review'
    REVIEWED = 'reviewed'
    FOLLOW_UP_REQUIRED = 'follow_up_required'
    COMPLETED = 'completed'

class Consultation(Base):
    __tablename__ = 'consultations'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    patient_session_id: Mapped[UUID] = mapped_column(ForeignKey('patient_sessions.id'), nullable=False)
    status: Mapped[ConsultationStatus] = mapped_column(default=ConsultationStatus.DRAFT, nullable=False)
    assigned_practitioner_id: Mapped[UUID | None] = mapped_column(ForeignKey('practitioners.id'), nullable=True)
    case_status: Mapped[CaseStatus] = mapped_column(default=CaseStatus.NEW, nullable=False)
    share_with_practitioner: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    practitioner_decision_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=None)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), server_default=None)

    intake_response = relationship("IntakeResponse", back_populates="consultation", uselist=False, cascade="all, delete-orphan")
    symptoms = relationship("Symptom", back_populates="consultation", cascade="all, delete-orphan")
    vitals = relationship("Vitals", back_populates="consultation", uselist=False, cascade="all, delete-orphan")
    reports = relationship("MedicalReport", back_populates="consultation", cascade="all, delete-orphan")
    safety_events = relationship("SafetyEvent", back_populates="consultation", cascade="all, delete-orphan")
    practitioner_notes = relationship("PractitionerNote", back_populates="consultation", cascade="all, delete-orphan")
    
    # Phase 4 Relationships
    clinical_assessment = relationship("ClinicalAssessment", back_populates="consultation", uselist=False, cascade="all, delete-orphan")
    follow_up_plan = relationship("FollowUpPlan", back_populates="consultation", uselist=False, cascade="all, delete-orphan")
    prescriptions = relationship("Prescription", back_populates="consultation", cascade="all, delete-orphan")