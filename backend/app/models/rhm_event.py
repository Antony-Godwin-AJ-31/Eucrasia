import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, DateTime, Enum as SQLEnum, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class EventType(str, enum.Enum):
    VITAL_ABNORMAL = "VITAL_ABNORMAL"
    FALL = "FALL"
    INACTIVITY = "INACTIVITY"
    MISSED_CHECKIN = "MISSED_CHECKIN"
    DEVICE_FAILURE = "DEVICE_FAILURE"
    SOS_TRIGGERED = "SOS_TRIGGERED"

class EventSeverity(str, enum.Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class EventStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    SUPPRESSED = "SUPPRESSED"
    ESCALATING = "ESCALATING"
    RESOLVED = "RESOLVED"

class EventContext(str, enum.Enum):
    RESTING = "RESTING"
    EXERCISE = "EXERCISE"
    SLEEPING = "SLEEPING"
    UNKNOWN = "UNKNOWN"

class RHMEvent(Base):
    __tablename__ = "rhm_events"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_session_id: Mapped[str] = mapped_column(String, index=True)
    event_type: Mapped[EventType] = mapped_column(SQLEnum(EventType))
    severity: Mapped[EventSeverity] = mapped_column(SQLEnum(EventSeverity))
    status: Mapped[EventStatus] = mapped_column(SQLEnum(EventStatus), default=EventStatus.ACTIVE)
    context: Mapped[EventContext] = mapped_column(SQLEnum(EventContext), default=EventContext.UNKNOWN)
    contributing_signals: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    description: Mapped[str] = mapped_column(String(500))
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    escalation_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    escalation_state: Mapped[str] = mapped_column(String(40), default="CONTACTS_PENDING")
    acknowledgment_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
