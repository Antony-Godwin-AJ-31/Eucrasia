"""
Order service: handles both prescription-based orders (Path A) and direct OTC orders (Path B).
"""
from uuid import UUID
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func
from sqlalchemy.orm import selectinload
from fastapi import HTTPException

from app.db.datetime_utils import ensure_utc
from app.models.prescription import Prescription, PrescriptionStatus
from app.models.medicine_order import MedicineOrder, MedicineOrderItem, DeliveryEvent, OrderStatus
from app.models.patient_session import PatientSession
from app.models.delivery_partner import DeliveryPartner
from app.models.medicine import Medicine, RegulatoryClassification
from app.schemas.pharmacy import OrderCreate, DirectOrderCreate, PrescriptionValidationResult
from app.services.pharmacy.base import BaseFulfillmentProvider
from app.services.pharmacy.order_state_machine import assert_transition, get_cancellable_states


CONTROLLED_GENERIC_BLOCKLIST = (
    "morphine", "fentanyl", "ketamine", "methadone", "oxycodone", "pethidine",
    "alprazolam", "clonazepam", "lorazepam", "diazepam", "zolpidem", "tramadol",
    "codeine", "methylphenidate", "amphetamine", "buprenorphine",
)


async def validate_prescription_for_ordering(
    prescription_id: UUID,
    session_token_hash: str,
    db: AsyncSession,
) -> PrescriptionValidationResult:
    """Server-side prescription validation before ordering."""
    stmt_rx = (
        select(Prescription)
        .options(selectinload(Prescription.items), selectinload(Prescription.practitioner))
        .where(Prescription.id == prescription_id)
    )
    rx = (await db.execute(stmt_rx)).scalar_one_or_none()
    if not rx:
        return PrescriptionValidationResult(is_valid=False, reason="Prescription not found")

    if rx.status != PrescriptionStatus.ACTIVE:
        return PrescriptionValidationResult(
            is_valid=False,
            reason=f"Prescription is {rx.status.value}, not active",
        )

    valid_until = ensure_utc(rx.valid_until)
    if valid_until and datetime.now(timezone.utc) > valid_until:
        return PrescriptionValidationResult(is_valid=False, reason="Prescription has expired")

    from app.models.consultation import Consultation
    consultation = await db.get(Consultation, rx.consultation_id)
    if not consultation:
        return PrescriptionValidationResult(is_valid=False, reason="Linked consultation not found")

    stmt = select(PatientSession).where(
        PatientSession.session_token_hash == session_token_hash,
        PatientSession.id == consultation.patient_session_id,
    )
    patient_session = (await db.execute(stmt)).scalar_one_or_none()
    if not patient_session:
        return PrescriptionValidationResult(
            is_valid=False, reason="This prescription does not belong to your session"
        )

    items = [
        {
            "medicine_id": item.medicine_id,
            "medication_name": item.medication_name,
            "dosage": item.dosage,
            "quantity": item.quantity,
        }
        for item in rx.items
    ]

    practitioner_name = rx.practitioner.full_name if rx.practitioner else None

    return PrescriptionValidationResult(
        is_valid=True,
        prescription_id=rx.id,
        practitioner_name=practitioner_name,
        items=items,
    )


