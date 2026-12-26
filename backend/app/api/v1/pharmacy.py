"""
Pharmacy API: prescription orders (Path A), direct OTC orders (Path B),
OTP verification, and order status management.
"""
from fastapi import APIRouter, Depends, Cookie, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from uuid import UUID
from typing import List, Optional
from datetime import datetime, timezone
import hashlib

from app.db.session import get_db
from app.schemas.pharmacy import (
    OrderCreate, DirectOrderCreate, OrderOut, PrescriptionValidationResult,
    OTPResponse, OTPVerifyRequest, OrderStatusUpdate,
)
from app.services.pharmacy.factory import get_fulfillment_provider
from app.services.pharmacy.base import BaseFulfillmentProvider
from app.services.pharmacy.order_service import (
    validate_prescription_for_ordering,
    create_order,
    create_direct_order,
    update_order_status,
    cancel_order,
)
from app.services.otp_service import generate_otp, verify_otp, is_otp_expired
from app.models.medicine_order import MedicineOrder, DeliveryEvent, OrderStatus
from app.models.patient_session import PatientSession
from app.models.delivery_partner import DeliveryPartner
from app.api.v1.patient_session import get_or_create_patient_session
from app.api.v1.delivery_partners import get_current_delivery_partner

router = APIRouter()


