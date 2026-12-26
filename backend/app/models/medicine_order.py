"""Medicine order models with extended state machine for delivery lifecycle."""
import enum
from datetime import datetime, timezone
from uuid import UUID, uuid4
from sqlalchemy import String, Text, DateTime, Integer, Float, Boolean, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class OrderStatus(str, enum.Enum):
    """
    Extended order lifecycle following the user's specified flow:
    Practitioner prescribes → Delivery partner assigned → e-prescription to pharmacy
    → Nearest pharmacy chosen → Pickup → Delivery to user with OTP verification

    Also supports direct OTC orders (Path B).
    """
    # Order creation
    ORDER_CREATED = "order_created"
    # Pharmacy discovery and selection
    PHARMACY_SEARCHING = "pharmacy_searching"
    PHARMACY_SELECTED = "pharmacy_selected"
    AWAITING_PHARMACY_CONFIRMATION = "awaiting_pharmacy_confirmation"
    PHARMACY_CONFIRMED = "pharmacy_confirmed"
    # Delivery partner assignment
    DELIVERY_PARTNER_SEARCHING = "delivery_partner_searching"
    DELIVERY_ASSIGNED = "delivery_assigned"
    # Pickup phase
    PARTNER_EN_ROUTE_TO_PHARMACY = "partner_en_route_to_pharmacy"
    ARRIVED_AT_PHARMACY = "arrived_at_pharmacy"
    PICKUP_VERIFICATION = "pickup_verification"
    MEDICINE_COLLECTED = "medicine_collected"
    # Delivery phase
    PARTNER_EN_ROUTE_TO_PATIENT = "partner_en_route_to_patient"
    ARRIVED_AT_PATIENT = "arrived_at_patient"
    DELIVERY_VERIFICATION = "delivery_verification"
    DELIVERED = "delivered"
    # Terminal states
    CANCELLED = "cancelled"
    FAILED = "failed"

    # Legacy aliases (for backward-compat with existing orders)
    PENDING = "pending"
    PROCESSING = "processing"
    FULFILLING = "fulfilling"
    PACKED = "packed"
    DISPATCHED = "dispatched"
    UNAVAILABLE = "unavailable"


class MedicineOrder(Base):
    __tablename__ = "medicine_orders"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    prescription_id: Mapped[UUID | None] = mapped_column(ForeignKey("prescriptions.id"), nullable=True)
    consultation_id: Mapped[UUID | None] = mapped_column(ForeignKey("consultations.id"), nullable=True)
    patient_session_id: Mapped[UUID] = mapped_column(ForeignKey("patient_sessions.id"), nullable=False)
    status: Mapped[OrderStatus] = mapped_column(SQLEnum(OrderStatus), default=OrderStatus.ORDER_CREATED, nullable=False)

    # Order type
    is_prescription_order: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Delivery info
    delivery_address: Mapped[str] = mapped_column(Text, nullable=False)
    tracking_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    provider_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estimated_delivery: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Pharmacy assignment
    pharmacy_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    pharmacy_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pharmacy_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    pharmacy_address: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Delivery partner assignment
    delivery_partner_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    delivery_partner_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    delivery_partner_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # OTP verification - hashes only, never plaintext
    pickup_otp_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    delivery_otp_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    otp_generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pickup_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivery_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    prescription = relationship("Prescription", foreign_keys=[prescription_id])
    items = relationship("MedicineOrderItem", back_populates="order", cascade="all, delete-orphan")
    events = relationship("DeliveryEvent", back_populates="order", cascade="all, delete-orphan", order_by="DeliveryEvent.occurred_at")


class MedicineOrderItem(Base):
    __tablename__ = "medicine_order_items"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    order_id: Mapped[UUID] = mapped_column(ForeignKey("medicine_orders.id", ondelete="CASCADE"), nullable=False)
    medication_name: Mapped[str] = mapped_column(String(255), nullable=False)
    dosage: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_available: Mapped[bool] = mapped_column(default=True, nullable=False)

    order = relationship("MedicineOrder", back_populates="items")


class DeliveryEvent(Base):
    __tablename__ = "delivery_events"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    order_id: Mapped[UUID] = mapped_column(ForeignKey("medicine_orders.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    order = relationship("MedicineOrder", back_populates="events")
