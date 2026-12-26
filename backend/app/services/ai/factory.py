from app.core.config import get_settings
from app.core.exceptions import AIServiceError
from app.services.ai.base import AIProvider
from app.services.ai.orchestrator import AIOrchestrator
from app.services.ai.providers.groq_provider import GroqAIProvider
from app.services.ai.providers.openrouter_provider import OpenRouterAIProvider
from app.services.ai.providers.cerebras_provider import CerebrasAIProvider
from app.services.ai.providers.huggingface_provider import HuggingFaceAIProvider
from app.services.ai.mock_provider import MockAIProvider

def get_ai_provider(provider_override: str = None) -> AIProvider:
    settings = get_settings()
    provider_name = (provider_override or settings.AI_PROVIDER).lower().strip()

    if provider_name == 'orchestrator':
        return AIOrchestrator()
    elif provider_name == 'groq':
        return GroqAIProvider()
    elif provider_name == 'openrouter':
        return OpenRouterAIProvider()
    elif provider_name == 'cerebras':
        return CerebrasAIProvider()
    elif provider_name == 'huggingface':
        return HuggingFaceAIProvider()
    elif provider_name == 'mock':
        return MockAIProvider()

    # Fallback to orchestrator if unknown name specified
    return AIOrchestrator()
