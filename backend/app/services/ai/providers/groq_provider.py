"""
Groq AI Provider Adapter (Provider 1)
High-performance inference engine using Groq LPU API.
"""
from app.services.ai.providers.base_provider import BaseHTTPProvider
from app.core.config import get_settings

class GroqAIProvider(BaseHTTPProvider):
    def __init__(self):
        settings = get_settings()
        super().__init__(
            name="Groq",
            api_key=settings.AI_PROVIDER_1_API_KEY,
            base_url=settings.AI_PROVIDER_1_BASE_URL,
            model=settings.AI_PROVIDER_1_MODEL,
            timeout=settings.AI_TIMEOUT_SECONDS
        )
