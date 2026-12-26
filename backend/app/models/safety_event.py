from datetime import datetime, timezone
import enum
from uuid import UUID, uuid4
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class SafetyState(str, enum.Enum):
    NORMAL = 'NORMAL'
    EMERGENCY = 'EMERGENCY'
    CRISIS = 'CRISIS'

class SafetyEvent(Base):
    __tablename__ = 'safety_events'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    consultation_id: Mapped[UUID] = mapped_column(ForeignKey('consultations.id'), nullable=False)
    state: Mapped[SafetyState] = mapped_column(String, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    consultation = relationship("Consultation", back_populates="safety_events")
