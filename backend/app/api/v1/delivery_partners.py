"""
Delivery Partner API: Authenticated registration, status management, assignment handling,
and partner-scoped active order tracking (without exposing clinical Rx details).
"""
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from uuid import UUID, uuid4
from typing import List, Optional
from pydantic import BaseModel, ConfigDict
from datetime import datetime, timezone
import asyncio
import hashlib

from app.db.session import get_db
from app.core.config import get_settings
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, verify_token
from app.models.delivery_partner import DeliveryPartner, DeliveryPartnerStatus
from app.models.medicine_order import MedicineOrder, MedicineOrderItem, OrderStatus, DeliveryEvent
from app.models.pharmacy import Pharmacy
from app.models.patient_session import PatientSession
from app.schemas.pharmacy import PartnerOrderDetail, OrderItemOut
from app.services.otp_service import hash_otp
import re

router = APIRouter()


class DeliveryPartnerRegister(BaseModel):
    full_name: Optional[str] = None
    name: Optional[str] = None
    phone: str
    email: Optional[str] = None
    id_proof_type: Optional[str] = None
    id_proof_number: Optional[str] = None
    password: str


class DeliveryPartnerLogin(BaseModel):
    phone: str
    password: str


class DeliveryPartnerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    full_name: str
    phone: str
    email: Optional[str] = None
    status: DeliveryPartnerStatus
    current_workload: int
    max_concurrent_deliveries: int
    service_radius_km: float
    current_lat: Optional[float] = None
    current_lng: Optional[float] = None
    access_token: Optional[str] = None
    created_at: datetime | None = None


class DeliveryPartnerStatusUpdate(BaseModel):
    status: str
    current_lat: Optional[float] = None
    current_lng: Optional[float] = None


