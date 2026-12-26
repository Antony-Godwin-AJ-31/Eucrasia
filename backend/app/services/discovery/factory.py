import os
from .base import BaseDiscoveryProvider
from .live_provider import LiveDiscoveryProvider
from .mock_provider import MockDiscoveryProvider

def get_discovery_provider() -> BaseDiscoveryProvider:
    provider = os.getenv("DISCOVERY_PROVIDER", "live")
    if provider == "mock":
        return MockDiscoveryProvider()
    return LiveDiscoveryProvider()

