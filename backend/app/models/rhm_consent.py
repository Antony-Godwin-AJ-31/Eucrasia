import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Text, Boolean, DateTime, Enum as SQLEnum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class ConsentCategory(str, enum.Enum):
    HEART_RATE = "HEART_RATE"
    BLOOD_PRESSURE = "BLOOD_PRESSURE"
    SPO2 = "SPO2"
    TEMPERATURE = "TEMPERATURE"
    ACTIVITY = "ACTIVITY"
    SLEEP = "SLEEP"
    ECG = "ECG"
    LOCATION = "LOCATION"
    EMERGENCY_ALERTS = "EMERGENCY_ALERTS"
    CAREGIVER_SHARING = "CAREGIVER_SHARING"
    PRACTITIONER_SHARING = "PRACTITIONER_SHARING"
    AI_SUMMARY = "AI_SUMMARY"

class RHMConsent(Base):
    __tablename__ = "rhm_consents"
    __table_args__ = (
        UniqueConstraint("user_session_id", "data_category", name="uq_rhm_consents_user_session_data_category"),
    )
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_session_id: Mapped[str] = mapped_column(String, index=True)
    data_category: Mapped[ConsentCategory] = mapped_column(SQLEnum(ConsentCategory))
    purpose: Mapped[str] = mapped_column(Text)
    is_granted: Mapped[bool] = mapped_column(Boolean, default=False)
    granted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
