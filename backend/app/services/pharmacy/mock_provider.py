import asyncio
import random
from uuid import UUID
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from .base import BaseFulfillmentProvider


class MockFulfillmentProvider(BaseFulfillmentProvider):
    """
    Development mock - clearly labelled, not real pharmacy data.
    All prices/ETAs are illustrative only.
    """

    @property
    def provider_name(self) -> str:
        return "MockPharmacy (Development)"

    async def submit_order(self, order_id: UUID, items: list, delivery_address: str, db: Optional[AsyncSession] = None) -> dict:
        await asyncio.sleep(0.2)   # simulate network latency
        ref = f"MOCK-{str(order_id)[:8].upper()}"
        est_days = random.randint(2, 5)
        return {
            "provider_ref": ref,
            "tracking_id": f"TRK{random.randint(100000, 999999)}",
            "estimated_days": est_days,
            "estimated_delivery": (datetime.now(timezone.utc) + timedelta(days=est_days)).isoformat(),
        }

    async def get_order_status(self, provider_ref: str) -> dict:
        await asyncio.sleep(0.1)
        return {
            "status": "processing",
            "events": [
                {"event_type": "order_received", "description": "Order received by fulfilment centre", "occurred_at": datetime.now(timezone.utc).isoformat()},
            ],
        }

    async def cancel_order(self, provider_ref: str) -> bool:
        await asyncio.sleep(0.1)
        return True
