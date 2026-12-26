"""Delivery partner model for the Eucrasia medicine delivery network."""
import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, Integer, Float, Boolean, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class DeliveryPartnerStatus(str, enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    ACTIVE = "active"
    OFFLINE = "offline"
    SUSPENDED = "suspended"


class DeliveryPartner(Base):
    __tablename__ = "delivery_partners"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    id_proof_type: Mapped[str | None] = mapped_column(String(50), nullable=True)  # Aadhaar, PAN, DL
    id_proof_number: Mapped[str | None] = mapped_column(String(100), nullable=True)

    status: Mapped[DeliveryPartnerStatus] = mapped_column(
        SQLEnum(DeliveryPartnerStatus), default=DeliveryPartnerStatus.PENDING, nullable=False
    )

    # Location tracking
    current_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    service_radius_km: Mapped[float] = mapped_column(Float, default=15.0, nullable=False)

    # Workload
    current_workload: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_concurrent_deliveries: Mapped[int] = mapped_column(Integer, default=3, nullable=False)

    # Auth
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )
