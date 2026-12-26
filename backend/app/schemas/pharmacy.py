from pydantic import BaseModel, field_validator, ConfigDict
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from app.models.medicine_order import OrderStatus


class OrderItemCreate(BaseModel):
    medicine_id: Optional[str] = None
    medication_name: str
    dosage: str = "Standard"
    quantity: int = 1
    unit_price: Optional[float] = None


class OrderCreate(BaseModel):
    prescription_id: UUID
    consultation_id: UUID
    delivery_address: str
    items: List[OrderItemCreate]

    @field_validator("delivery_address")
    @classmethod
    def address_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Delivery address cannot be empty")
        return v


class DirectOrderCreate(BaseModel):
    """For OTC / non-prescription medicine orders (Path B)."""
    delivery_address: str
    items: List[OrderItemCreate]
    pharmacy_id: Optional[str] = None
    pharmacy_name: Optional[str] = None
    pharmacy_address: Optional[str] = None
    pharmacy_phone: Optional[str] = None
    patient_lat: Optional[float] = None
    patient_lng: Optional[float] = None

    @field_validator("delivery_address")
    @classmethod
    def address_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Delivery address cannot be empty")
        return v


class DeliveryEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_type: str
    description: Optional[str]
    occurred_at: datetime


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    medication_name: str
    dosage: str
    quantity: int
    unit_price: Optional[float]
    is_available: bool


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    prescription_id: Optional[UUID] = None
    consultation_id: Optional[UUID] = None
    status: OrderStatus
    is_prescription_order: bool = True
    delivery_address: str
    tracking_id: Optional[str] = None
    estimated_delivery: Optional[datetime] = None
    pharmacy_id: Optional[str] = None
    pharmacy_name: Optional[str] = None
    pharmacy_phone: Optional[str] = None
    pharmacy_address: Optional[str] = None
    delivery_partner_name: Optional[str] = None
    delivery_partner_phone: Optional[str] = None
    otp_generated_at: Optional[datetime] = None
    pickup_verified_at: Optional[datetime] = None
    delivery_verified_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemOut]
    events: List[DeliveryEventOut]


class PartnerOrderDetail(BaseModel):
    """Privacy-preserving order view for assigned delivery partners (excludes clinical Rx contents)."""
    id: UUID
    status: OrderStatus
    is_prescription_order: bool
    pharmacy_name: Optional[str] = None
    pharmacy_address: Optional[str] = None
    pharmacy_phone: Optional[str] = None
    pharmacy_lat: Optional[float] = None
    pharmacy_lng: Optional[float] = None
    delivery_address: str
    items_count: int
    items: List[OrderItemOut] = []
    tracking_id: Optional[str] = None
    otp_generated_at: Optional[datetime] = None
    pickup_verified_at: Optional[datetime] = None
    delivery_verified_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    estimated_delivery: Optional[datetime] = None
    dev_pickup_otp_hint: Optional[str] = None
    events: List[DeliveryEventOut] = []


class PrescriptionValidationResult(BaseModel):
    is_valid: bool
    reason: Optional[str] = None
    prescription_id: Optional[UUID] = None
    practitioner_name: Optional[str] = None
    items: List[dict] = []


class OTPResponse(BaseModel):
    """Response when generating an OTP (shows the OTP to the patient once)."""
    otp: str
    expires_in_minutes: int = 15
    message: str = "Share this OTP with the delivery partner upon delivery. Do not share medical details."


class OTPVerifyRequest(BaseModel):
    otp: str


class OrderStatusUpdate(BaseModel):
    status: str
    description: Optional[str] = None
