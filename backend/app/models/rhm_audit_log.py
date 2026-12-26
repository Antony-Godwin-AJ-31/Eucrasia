import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, DateTime, JSON, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class RHMActorType(str, enum.Enum):
    USER = "USER"
    PATIENT = "PATIENT"
    CAREGIVER = "CAREGIVER"
    EMERGENCY_CONTACT = "EMERGENCY_CONTACT"
    PRACTITIONER = "PRACTITIONER"
    SYSTEM = "SYSTEM"

class RHMAuditLog(Base):
    __tablename__ = "rhm_audit_logs"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    actor_id: Mapped[str] = mapped_column(String(200))
    actor_type: Mapped[RHMActorType] = mapped_column(SQLEnum(RHMActorType))
    action: Mapped[str] = mapped_column(String(200))
    resource_type: Mapped[str] = mapped_column(String(100))
    resource_id: Mapped[str | None] = mapped_column(String(200))
    result: Mapped[str] = mapped_column(String(100))
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
