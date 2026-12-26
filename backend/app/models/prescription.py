import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, Integer, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class PrescriptionStatus(str, enum.Enum):
    ACTIVE = 'active'
    DISPENSED = 'dispensed'
    CANCELLED = 'cancelled'
    EXPIRED = 'expired'

class Prescription(Base):
    __tablename__ = 'prescriptions'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    consultation_id: Mapped[UUID] = mapped_column(ForeignKey('consultations.id', ondelete='CASCADE'), nullable=False)
    practitioner_id: Mapped[UUID] = mapped_column(ForeignKey('practitioners.id'), nullable=False)
    status: Mapped[PrescriptionStatus] = mapped_column(SQLEnum(PrescriptionStatus), default=PrescriptionStatus.ACTIVE, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=None)
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    consultation = relationship("Consultation", back_populates="prescriptions")
    practitioner = relationship("Practitioner")
    items = relationship("PrescriptionItem", back_populates="prescription", cascade="all, delete-orphan")

class PrescriptionItem(Base):
    __tablename__ = 'prescription_items'

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    prescription_id: Mapped[UUID] = mapped_column(ForeignKey('prescriptions.id', ondelete='CASCADE'), nullable=False)
    medicine_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    medication_name: Mapped[str] = mapped_column(String(255), nullable=False)
    dosage: Mapped[str] = mapped_column(String(100), nullable=False)
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    prescription = relationship("Prescription", back_populates="items")