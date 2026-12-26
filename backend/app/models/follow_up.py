from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import Text, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class FollowUpPlan(Base):
    __tablename__ = 'follow_up_plans'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    consultation_id: Mapped[UUID] = mapped_column(ForeignKey('consultations.id', ondelete='CASCADE'), unique=True, nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    timeframe_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recommended_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=None)

    consultation = relationship("Consultation", back_populates="follow_up_plan")