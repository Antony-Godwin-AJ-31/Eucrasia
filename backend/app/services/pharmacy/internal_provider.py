import asyncio
import random
from uuid import UUID
from typing import Optional
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog

from .base import BaseFulfillmentProvider
from app.db.session import AsyncSessionLocal
from app.models.medicine_order import MedicineOrder, OrderStatus, DeliveryEvent
from app.models.pharmacy import Pharmacy, PharmacyVerificationStatus
from app.models.delivery_partner import DeliveryPartner, DeliveryPartnerStatus
from app.services.otp_service import generate_otp
from app.core.config import get_settings

logger = structlog.get_logger()


class InternalFulfillmentProvider(BaseFulfillmentProvider):
    """
    Eucrasia's internal fulfillment network.
    Routes orders to verified pharmacies and dispatches available delivery partners.
    """

    @property
    def provider_name(self) -> str:
        return "Eucrasia Delivery Network"

    async def submit_order(
        self,
        order_id: UUID,
        items: list,
        delivery_address: str,
        db: Optional[AsyncSession] = None,
    ) -> dict:
        # Never pass request-scoped db into background tasks (get_db closes it after response)
        asyncio.create_task(self._process_assignment(order_id))

        ref = f"EUC-{str(order_id)[:8].upper()}"
        return {
            "provider_ref": ref,
            "tracking_id": f"TRK-{random.randint(100000, 999999)}",
            "estimated_days": 1,
            "estimated_delivery": (datetime.now(timezone.utc) + timedelta(minutes=45)).isoformat(),
        }

    async def _process_assignment(self, order_id: UUID):
        """Open a dedicated AsyncSession to match pharmacy + delivery partner."""
        await asyncio.sleep(1.5)
        try:
            async with AsyncSessionLocal() as db:
                order = await db.get(MedicineOrder, order_id)
                if not order or order.status in (OrderStatus.CANCELLED, OrderStatus.FAILED, OrderStatus.DELIVERED):
                    return

                # 1. Confirm pharmacy (use selected pharmacy if present, else pick nearest active seeded pharmacy)
                if not order.pharmacy_name:
                    pharmacies = await db.execute(
                        select(Pharmacy).where(Pharmacy.verification_status == PharmacyVerificationStatus.ACTIVE)
                    )
                    pharmacy_list = pharmacies.scalars().all()
                    if pharmacy_list:
                        pharmacy = pharmacy_list[0]
                        order.pharmacy_id = str(pharmacy.id)
                        order.pharmacy_name = pharmacy.name
                        order.pharmacy_phone = pharmacy.phone
                        order.pharmacy_address = pharmacy.address
                    else:
                        order.pharmacy_name = "Apollo Pharmacy - Express Partner Hub"
                        order.pharmacy_address = "Central Verified Pharmacy Dispatch"
                        order.pharmacy_phone = "+91-44-24410001"

                order.status = OrderStatus.PHARMACY_CONFIRMED
                pickup_plain, pickup_hash = generate_otp()
                order.pickup_otp_hash = pickup_hash
                order.otp_generated_at = datetime.now(timezone.utc)

                settings = get_settings()
                desc = f"Order confirmed by {order.pharmacy_name}."
                if settings.ENVIRONMENT == "development":
                    desc += f" Pharmacy handover code: {pickup_plain}"

                db.add(
                    DeliveryEvent(
                        order_id=order.id,
                        event_type="pharmacy_confirmed",
                        description=desc,
                    )
                )
                await db.commit()

                try:
                    from app.api.v1.ws import ws_manager
                    await ws_manager.broadcast_delivery_location(
                        str(order.id),
                        {"status": order.status.value, "pharmacy_name": order.pharmacy_name},
                    )
                except Exception:
                    pass

                # 2. Assign an available delivery partner
                await self._assign_partner(order_id, db)
        except Exception:
            logger.exception("internal_fulfillment_assignment_failed", order_id=str(order_id))

    async def _assign_partner(self, order_id: UUID, db: AsyncSession, exclude_partner_id: Optional[str] = None):
        order = await db.get(MedicineOrder, order_id)
        if not order or order.status in (OrderStatus.CANCELLED, OrderStatus.DELIVERED):
            return

        stmt = select(DeliveryPartner).where(
            DeliveryPartner.status == DeliveryPartnerStatus.ACTIVE,
            DeliveryPartner.current_workload < DeliveryPartner.max_concurrent_deliveries,
        ).order_by(DeliveryPartner.current_workload.asc())
        partners = [
            p for p in (await db.execute(stmt)).scalars().all()
            if not exclude_partner_id or str(p.id) != str(exclude_partner_id)
        ]

        if not partners:
            # Fallback to verified/online-capable partners if no ACTIVE partner in dev
            fallback_stmt = select(DeliveryPartner).where(
                DeliveryPartner.status.in_([DeliveryPartnerStatus.ACTIVE, DeliveryPartnerStatus.VERIFIED, DeliveryPartnerStatus.PENDING]),
                DeliveryPartner.current_workload < DeliveryPartner.max_concurrent_deliveries,
            ).order_by(DeliveryPartner.current_workload.asc())
            partners = [
                p for p in (await db.execute(fallback_stmt)).scalars().all()
                if not exclude_partner_id or str(p.id) != str(exclude_partner_id)
            ]

        if partners:
            target_lat, target_lng = 13.0827, 80.2707
            if order.pharmacy_id:
                try:
                    ph = await db.get(Pharmacy, UUID(str(order.pharmacy_id)))
                    if ph and ph.lat is not None and ph.lng is not None:
                        target_lat, target_lng = ph.lat, ph.lng
                except (ValueError, TypeError):
                    pass

            def _partner_rank(p: DeliveryPartner):
                if p.current_lat is not None and p.current_lng is not None:
                    dist_sq = (p.current_lat - target_lat) ** 2 + (p.current_lng - target_lng) ** 2
                    return (p.current_workload, 0, dist_sq)
                return (p.current_workload, 1, 999999.0)

            partners.sort(key=_partner_rank)
            partner = partners[0]
            order.delivery_partner_id = str(partner.id)
            order.delivery_partner_name = partner.full_name
            order.delivery_partner_phone = partner.phone
            order.status = OrderStatus.DELIVERY_ASSIGNED

            db.add(
                DeliveryEvent(
                    order_id=order.id,
                    event_type="delivery_assigned",
                    description=f"Assigned to delivery partner {partner.full_name}",
                )
            )
            await db.commit()
            try:
                from app.api.v1.ws import ws_manager
                await ws_manager.broadcast_delivery_location(
                    str(order.id),
                    {"status": order.status.value, "partner_name": partner.full_name},
                )
            except Exception:
                pass
        else:
            order.status = OrderStatus.DELIVERY_PARTNER_SEARCHING
            db.add(
                DeliveryEvent(
                    order_id=order.id,
                    event_type="delivery_partner_searching",
                    description="Searching for available delivery partners nearby",
                )
            )
            await db.commit()

    async def reassign_order(self, order_id: UUID, exclude_partner_id: Optional[str] = None):
        """Re-run partner assignment in a fresh DB session after partner rejection."""
        try:
            async with AsyncSessionLocal() as db:
                await self._assign_partner(order_id, db, exclude_partner_id=exclude_partner_id)
        except Exception:
            logger.exception("reassign_order_failed", order_id=str(order_id))

    async def get_order_status(self, provider_ref: str) -> dict:
        return {"status": "processing", "events": []}

    async def cancel_order(self, provider_ref: str) -> bool:
        return True
