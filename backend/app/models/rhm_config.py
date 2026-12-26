import enum
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, Integer, Boolean, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class GeolocationMode(str, enum.Enum):
    OFF = "OFF"
    EMERGENCY_ONLY = "EMERGENCY_ONLY"
    ALWAYS_ON = "ALWAYS_ON"

class RHMConfig(Base):
    __tablename__ = "rhm_configs"
    
    user_session_id: Mapped[str] = mapped_column(String, primary_key=True)
    check_in_interval_hours: Mapped[int] = mapped_column(Integer, default=8)
    next_check_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    inactivity_threshold_minutes: Mapped[int] = mapped_column(Integer, default=10)
    patient_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    geolocation_mode: Mapped[GeolocationMode] = mapped_column(SQLEnum(GeolocationMode), default=GeolocationMode.EMERGENCY_ONLY)
    fall_detection_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    caregiver_emergency_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
