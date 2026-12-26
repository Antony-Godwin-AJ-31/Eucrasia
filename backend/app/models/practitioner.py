import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Boolean, DateTime, Text, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class PractitionerRole(str, enum.Enum):
    PRACTITIONER = "practitioner"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"

class KYCStatus(str, enum.Enum):
    PENDING = "PENDING"
    IN_REVIEW = "IN_REVIEW"
    VERIFIED = "VERIFIED"
    FAILED = "FAILED"
    REQUIRES_ACTION = "REQUIRES_ACTION"
    EXPIRED = "EXPIRED"
    SUSPENDED = "SUSPENDED"

class Practitioner(Base):
    __tablename__ = "practitioners"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[PractitionerRole] = mapped_column(default=PractitionerRole.PRACTITIONER, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    specialty: Mapped[str | None] = mapped_column(String(255), nullable=True)
    professional_info: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    is_available_for_virtual: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    available_days: Mapped[str | None] = mapped_column(String(200), nullable=True)
    available_time_windows: Mapped[str | None] = mapped_column(String(200), nullable=True)

    profile_picture_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    gender: Mapped[str | None] = mapped_column(String(50), nullable=True)
    languages: Mapped[str | None] = mapped_column(String(500), nullable=True)
    consultation_fee: Mapped[int] = mapped_column(default=0, nullable=False)
    consultation_modes: Mapped[str | None] = mapped_column(String(100), nullable=True)
    bio: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    online_status: Mapped[str] = mapped_column(String(20), default="offline", nullable=False)
    avg_rating: Mapped[float] = mapped_column(default=0.0, nullable=False)
    total_reviews: Mapped[int] = mapped_column(default=0, nullable=False)
    total_consultations: Mapped[int] = mapped_column(default=0, nullable=False)
    estimated_wait_minutes: Mapped[int] = mapped_column(default=0, nullable=False)

    # Contact and Practice
    phone_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    clinic_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    clinic_address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    years_of_experience: Mapped[int | None] = mapped_column(nullable=True)
    education: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    degree: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # KYC & Identity
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    identity_document_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    identity_document_number: Mapped[str | None] = mapped_column(String(255), nullable=True)
    identity_document_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    liveness_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Professional Registration
    mci_registration_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    medical_council: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # Old fields for backward compatibility (can be migrated to generic ones later)
    aadhaar_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    pan_number: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # Verification Status Tracking
    phone_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    identity_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    liveness_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    professional_registration_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    kyc_status: Mapped[str] = mapped_column(String(30), default=KYCStatus.PENDING, nullable=False)
    
    # Legacy fields
    verification_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    onboarding_complete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    notes = relationship("PractitionerNote", back_populates="author", cascade="all, delete-orphan")