class DeliveryAssignment(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    order_id: UUID
    status: str
    pharmacy_name: Optional[str] = None
    pharmacy_address: Optional[str] = None
    pharmacy_phone: Optional[str] = None
    delivery_address: str
    items_count: int
    created_at: str | None = None


class AssignmentAction(BaseModel):
    action: str  # "accept" or "reject"


class PartnerLocationUpdate(BaseModel):
    lat: float
    lng: float
    order_id: Optional[str] = None


class PartnerHistoryResponse(BaseModel):
    completed_count: int
    active_count: int
    total_items_delivered: int
    estimated_earnings_inr: float
    orders: List[DeliveryAssignment] = []


async def get_current_delivery_partner(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> DeliveryPartner:
    auth_header = request.headers.get("Authorization")
    token = None
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1]
    else:
        token = request.cookies.get("partner_token") or request.cookies.get("access_token")

    if not token:
        raise HTTPException(status_code=401, detail="Delivery partner authentication required")

    try:
        payload = verify_token(token)
        if payload.get("role") != "delivery_partner":
            raise HTTPException(status_code=403, detail="Delivery partner credentials required")
        partner_id = UUID(payload["sub"])
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired delivery partner token")

    partner = await db.get(DeliveryPartner, partner_id)
    if not partner:
        raise HTTPException(status_code=404, detail="Delivery partner not found")
    return partner


def _issue_partner_cookies_and_out(response: Response, partner: DeliveryPartner) -> DeliveryPartnerOut:
    token = create_access_token(
        subject=str(partner.id),
        role="delivery_partner",
        email=partner.email,
        persistent=True,
    )
    refresh = create_refresh_token(subject=str(partner.id), role="delivery_partner", email=partner.email)
    response.set_cookie(key="partner_token", value=token, httponly=True, samesite="lax", max_age=31536000)
    response.set_cookie(key="access_token", value=token, httponly=True, samesite="lax", max_age=31536000)
    response.set_cookie(key="refresh_token", value=refresh, httponly=True, samesite="lax", max_age=31536000)

    out = DeliveryPartnerOut.model_validate(partner)
    out.access_token = token
    return out


@router.post("/register", response_model=DeliveryPartnerOut)
async def register_delivery_partner(
    payload: DeliveryPartnerRegister,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Register a new delivery partner with bcrypt password hashing."""
    existing = await db.execute(
        select(DeliveryPartner).where(DeliveryPartner.phone == payload.phone.strip())
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Phone number already registered")

    settings = get_settings()
    initial_status = DeliveryPartnerStatus.ACTIVE if settings.ENVIRONMENT == "development" else DeliveryPartnerStatus.PENDING

    partner = DeliveryPartner(
        full_name=(payload.full_name or payload.name or "Delivery Partner").strip(),
        phone=payload.phone.strip(),
        email=payload.email.strip().lower() if payload.email else None,
        id_proof_type=payload.id_proof_type,
        id_proof_number=payload.id_proof_number,
        password_hash=hash_password(payload.password),
        status=initial_status,
    )
    db.add(partner)
    await db.commit()
    await db.refresh(partner)
    return _issue_partner_cookies_and_out(response, partner)


@router.post("/login", response_model=DeliveryPartnerOut)
async def login_delivery_partner(
    payload: DeliveryPartnerLogin,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate a delivery partner by phone + password."""
    result = await db.execute(
        select(DeliveryPartner).where(DeliveryPartner.phone == payload.phone.strip())
    )
    partner = result.scalar_one_or_none()
    if not partner or not partner.password_hash:
        raise HTTPException(status_code=401, detail="Invalid phone or password")

    # Verify bcrypt first, fallback to legacy sha256 if migrating existing partner row
    valid = False
    try:
        valid = verify_password(payload.password, partner.password_hash)
    except Exception:
        valid = False

    if not valid:
        legacy_sha = hashlib.sha256(f"eucrasia_dp_{payload.password}".encode()).hexdigest()
        if legacy_sha == partner.password_hash:
            valid = True
            partner.password_hash = hash_password(payload.password)
            await db.commit()

    if not valid:
        raise HTTPException(status_code=401, detail="Invalid phone or password")

    return _issue_partner_cookies_and_out(response, partner)


@router.get("/me", response_model=DeliveryPartnerOut)
async def get_my_partner_profile(
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
):
    return DeliveryPartnerOut.model_validate(partner)


@router.patch("/{partner_id}/status", response_model=DeliveryPartnerOut)
async def update_partner_status(
    partner_id: UUID,
    payload: DeliveryPartnerStatusUpdate,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Update delivery partner status and live GPS coordinates."""
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    try:
        new_status = DeliveryPartnerStatus(payload.status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {payload.status}")

    settings = get_settings()
    if partner.status == DeliveryPartnerStatus.PENDING and new_status == DeliveryPartnerStatus.ACTIVE and settings.ENVIRONMENT != "development":
        raise HTTPException(status_code=403, detail="Partner verification required before going active")

    partner.status = new_status
    if payload.current_lat is not None:
        partner.current_lat = payload.current_lat
    if payload.current_lng is not None:
        partner.current_lng = payload.current_lng

    # When partner goes online, sweep waiting unassigned orders within capacity
    if new_status == DeliveryPartnerStatus.ACTIVE and partner.current_workload < partner.max_concurrent_deliveries:
        capacity = max(0, partner.max_concurrent_deliveries - partner.current_workload)
        if capacity > 0:
            waiting_stmt = (
                select(MedicineOrder)
                .where(
                    MedicineOrder.delivery_partner_id.is_(None),
                    MedicineOrder.status.in_([OrderStatus.DELIVERY_PARTNER_SEARCHING, OrderStatus.PHARMACY_CONFIRMED]),
                )
                .order_by(MedicineOrder.created_at.asc())
                .limit(capacity)
            )
            waiting_orders = (await db.execute(waiting_stmt)).scalars().all()
            for wo in waiting_orders:
                wo.delivery_partner_id = str(partner.id)
                wo.delivery_partner_name = partner.full_name
                wo.delivery_partner_phone = partner.phone
                wo.status = OrderStatus.DELIVERY_ASSIGNED
                db.add(
                    DeliveryEvent(
                        order_id=wo.id,
                        event_type="delivery_assigned",
                        description=f"Assigned to delivery partner {partner.full_name}",
                    )
                )

    await db.commit()
    await db.refresh(partner)
    return partner


@router.patch("/{partner_id}/location")
async def update_partner_location(
    partner_id: UUID,
    payload: PartnerLocationUpdate,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Update delivery partner GPS coordinates and broadcast live tracking over WebSocket."""
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    partner.current_lat = payload.lat
    partner.current_lng = payload.lng
    await db.commit()

    if payload.order_id:
        try:
            from app.api.v1.ws import ws_manager
            await ws_manager.broadcast_delivery_location(
                payload.order_id,
                {
                    "event": "location_update",
                    "lat": payload.lat,
                    "lng": payload.lng,
                    "partner_name": partner.full_name,
                },
            )
        except Exception:
            pass

    return {"status": "ok", "lat": partner.current_lat, "lng": partner.current_lng}


@router.get("/{partner_id}/available-orders", response_model=List[DeliveryAssignment])
async def get_available_orders(
    partner_id: UUID,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Return confirmed unassigned orders available for active delivery partners to claim."""
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    stmt = (
        select(MedicineOrder)
        .options(selectinload(MedicineOrder.items))
        .where(
            MedicineOrder.delivery_partner_id.is_(None),
            MedicineOrder.status.in_(
                [
                    OrderStatus.PHARMACY_CONFIRMED,
                    OrderStatus.DELIVERY_PARTNER_SEARCHING,
                    OrderStatus.PHARMACY_SELECTED,
                ]
            ),
        )
        .order_by(MedicineOrder.created_at.desc())
        .limit(20)
    )
    orders = (await db.execute(stmt)).scalars().all()
    return [
        DeliveryAssignment(
            order_id=o.id,
            status=o.status.value,
            pharmacy_name=o.pharmacy_name,
            pharmacy_address=o.pharmacy_address,
            pharmacy_phone=o.pharmacy_phone,
            delivery_address=o.delivery_address,
            items_count=len(o.items),
            created_at=o.created_at.isoformat() if o.created_at else None,
        )
        for o in orders
    ]


@router.post("/{partner_id}/claim/{order_id}", response_model=DeliveryAssignment)
async def claim_available_order(
    partner_id: UUID,
    order_id: UUID,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Claim an unassigned confirmed order and start en route to pharmacy."""
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    if partner.status != DeliveryPartnerStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Set your status to Online before claiming orders")
    if partner.current_workload >= partner.max_concurrent_deliveries:
        raise HTTPException(status_code=409, detail="Maximum concurrent deliveries reached")

    stmt = (
        select(MedicineOrder)
        .options(selectinload(MedicineOrder.items))
        .where(MedicineOrder.id == order_id)
    )
    order = (await db.execute(stmt)).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.delivery_partner_id is not None and str(order.delivery_partner_id) != str(partner_id):
        raise HTTPException(status_code=409, detail="Order was already claimed by another partner")

    order.delivery_partner_id = str(partner.id)
    order.delivery_partner_name = partner.full_name
    order.delivery_partner_phone = partner.phone
    order.status = OrderStatus.PARTNER_EN_ROUTE_TO_PHARMACY
    partner.current_workload += 1

    db.add(
        DeliveryEvent(
            order_id=order.id,
            event_type="assignment_accepted",
            description=f"Delivery partner {partner.full_name} claimed order and started pickup route",
        )
    )
    await db.commit()
    await db.refresh(order)

    try:
        from app.api.v1.ws import ws_manager
        await ws_manager.broadcast_delivery_location(
            str(order.id), {"status": order.status.value, "partner_name": partner.full_name}
        )
    except Exception:
        pass

    return DeliveryAssignment(
        order_id=order.id,
        status=order.status.value,
        pharmacy_name=order.pharmacy_name,
        pharmacy_address=order.pharmacy_address,
        pharmacy_phone=order.pharmacy_phone,
        delivery_address=order.delivery_address,
        items_count=len(order.items),
        created_at=order.created_at.isoformat() if order.created_at else None,
    )


@router.get("/{partner_id}/history", response_model=PartnerHistoryResponse)
async def get_partner_history(
    partner_id: UUID,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Return completed, cancelled, and historical deliveries with partner summary counters."""
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    stmt = (
        select(MedicineOrder)
        .options(selectinload(MedicineOrder.items))
        .where(MedicineOrder.delivery_partner_id == str(partner_id))
        .order_by(MedicineOrder.updated_at.desc())
    )
    all_orders = (await db.execute(stmt)).scalars().all()

    completed = [o for o in all_orders if o.status == OrderStatus.DELIVERED]
    active = [
        o for o in all_orders
        if o.status not in (OrderStatus.DELIVERED, OrderStatus.CANCELLED, OrderStatus.FAILED)
    ]
    historical = [
        o for o in all_orders
        if o.status in (OrderStatus.DELIVERED, OrderStatus.CANCELLED, OrderStatus.FAILED)
    ]

    total_items = sum(len(o.items) for o in completed)
    earnings = round(len(completed) * 45.0, 2)

    return PartnerHistoryResponse(
        completed_count=len(completed),
        active_count=len(active),
        total_items_delivered=total_items,
        estimated_earnings_inr=earnings,
        orders=[
            DeliveryAssignment(
                order_id=o.id,
                status=o.status.value,
                pharmacy_name=o.pharmacy_name,
                pharmacy_address=o.pharmacy_address,
                pharmacy_phone=o.pharmacy_phone,
                delivery_address=o.delivery_address,
                items_count=len(o.items),
                created_at=o.created_at.isoformat() if o.created_at else None,
            )
            for o in historical[:30]
        ],
    )


@router.get("/{partner_id}/assignments", response_model=List[DeliveryAssignment])
async def get_assignments(
    partner_id: UUID,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Get all active delivery assignments for the authenticated partner."""
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    result = await db.execute(
        select(MedicineOrder)
        .options(selectinload(MedicineOrder.items))
        .where(
            MedicineOrder.delivery_partner_id == str(partner_id),
            MedicineOrder.status.notin_([OrderStatus.DELIVERED, OrderStatus.CANCELLED, OrderStatus.FAILED]),
        )
        .order_by(MedicineOrder.created_at.desc())
    )
    orders = result.scalars().all()

    return [
        DeliveryAssignment(
            order_id=order.id,
            status=order.status.value,
            pharmacy_name=order.pharmacy_name,
            pharmacy_address=order.pharmacy_address,
            pharmacy_phone=order.pharmacy_phone,
            delivery_address=order.delivery_address,
            items_count=len(order.items),
            created_at=order.created_at.isoformat() if order.created_at else None,
        )
        for order in orders
    ]


@router.get("/{partner_id}/orders/{order_id}", response_model=PartnerOrderDetail)
async def get_partner_order_detail(
    partner_id: UUID,
    order_id: UUID,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Partner-safe order view for active delivery (no patient clinical details)."""
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    stmt = (
        select(MedicineOrder)
        .options(selectinload(MedicineOrder.items), selectinload(MedicineOrder.events))
        .where(MedicineOrder.id == order_id)
    )
    order = (await db.execute(stmt)).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if str(order.delivery_partner_id) != str(partner_id):
        raise HTTPException(status_code=403, detail="This order is not assigned to you")

    pharmacy_lat = None
    pharmacy_lng = None
    if order.pharmacy_id:
        try:
            ph = await db.get(Pharmacy, UUID(str(order.pharmacy_id)))
            if ph:
                pharmacy_lat = ph.lat
                pharmacy_lng = ph.lng
        except (ValueError, TypeError):
            pass

    safe_items = [
        OrderItemOut(
            id=it.id,
            medication_name="Sealed Prescription Item" if order.is_prescription_order else it.medication_name,
            dosage="Sealed Package" if order.is_prescription_order else it.dosage,
            quantity=it.quantity,
            unit_price=None if order.is_prescription_order else it.unit_price,
            is_available=it.is_available,
        )
        for it in order.items
    ]

    dev_pickup_otp_hint = None
    settings = get_settings()
    if settings.ENVIRONMENT == "development" and not order.pickup_verified_at:
        for ev in reversed(order.events):
            if ev.description:
                m = re.search(r"(?:handover code|pickup otp):\s*(\d{4,6})", ev.description, re.IGNORECASE)
                if m:
                    dev_pickup_otp_hint = m.group(1)
                    break

    return PartnerOrderDetail(
        id=order.id,
        status=order.status,
        is_prescription_order=order.is_prescription_order,
        pharmacy_name=order.pharmacy_name,
        pharmacy_address=order.pharmacy_address,
        pharmacy_phone=order.pharmacy_phone,
        pharmacy_lat=pharmacy_lat,
        pharmacy_lng=pharmacy_lng,
        delivery_address=order.delivery_address,
        items_count=len(order.items),
        items=safe_items,
        tracking_id=order.tracking_id,
        otp_generated_at=order.otp_generated_at,
        pickup_verified_at=order.pickup_verified_at,
        delivery_verified_at=order.delivery_verified_at,
        created_at=order.created_at,
        estimated_delivery=order.estimated_delivery,
        dev_pickup_otp_hint=dev_pickup_otp_hint,
        events=order.events,
    )


@router.post("/{partner_id}/orders/{order_id}/notify-arrival")
async def notify_patient_arrival(
    partner_id: UUID,
    order_id: UUID,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Notify the patient via WebSocket and timeline that the courier has arrived for OTP handover."""
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    order = await db.get(MedicineOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if str(order.delivery_partner_id) != str(partner_id):
        raise HTTPException(status_code=403, detail="This order is not assigned to you")

    db.add(
        DeliveryEvent(
            order_id=order.id,
            event_type="partner_arrived_notification",
            description=f"Delivery partner {partner.full_name} arrived at patient address and requested delivery OTP.",
        )
    )
    await db.commit()

    try:
        from app.api.v1.ws import ws_manager
        await ws_manager.broadcast_delivery_location(
            str(order.id),
            {
                "status": order.status.value,
                "event": "partner_arrived_otp_requested",
                "partner_name": partner.full_name,
            },
        )
    except Exception:
        pass

    return {"status": "notified", "order_id": str(order.id)}


@router.post("/{partner_id}/sample-order", response_model=DeliveryAssignment)
async def create_sample_order_for_partner(
    partner_id: UUID,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Development-only endpoint to create a sample dispatch order for testing partner flows."""
    settings = get_settings()
    if settings.ENVIRONMENT != "development":
        raise HTTPException(status_code=404, detail="Not found")
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    from app.services.patient_session_service import create_patient_session
    session_result = await db.execute(select(PatientSession.id).limit(1))
    patient_session_id = session_result.scalar_one_or_none()
    if not patient_session_id:
        sess, _ = await create_patient_session(db)
        patient_session_id = sess.id

    order = MedicineOrder(
        id=uuid4(),
        patient_session_id=patient_session_id,
        pharmacy_id=str(uuid4()),
        pharmacy_name="Apollo Pharmacy - Adyar Hub",
        pharmacy_address="42 Sardar Patel Road, Adyar, Chennai 600020",
        pharmacy_phone="+91-44-24410001",
        delivery_address="4B Coastal Towers, Besant Nagar Beach Road, Chennai 600090",
        status=OrderStatus.DELIVERY_ASSIGNED,
        delivery_partner_id=str(partner.id),
        delivery_partner_name=partner.full_name,
        delivery_partner_phone=partner.phone,
        pickup_otp_hash=hash_otp("123456"),
        delivery_otp_hash=hash_otp("654321"),
        otp_generated_at=datetime.now(timezone.utc),
        is_prescription_order=False,
    )
    db.add(order)
    await db.flush()

    item1 = MedicineOrderItem(
        order_id=order.id,
        medication_name="Dolo 650 Tablet",
        dosage="650mg",
        quantity=2,
        unit_price=34.0,
        is_available=True,
    )
    item2 = MedicineOrderItem(
        order_id=order.id,
        medication_name="Digene Gel Mint",
        dosage="200ml",
        quantity=1,
        unit_price=165.0,
        is_available=True,
    )
    db.add_all([item1, item2])
    db.add(
        DeliveryEvent(
            order_id=order.id,
            event_type="pharmacy_confirmed",
            description="Sample order ready for pickup. Dev pickup OTP: 123456, Dev delivery OTP: 654321",
        )
    )
    await db.commit()
    await db.refresh(order)

    return DeliveryAssignment(
        order_id=order.id,
        status=order.status.value,
        pharmacy_name=order.pharmacy_name,
        pharmacy_address=order.pharmacy_address,
        pharmacy_phone=order.pharmacy_phone,
        delivery_address=order.delivery_address,
        items_count=2,
        created_at=order.created_at.isoformat() if order.created_at else None,
    )


@router.patch("/{partner_id}/assignments/{order_id}", response_model=DeliveryAssignment)
async def handle_assignment(
    partner_id: UUID,
    order_id: UUID,
    payload: AssignmentAction,
    partner: DeliveryPartner = Depends(get_current_delivery_partner),
    db: AsyncSession = Depends(get_db),
):
    """Accept or reject a delivery assignment."""
    if partner.id != partner_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    stmt = select(MedicineOrder).options(selectinload(MedicineOrder.items)).where(MedicineOrder.id == order_id)
    order = (await db.execute(stmt)).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.delivery_partner_id != str(partner_id):
        raise HTTPException(status_code=403, detail="This assignment does not belong to you")

    items_count = len(order.items)

    if payload.action == "accept":
        order.status = OrderStatus.PARTNER_EN_ROUTE_TO_PHARMACY
        partner.current_workload += 1
        db.add(
            DeliveryEvent(
                order_id=order.id,
                event_type="assignment_accepted",
                description=f"Delivery partner {partner.full_name} accepted the assignment",
            )
        )
    elif payload.action == "reject":
        order.delivery_partner_id = None
        order.delivery_partner_name = None
        order.delivery_partner_phone = None
        order.status = OrderStatus.DELIVERY_PARTNER_SEARCHING
        db.add(
            DeliveryEvent(
                order_id=order.id,
                event_type="assignment_rejected",
                description="Delivery partner declined, searching for another partner",
            )
        )
        await db.commit()
        from app.services.pharmacy.internal_provider import InternalFulfillmentProvider
        asyncio.create_task(InternalFulfillmentProvider().reassign_order(order.id, exclude_partner_id=str(partner_id)))
        await db.refresh(order)
        return DeliveryAssignment(
            order_id=order.id,
            status=order.status.value,
            pharmacy_name=order.pharmacy_name,
            pharmacy_address=order.pharmacy_address,
            pharmacy_phone=order.pharmacy_phone,
            delivery_address=order.delivery_address,
            items_count=items_count,
            created_at=order.created_at.isoformat() if order.created_at else None,
        )
    else:
        raise HTTPException(status_code=400, detail="Action must be 'accept' or 'reject'")

    await db.commit()
    await db.refresh(order)

    try:
        from app.api.v1.ws import ws_manager
        await ws_manager.broadcast_delivery_location(
            str(order.id), {"status": order.status.value, "partner_name": partner.full_name}
        )
    except Exception:
        pass

    return DeliveryAssignment(
        order_id=order.id,
        status=order.status.value,
        pharmacy_name=order.pharmacy_name,
        pharmacy_address=order.pharmacy_address,
        pharmacy_phone=order.pharmacy_phone,
        delivery_address=order.delivery_address,
        items_count=items_count,
        created_at=order.created_at.isoformat() if order.created_at else None,
    )
