import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Float, DateTime, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class VitalType(str, enum.Enum):
    HEART_RATE = "HEART_RATE"
    BP_SYSTOLIC = "BP_SYSTOLIC"
    BP_DIASTOLIC = "BP_DIASTOLIC"
    SPO2 = "SPO2"
    TEMPERATURE = "TEMPERATURE"
    RESPIRATORY_RATE = "RESPIRATORY_RATE"
    BLOOD_GLUCOSE = "BLOOD_GLUCOSE"
    ECG_EVENT = "ECG_EVENT"
    STEPS = "STEPS"
    ACTIVITY = "ACTIVITY"
    SLEEP = "SLEEP"
    DISTANCE = "DISTANCE"
    ACTIVE_ZONE_MINUTES = "ACTIVE_ZONE_MINUTES"
    STRESS_SCORE = "STRESS_SCORE"
    READINESS_SCORE = "READINESS_SCORE"
    SLEEP_DURATION = "SLEEP_DURATION"
    RESTLESSNESS = "RESTLESSNESS"
    HRV = "HRV"
    EDA = "EDA"
    FALL_EVENT = "FALL_EVENT"
    DEVICE_STATUS = "DEVICE_STATUS"

class MeasurementQuality(str, enum.Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    POOR_SIGNAL = "POOR_SIGNAL"
    INCOMPLETE = "INCOMPLETE"
    UNKNOWN = "UNKNOWN"
    DEVICE_UNAVAILABLE = "DEVICE_UNAVAILABLE"

class RHMVitalReading(Base):
    __tablename__ = "rhm_vital_readings"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_session_id: Mapped[str] = mapped_column(String, index=True)
    device_id: Mapped[UUID | None] = mapped_column(ForeignKey("rhm_devices.id", ondelete="SET NULL"))
    source: Mapped[str] = mapped_column(String(200))
    vital_type: Mapped[VitalType] = mapped_column(SQLEnum(VitalType))
    value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(20))
    measurement_quality: Mapped[MeasurementQuality] = mapped_column(SQLEnum(MeasurementQuality), default=MeasurementQuality.UNKNOWN)
    source_metadata: Mapped[dict | None] = mapped_column(JSON)
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
