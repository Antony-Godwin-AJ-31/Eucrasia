"""Medicine catalogue model with Indian regulatory classification."""
from enum import Enum as PyEnum
from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy import String, Text, Boolean, Float, DateTime, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class RegulatoryClassification(str, PyEnum):
    NON_PRESCRIPTION_ELIGIBLE = "non_prescription_eligible"
    PRESCRIPTION_REQUIRED = "prescription_required"
    RESTRICTED = "restricted"
    UNAVAILABLE_FOR_EUCRASIA = "unavailable_for_eucrasia"
    UNKNOWN = "unknown"


class ScheduleCategory(str, PyEnum):
    NONE = "none"
    SCHEDULE_H = "schedule_h"
    SCHEDULE_H1 = "schedule_h1"
    SCHEDULE_X = "schedule_x"
    OTHER = "other"


class MedicineStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING_REVIEW = "pending_review"


class Medicine(Base):
    __tablename__ = "medicines"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    brand_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    generic_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    active_ingredients: Mapped[str] = mapped_column(Text, nullable=False)
    strength: Mapped[str] = mapped_column(String(100), nullable=False)
    dosage_form: Mapped[str] = mapped_column(String(100), nullable=False)
    manufacturer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    regulatory_classification: Mapped[RegulatoryClassification] = mapped_column(
        SQLEnum(RegulatoryClassification), default=RegulatoryClassification.UNKNOWN, nullable=False
    )
    schedule_category: Mapped[ScheduleCategory] = mapped_column(
        SQLEnum(ScheduleCategory), default=ScheduleCategory.NONE, nullable=False
    )
    requires_prescription: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_restricted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    therapeutic_category: Mapped[str] = mapped_column(String(120), default="General Care", nullable=False, index=True)
    subcategory: Mapped[str | None] = mapped_column(String(120), nullable=True)
    composition: Mapped[str | None] = mapped_column(Text, nullable=True)
    pack_size: Mapped[str | None] = mapped_column(String(120), nullable=True)
    mrp_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    indications: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_heavy_medication: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    search_aliases: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[MedicineStatus] = mapped_column(
        SQLEnum(MedicineStatus), default=MedicineStatus.ACTIVE, nullable=False
    )
    classification_source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )
