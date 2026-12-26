"""Eucrasia-registered pharmacy model."""
import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, Float, Boolean, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class PharmacyVerificationStatus(str, enum.Enum):
    DISCOVERED = "discovered"
    LICENSE_PENDING = "license_pending"
    LICENSE_VERIFIED = "license_verified"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REJECTED = "rejected"


class Pharmacy(Base):
    __tablename__ = "pharmacies"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    osm_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    verification_status: Mapped[PharmacyVerificationStatus] = mapped_column(
        SQLEnum(PharmacyVerificationStatus), default=PharmacyVerificationStatus.DISCOVERED, nullable=False
    )
    is_24_7: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    operating_hours: Mapped[str | None] = mapped_column(String(255), nullable=True)
    license_number: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )
