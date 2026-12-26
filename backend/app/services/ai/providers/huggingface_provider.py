"""
Hugging Face AI Provider Adapter (Provider 4)
Serverless Inference API provider adapter.
"""
from app.services.ai.providers.base_provider import BaseHTTPProvider
from app.core.config import get_settings

class HuggingFaceAIProvider(BaseHTTPProvider):
    def __init__(self):
        settings = get_settings()
        super().__init__(
            name="HuggingFace",
            api_key=settings.AI_PROVIDER_4_API_KEY,
            base_url=settings.AI_PROVIDER_4_BASE_URL,
            model=settings.AI_PROVIDER_4_MODEL,
            timeout=settings.AI_TIMEOUT_SECONDS
        )
