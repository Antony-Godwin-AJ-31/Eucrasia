import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, DateTime, Enum as SQLEnum, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class MonitoringStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    UNAVAILABLE = "UNAVAILABLE"
    DISABLED = "DISABLED"

class SafetyStatus(str, enum.Enum):
    NORMAL = "NORMAL"
    ATTENTION = "ATTENTION"
    CRITICAL = "CRITICAL"
    MONITORING_UNAVAILABLE = "MONITORING_UNAVAILABLE"

class RHMMonitoringState(Base):
    __tablename__ = "rhm_monitoring_states"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_session_id: Mapped[str] = mapped_column(String, index=True, unique=True)
    status: Mapped[MonitoringStatus] = mapped_column(SQLEnum(MonitoringStatus), default=MonitoringStatus.DISABLED)
    pause_reason: Mapped[str | None] = mapped_column(String(500))
    safety_status: Mapped[SafetyStatus] = mapped_column(SQLEnum(SafetyStatus), default=SafetyStatus.MONITORING_UNAVAILABLE)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen_device: Mapped[str | None] = mapped_column(String(200))
    last_seen_event_type: Mapped[str | None] = mapped_column(String(100))
    last_normal_reading_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    enabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    safety_score_reasons: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
