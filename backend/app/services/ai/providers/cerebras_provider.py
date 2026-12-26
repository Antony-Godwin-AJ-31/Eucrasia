"""
Cerebras AI Provider Adapter (Provider 3)
Ultra-fast wafer-scale engine inference API.
"""
from app.services.ai.providers.base_provider import BaseHTTPProvider
from app.core.config import get_settings

class CerebrasAIProvider(BaseHTTPProvider):
    def __init__(self):
        settings = get_settings()
        super().__init__(
            name="Cerebras",
            api_key=settings.AI_PROVIDER_3_API_KEY,
            base_url=settings.AI_PROVIDER_3_BASE_URL,
            model=settings.AI_PROVIDER_3_MODEL,
            timeout=settings.AI_TIMEOUT_SECONDS
        )
