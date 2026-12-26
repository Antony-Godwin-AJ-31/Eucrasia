import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Boolean, DateTime, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class ShareType(str, enum.Enum):
    CAREGIVER = "CAREGIVER"
    EMERGENCY_CONTACT = "EMERGENCY_CONTACT"
    PRACTITIONER = "PRACTITIONER"

class RHMSharing(Base):
    __tablename__ = "rhm_sharings"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_session_id: Mapped[str] = mapped_column(String, index=True)
    share_type: Mapped[ShareType] = mapped_column(SQLEnum(ShareType))
    recipient_name: Mapped[str] = mapped_column(String(200))
    recipient_contact: Mapped[str | None] = mapped_column(String(200))
    recipient_practitioner_id: Mapped[UUID | None] = mapped_column(ForeignKey("practitioners.id", ondelete="SET NULL"))
    data_categories: Mapped[list | None] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