async def create_order(
    payload: OrderCreate,
    patient_session_id: UUID,
    db: AsyncSession,
    provider: BaseFulfillmentProvider,
) -> MedicineOrder:
    """Create and submit a prescription-based medicine order (Path A)."""
    from app.models.consultation import Consultation

    stmt_rx = (
        select(Prescription)
        .options(selectinload(Prescription.items))
        .where(Prescription.id == payload.prescription_id)
    )
    rx = (await db.execute(stmt_rx)).scalar_one_or_none()
    if not rx or rx.status != PrescriptionStatus.ACTIVE:
        raise HTTPException(status_code=422, detail="Prescription is not valid for ordering")

    valid_until = ensure_utc(rx.valid_until)
    if valid_until and datetime.now(timezone.utc) > valid_until:
        raise HTTPException(status_code=422, detail="Prescription has expired")

    consultation = await db.get(Consultation, payload.consultation_id)
    if not consultation or consultation.patient_session_id != patient_session_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    if rx.consultation_id != payload.consultation_id:
        raise HTTPException(status_code=403, detail="Prescription does not match consultation")

    existing = await db.execute(
        select(MedicineOrder).where(
            MedicineOrder.prescription_id == payload.prescription_id,
            MedicineOrder.status.notin_([OrderStatus.CANCELLED, OrderStatus.FAILED]),
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="An order already exists for this prescription")

    order = MedicineOrder(
        prescription_id=payload.prescription_id,
        consultation_id=payload.consultation_id,
        patient_session_id=patient_session_id,
        status=OrderStatus.ORDER_CREATED,
        is_prescription_order=True,
        delivery_address=payload.delivery_address,
    )
    db.add(order)
    await db.flush()

    order_items_data = []
    for it in payload.items:
        unit_price = it.unit_price
        if unit_price is None and it.medicine_id:
            med = await db.get(Medicine, it.medicine_id)
            if med:
                unit_price = med.mrp_inr
        item = MedicineOrderItem(
            order_id=order.id,
            medication_name=it.medication_name,
            dosage=it.dosage,
            quantity=it.quantity,
            unit_price=unit_price,
            is_available=True,
        )
        db.add(item)
        order_items_data.append({"medication_name": it.medication_name, "dosage": it.dosage, "quantity": it.quantity})

    try:
        result = await provider.submit_order(order.id, order_items_data, payload.delivery_address, db=db)
        order.provider_ref = result.get("provider_ref")
        order.tracking_id = result.get("tracking_id")
        order.status = OrderStatus.PHARMACY_SEARCHING
        if result.get("estimated_delivery"):
            order.estimated_delivery = datetime.fromisoformat(result["estimated_delivery"])

        db.add(
            DeliveryEvent(
                order_id=order.id,
                event_type="order_submitted",
                description=f"Prescription order submitted to {provider.provider_name}. Matching pharmacy & partner.",
            )
        )
        rx.status = PrescriptionStatus.DISPENSED
    except Exception as e:
        order.status = OrderStatus.FAILED
        db.add(
            DeliveryEvent(
                order_id=order.id,
                event_type="submission_failed",
                description=f"Provider error: {str(e)[:200]}",
            )
        )

    await db.commit()
    await db.refresh(order, attribute_names=["items", "events"])
    return order


async def _resolve_and_validate_otc_item(db: AsyncSession, it) -> tuple[Optional[float], str]:
    med_name = it.medication_name.strip()
    if not med_name:
        raise HTTPException(status_code=422, detail="Medicine name cannot be empty")

    med = None
    if it.medicine_id:
        med = await db.get(Medicine, it.medicine_id)

    if not med:
        stmt = (
            select(Medicine)
            .where(
                or_(
                    func.lower(Medicine.brand_name) == med_name.lower(),
                    func.lower(Medicine.generic_name) == med_name.lower(),
                )
            )
            .limit(5)
        )
        matches = (await db.execute(stmt)).scalars().all()
        if matches:
            # Prefer restricted/Rx check if any exact match requires prescription
            rx_match = next((m for m in matches if m.is_restricted or m.requires_prescription), None)
            med = rx_match or matches[0]

    if med:
        if med.is_restricted or med.regulatory_classification == RegulatoryClassification.RESTRICTED:
            raise HTTPException(
                status_code=403,
                detail=f"{med.brand_name} is a Schedule X / restricted medicine and cannot be ordered via direct OTC checkout.",
            )
        if med.requires_prescription or med.is_heavy_medication:
            raise HTTPException(
                status_code=403,
                detail=f"{med.brand_name} requires a valid practitioner prescription.",
            )
        return med.mrp_inr, med.brand_name

    lowered = med_name.lower()
    if any(tok in lowered for tok in CONTROLLED_GENERIC_BLOCKLIST):
        raise HTTPException(
            status_code=403,
            detail=f"{med_name} contains controlled/prescription ingredients and requires a practitioner prescription.",
        )

    return it.unit_price, med_name


async def create_direct_order(
    payload: DirectOrderCreate,
    patient_session_id: UUID,
    db: AsyncSession,
    provider: BaseFulfillmentProvider,
) -> MedicineOrder:
    """Create a direct OTC medicine order without a prescription (Path B)."""
    if not payload.items:
        raise HTTPException(status_code=422, detail="Order must contain at least one item")

    resolved_items = []
    for it in payload.items:
        unit_price, clean_name = await _resolve_and_validate_otc_item(db, it)
        resolved_items.append((it, unit_price, clean_name))

    order = MedicineOrder(
        prescription_id=None,
        consultation_id=None,
        patient_session_id=patient_session_id,
        status=OrderStatus.ORDER_CREATED,
        is_prescription_order=False,
        delivery_address=payload.delivery_address,
        pharmacy_id=payload.pharmacy_id,
        pharmacy_name=payload.pharmacy_name,
        pharmacy_address=payload.pharmacy_address,
        pharmacy_phone=payload.pharmacy_phone,
    )
    db.add(order)
    await db.flush()

    order_items_data = []
    for it, unit_price, clean_name in resolved_items:
        item = MedicineOrderItem(
            order_id=order.id,
            medication_name=clean_name,
            dosage=it.dosage or "Standard",
            quantity=max(1, it.quantity),
            unit_price=unit_price,
            is_available=True,
        )
        db.add(item)
        order_items_data.append(
            {"medication_name": clean_name, "dosage": it.dosage or "Standard", "quantity": max(1, it.quantity)}
        )

    try:
        result = await provider.submit_order(order.id, order_items_data, payload.delivery_address, db=db)
        order.provider_ref = result.get("provider_ref")
        order.tracking_id = result.get("tracking_id")
        order.status = OrderStatus.PHARMACY_SEARCHING
        if result.get("estimated_delivery"):
            order.estimated_delivery = datetime.fromisoformat(result["estimated_delivery"])

        db.add(
            DeliveryEvent(
                order_id=order.id,
                event_type="order_submitted",
                description="OTC order submitted. Assigning pharmacy and delivery partner.",
            )
        )
    except Exception as e:
        order.status = OrderStatus.FAILED
        db.add(
            DeliveryEvent(
                order_id=order.id,
                event_type="submission_failed",
                description=f"Provider error: {str(e)[:200]}",
            )
        )

    await db.commit()
    await db.refresh(order, attribute_names=["items", "events"])
    return order


async def update_order_status(
    order_id: UUID,
    new_status: OrderStatus,
    description: str | None,
    db: AsyncSession,
) -> MedicineOrder:
    """Transition an order to a new status with state machine validation."""
    order = await db.get(MedicineOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    assert_transition(order.status, new_status)

    order.status = new_status
    db.add(
        DeliveryEvent(
            order_id=order.id,
            event_type=f"status_changed_to_{new_status.value}",
            description=description or f"Order status updated to {new_status.value}",
        )
    )

    await db.commit()
    await db.refresh(order, attribute_names=["items", "events"])

    try:
        from app.api.v1.ws import ws_manager
        await ws_manager.broadcast_delivery_location(
            str(order.id),
            {"status": order.status.value, "description": description or order.status.value},
        )
    except Exception:
        pass

    return order


async def cancel_order(
    order_id: UUID,
    patient_session_id: UUID,
    db: AsyncSession,
    provider: BaseFulfillmentProvider,
) -> MedicineOrder:
    order = await db.get(MedicineOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.patient_session_id != patient_session_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    cancellable = get_cancellable_states()
    if order.status not in cancellable:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot cancel an order in '{order.status.value}' state",
        )

    if order.provider_ref:
        try:
            await provider.cancel_order(order.provider_ref)
        except Exception:
            pass

    # Release partner workload if partner had accepted
    post_accept_states = {
        OrderStatus.PARTNER_EN_ROUTE_TO_PHARMACY,
        OrderStatus.ARRIVED_AT_PHARMACY,
        OrderStatus.PICKUP_VERIFICATION,
    }
    if order.delivery_partner_id and order.status in post_accept_states:
        try:
            partner = await db.get(DeliveryPartner, UUID(order.delivery_partner_id))
            if partner and partner.current_workload > 0:
                partner.current_workload = max(0, partner.current_workload - 1)
        except Exception:
            pass

    order.status = OrderStatus.CANCELLED
    db.add(
        DeliveryEvent(
            order_id=order.id,
            event_type="cancelled",
            description="Order cancelled by patient",
        )
    )

    if order.is_prescription_order and order.prescription_id:
        rx = await db.get(Prescription, order.prescription_id)
        if rx and rx.status == PrescriptionStatus.DISPENSED:
            rx.status = PrescriptionStatus.ACTIVE

    await db.commit()
    await db.refresh(order, attribute_names=["items", "events"])
    return order
