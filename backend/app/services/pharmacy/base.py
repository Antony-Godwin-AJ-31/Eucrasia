from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession


class BaseFulfillmentProvider(ABC):
    """
    Abstract base class for pharmacy/fulfillment providers.
    Swap MockFulfillmentProvider for a real adapter (e.g. MedilineProvider, 
    ApolloPharmacyProvider) without touching any business logic.
    """

    @abstractmethod
    async def submit_order(
        self,
        order_id: UUID,
        items: List[dict],
        delivery_address: str,
        db: Optional[AsyncSession] = None,
    ) -> dict:
        """
        Submit an order to the provider.
        Returns: {"provider_ref": str, "tracking_id": Optional[str], "estimated_days": int}
        """
        ...

    @abstractmethod
    async def get_order_status(self, provider_ref: str) -> dict:
        """
        Poll fulfillment status.
        Returns: {"status": OrderStatus-compatible str, "events": List[dict]}
        """
        ...

    @abstractmethod
    async def cancel_order(self, provider_ref: str) -> bool:
        """Cancel an order. Returns True if successful."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str: ...
