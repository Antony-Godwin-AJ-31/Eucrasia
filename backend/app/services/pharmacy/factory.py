import os
from .base import BaseFulfillmentProvider
from .internal_provider import InternalFulfillmentProvider


def get_fulfillment_provider() -> BaseFulfillmentProvider:
    # Always use the internal provider to route to our DB delivery partners
    return InternalFulfillmentProvider()
