from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, DateTime, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class RHMBaseline(Base):
    __tablename__ = "rhm_baselines"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_session_id: Mapped[str] = mapped_column(String, index=True)
    vital_type: Mapped[str] = mapped_column(String(100))
    baseline_value: Mapped[float] = mapped_column(Float)
    variance: Mapped[float | None] = mapped_column(Float, nullable=True)
    data_points_used: Mapped[int] = mapped_column(Integer)
    
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