async def get_patient_session(
    eucrasia_session: Optional[str] = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> PatientSession:
    if not eucrasia_session:
        raise HTTPException(status_code=401, detail="No patient session")
    token_hash = hashlib.sha256(eucrasia_session.encode()).hexdigest()
    result = await db.execute(
        select(PatientSession).where(
            PatientSession.session_token_hash == token_hash,
            PatientSession.is_active == True,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return session


@router.get("/validate/{prescription_id}", response_model=PrescriptionValidationResult)
async def validate_prescription(
    prescription_id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db),
):
    """Validate a prescription before ordering. Patient must own it via session."""
    return await validate_prescription_for_ordering(
        prescription_id=prescription_id,
        session_token_hash=session.session_token_hash,
        db=db,
    )


@router.post("/orders", response_model=OrderOut)
async def place_order(
    payload: OrderCreate,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db),
    provider: BaseFulfillmentProvider = Depends(get_fulfillment_provider),
):
    """Create a prescription-based medicine order (Path A)."""
    return await create_order(payload, session.id, db, provider)


@router.post("/direct-orders", response_model=OrderOut)
async def place_direct_order(
    payload: DirectOrderCreate,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    provider: BaseFulfillmentProvider = Depends(get_fulfillment_provider),
):
    """Create a direct OTC medicine order without prescription (Path B)."""
    session = await get_or_create_patient_session(request, response, db)
    return await create_direct_order(payload, session.id, db, provider)


@router.get("/orders", response_model=List[OrderOut])
async def list_orders(
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db),
):
    """Return medicine orders scoped strictly to the current patient session."""
    stmt = (
        select(MedicineOrder)
        .options(selectinload(MedicineOrder.items), selectinload(MedicineOrder.events))
        .where(MedicineOrder.patient_session_id == session.id)
        .order_by(MedicineOrder.created_at.desc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/orders/{order_id}", response_model=OrderOut)
async def get_order(
    order_id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve a specific order belonging to this patient session."""
    stmt = (
        select(MedicineOrder)
        .where(MedicineOrder.id == order_id)
        .options(selectinload(MedicineOrder.items), selectinload(MedicineOrder.events))
    )
    order = (await db.execute(stmt)).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.patient_session_id != session.id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    return order


@router.post("/orders/{order_id}/cancel", response_model=OrderOut)
async def cancel_patient_order(
    order_id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db),
    provider: BaseFulfillmentProvider = Depends(get_fulfillment_provider),
):
    """Cancel an in-progress order belonging to this patient session."""
    return await cancel_order(order_id, session.id, db, provider)


@router.patch("/orders/{order_id}/status", response_model=OrderOut)
async def update_status(
    order_id: UUID,
    payload: OrderStatusUpdate,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Transition an assigned order status (authenticated delivery partner only)."""
    order = await db.get(MedicineOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if str(order.delivery_partner_id) != str(partner.id):
        raise HTTPException(status_code=403, detail="This order is not assigned to you")

    try:
        new_status = OrderStatus(payload.status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {payload.status}")

    # Ensure a fresh pickup OTP exists when partner arrives for pickup
    if new_status == OrderStatus.PICKUP_VERIFICATION and (
        not order.pickup_otp_hash or is_otp_expired(order.otp_generated_at)
    ):
        pickup_plain, pickup_hash = generate_otp()
        order.pickup_otp_hash = pickup_hash
        order.otp_generated_at = datetime.now(timezone.utc)
        from app.core.config import get_settings
        hint = f" Pickup handover code: {pickup_plain}" if get_settings().ENVIRONMENT == "development" else ""
        db.add(
            DeliveryEvent(
                order_id=order.id,
                event_type="pickup_otp_issued",
                description=f"Pharmacy pickup OTP issued for partner verification.{hint}",
            )
        )
        await db.commit()

    return await update_order_status(order_id, new_status, payload.description, db)


@router.post("/orders/{order_id}/request-pickup-otp")
async def request_pickup_otp(
    order_id: UUID,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Issue or refresh a 6-digit pharmacy pickup OTP for an assigned delivery partner."""
    order = await db.get(MedicineOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if str(order.delivery_partner_id) != str(partner.id):
        raise HTTPException(status_code=403, detail="This order is not assigned to you")
    if order.pickup_verified_at:
        raise HTTPException(status_code=409, detail="Pickup has already been verified")

    pickup_plain, pickup_hash = generate_otp()
    order.pickup_otp_hash = pickup_hash
    order.otp_generated_at = datetime.now(timezone.utc)

    from app.core.config import get_settings
    is_dev = get_settings().ENVIRONMENT == "development"
    hint = f" Pharmacy handover code: {pickup_plain}" if is_dev else ""
    db.add(
        DeliveryEvent(
            order_id=order.id,
            event_type="pickup_otp_issued",
            description=f"Pickup OTP requested by delivery partner {partner.full_name}.{hint}",
        )
    )
    await db.commit()
    return {
        "message": "Pickup OTP generated at fulfilling pharmacy counter.",
        "expires_in_minutes": 15,
        "pickup_otp_hint": pickup_plain if is_dev else None,
    }


@router.post("/orders/{order_id}/generate-delivery-otp", response_model=OTPResponse)
async def generate_delivery_otp(
    order_id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db),
):
    """Generate a delivery confirmation OTP for the patient to share upon delivery."""
    order = await db.get(MedicineOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.patient_session_id != session.id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    delivery_plain, delivery_hash = generate_otp()
    order.delivery_otp_hash = delivery_hash
    order.otp_generated_at = datetime.now(timezone.utc)

    # Preserve already-verified pickup state; generate pickup OTP only if pickup hasn't completed yet
    extra_msg = ""
    if not order.pickup_verified_at and not order.pickup_otp_hash:
        pickup_plain, pickup_hash = generate_otp()
        order.pickup_otp_hash = pickup_hash
        extra_msg = f" Pickup code: {pickup_plain}."

    db.add(
        DeliveryEvent(
            order_id=order.id,
            event_type="delivery_otp_generated",
            description="Patient generated a 6-digit delivery verification OTP",
        )
    )
    await db.commit()

    return OTPResponse(
        otp=delivery_plain,
        expires_in_minutes=15,
        message=f"Your delivery OTP is {delivery_plain}. Share this code with your delivery partner on arrival.{extra_msg}",
    )


@router.post("/orders/{order_id}/verify-pickup", response_model=OrderOut)
async def verify_pickup_otp(
    order_id: UUID,
    payload: OTPVerifyRequest,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Verify pharmacy pickup handover via OTP (assigned delivery partner only)."""
    stmt = (
        select(MedicineOrder)
        .where(MedicineOrder.id == order_id)
        .options(selectinload(MedicineOrder.items), selectinload(MedicineOrder.events))
    )
    order = (await db.execute(stmt)).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if str(order.delivery_partner_id) != str(partner.id):
        raise HTTPException(status_code=403, detail="This order is not assigned to you")
    if not order.pickup_otp_hash:
        raise HTTPException(status_code=400, detail="No pickup OTP generated for this order")
    if is_otp_expired(order.otp_generated_at):
        raise HTTPException(status_code=410, detail="OTP has expired")
    if order.pickup_verified_at:
        raise HTTPException(status_code=409, detail="Pickup already verified")

    if not verify_otp(payload.otp.strip(), order.pickup_otp_hash):
        raise HTTPException(status_code=403, detail="Invalid pickup OTP")

    order.pickup_verified_at = datetime.now(timezone.utc)
    order.status = OrderStatus.MEDICINE_COLLECTED

    # Pre-generate delivery OTP hash timestamp reset if needed, keeping order moving smoothly
    db.add(
        DeliveryEvent(
            order_id=order.id,
            event_type="pickup_verified",
            description="Medicine handover from pharmacy verified via OTP",
        )
    )

    await db.commit()
    await db.refresh(order, attribute_names=["items", "events"])

    try:
        from app.api.v1.ws import ws_manager
        await ws_manager.broadcast_delivery_location(
            str(order.id), {"status": order.status.value, "event": "pickup_verified"}
        )
    except Exception:
        pass

    return order


@router.post("/orders/{order_id}/verify-delivery", response_model=OrderOut)
async def verify_delivery_otp(
    order_id: UUID,
    payload: OTPVerifyRequest,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Verify delivery to patient via OTP and decrement partner workload."""
    stmt = (
        select(MedicineOrder)
        .where(MedicineOrder.id == order_id)
        .options(selectinload(MedicineOrder.items), selectinload(MedicineOrder.events))
    )
    order = (await db.execute(stmt)).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if str(order.delivery_partner_id) != str(partner.id):
        raise HTTPException(status_code=403, detail="This order is not assigned to you")
    if not order.delivery_otp_hash:
        raise HTTPException(status_code=400, detail="Patient has not generated a delivery OTP yet")
    if is_otp_expired(order.otp_generated_at):
        raise HTTPException(status_code=410, detail="Delivery OTP has expired. Ask patient to generate a new code.")
    if order.delivery_verified_at:
        raise HTTPException(status_code=409, detail="Delivery already verified")

    if not verify_otp(payload.otp.strip(), order.delivery_otp_hash):
        raise HTTPException(status_code=403, detail="Invalid delivery OTP")

    order.delivery_verified_at = datetime.now(timezone.utc)
    order.status = OrderStatus.DELIVERED

    if partner.current_workload > 0:
        partner.current_workload = max(0, partner.current_workload - 1)

    db.add(
        DeliveryEvent(
            order_id=order.id,
            event_type="delivery_verified",
            description="Medicine delivery to patient verified via OTP",
        )
    )

    await db.commit()
    await db.refresh(order, attribute_names=["items", "events"])

    try:
        from app.api.v1.ws import ws_manager
        await ws_manager.broadcast_delivery_location(
            str(order.id), {"status": order.status.value, "event": "delivery_verified"}
        )
    except Exception:
        pass

    return order


@router.get("/prescriptions/my")
async def list_my_prescriptions(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Return all prescriptions linked to the current patient session along with order status."""
    from app.models.consultation import Consultation
    from app.models.prescription import Prescription
    from app.models.practitioner import Practitioner

    session = await get_or_create_patient_session(request, response, db)

    stmt = (
        select(Prescription)
        .join(Consultation, Prescription.consultation_id == Consultation.id)
        .options(selectinload(Prescription.items))
        .where(Consultation.patient_session_id == session.id)
        .order_by(Prescription.issued_at.desc())
    )
    prescriptions = (await db.execute(stmt)).scalars().all()

    prac_ids = list({rx.practitioner_id for rx in prescriptions if rx.practitioner_id})
    prac_map = {}
    if prac_ids:
        prac_res = await db.execute(select(Practitioner).where(Practitioner.id.in_(prac_ids)))
        prac_map = {str(p.id): p.full_name for p in prac_res.scalars().all()}

    rx_ids = [rx.id for rx in prescriptions]
    order_map = {}
    if rx_ids:
        orders_res = await db.execute(
            select(MedicineOrder).where(MedicineOrder.prescription_id.in_(rx_ids)).order_by(MedicineOrder.created_at.desc())
        )
        for o in orders_res.scalars().all():
            key = str(o.prescription_id)
            if key not in order_map:
                order_map[key] = {
                    "order_id": str(o.id),
                    "status": o.status.value,
                    "pharmacy_name": o.pharmacy_name,
                    "created_at": o.created_at.isoformat() if o.created_at else None,
                }

    return [
        {
            "id": str(rx.id),
            "consultation_id": str(rx.consultation_id),
            "practitioner_id": str(rx.practitioner_id),
            "practitioner_name": prac_map.get(str(rx.practitioner_id), "Clinician"),
            "status": rx.status.value,
            "notes": rx.notes,
            "issued_at": rx.issued_at.isoformat() if rx.issued_at else None,
            "valid_until": rx.valid_until.isoformat() if rx.valid_until else None,
            "order": order_map.get(str(rx.id)),
            "items": [
                {
                    "id": str(item.id),
                    "medicine_id": item.medicine_id,
                    "medication_name": item.medication_name,
                    "dosage": item.dosage,
                    "frequency": item.frequency,
                    "duration_days": item.duration_days,
                    "quantity": item.quantity,
                    "instructions": item.instructions,
                }
                for item in rx.items
            ],
        }
        for rx in prescriptions
    ]
