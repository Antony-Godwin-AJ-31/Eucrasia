from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import DateTime, ForeignKey, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class Vitals(Base):
    __tablename__ = 'vitals'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    consultation_id: Mapped[UUID] = mapped_column(ForeignKey('consultations.id'), unique=True, nullable=False)
    heart_rate: Mapped[int] = mapped_column(Integer, nullable=True)
    blood_pressure_systolic: Mapped[int] = mapped_column(Integer, nullable=True)
    blood_pressure_diastolic: Mapped[int] = mapped_column(Integer, nullable=True)
    temperature: Mapped[float] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    consultation = relationship("Consultation", back_populates="vitals")
