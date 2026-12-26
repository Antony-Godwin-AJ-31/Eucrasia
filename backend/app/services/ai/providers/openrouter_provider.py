"""
OpenRouter AI Provider Adapter (Provider 2)
Unified API router for open models (Llama 3.3, Gemini Flash, etc.).
"""
from app.services.ai.providers.base_provider import BaseHTTPProvider
from app.core.config import get_settings

class OpenRouterAIProvider(BaseHTTPProvider):
    def __init__(self):
        settings = get_settings()
        super().__init__(
            name="OpenRouter",
            api_key=settings.AI_PROVIDER_2_API_KEY,
            base_url=settings.AI_PROVIDER_2_BASE_URL,
            model=settings.AI_PROVIDER_2_MODEL,
            timeout=settings.AI_TIMEOUT_SECONDS
        )
