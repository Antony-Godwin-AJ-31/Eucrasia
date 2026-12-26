from functools import lru_cache
from typing import Literal, List
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = 'Eucrasia'
    APP_VERSION: str = '0.1.0'
    ENVIRONMENT: Literal['development', 'staging', 'production'] = 'development'
    DATABASE_URL: str
    SECRET_KEY: str
    JWT_ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    SESSION_TOKEN_EXPIRE_DAYS: int = 30
    SESSION_SECRET: str
    CORS_ORIGINS: list[str] = []

    # AI Configuration
    AI_PROVIDER: str = 'orchestrator'  # 'orchestrator', 'groq', 'openrouter', 'cerebras', 'huggingface', 'mock'
    AI_FALLBACK_ORDER: list[str] = ["groq", "openrouter", "cerebras", "huggingface", "mock"]
    AI_TIMEOUT_SECONDS: float = 12.0
    AI_MAX_RETRIES_PER_PROVIDER: int = 1

    # Provider 1: Groq
    AI_PROVIDER_1_NAME: str = "Groq"
    AI_PROVIDER_1_API_KEY: str = ""
    AI_PROVIDER_1_BASE_URL: str = "https://api.groq.com/openai/v1"
    AI_PROVIDER_1_MODEL: str = "groq/compound-mini"

    # Provider 2: OpenRouter
    AI_PROVIDER_2_NAME: str = "OpenRouter"
    AI_PROVIDER_2_API_KEY: str = ""
    AI_PROVIDER_2_BASE_URL: str = "https://openrouter.ai/api/v1"
    AI_PROVIDER_2_MODEL: str = "meta-llama/llama-3.3-70b-instruct"

    # Provider 3: Cerebras
    AI_PROVIDER_3_NAME: str = "Cerebras"
    AI_PROVIDER_3_API_KEY: str = ""
    AI_PROVIDER_3_BASE_URL: str = "https://api.cerebras.ai/v1"
    AI_PROVIDER_3_MODEL: str = "gemma-4-31b"

    # Provider 4: Hugging Face
    AI_PROVIDER_4_NAME: str = "HuggingFace"
    AI_PROVIDER_4_API_KEY: str = ""
    AI_PROVIDER_4_BASE_URL: str = "https://router.huggingface.co/hf-inference/v1"
    AI_PROVIDER_4_MODEL: str = "Qwen/Qwen2.5-Coder-32B-Instruct"

    SMTP_HOST: str = 'smtp.gmail.com'
    SMTP_SERVER: str = ''
    SMTP_PORT: int = 587
    SMTP_USER: str = ''
    SMTP_PASSWORD: str = ''
    SMTP_FROM_EMAIL: str = ''

    GOOGLE_CLIENT_ID: str = '31173830173-132grs0vti3ma7oqer968pakn3n55mt3.apps.googleusercontent.com'
    GOOGLE_CLIENT_SECRET: str = ''

    # Optional RHM alert delivery. Configure only after provider approval/recipient opt-in.
    RHM_TWILIO_ACCOUNT_SID: str = ''
    RHM_TWILIO_AUTH_TOKEN: str = ''
    RHM_TWILIO_WHATSAPP_FROM: str = ''
    RHM_TWILIO_VOICE_FROM: str = ''
    RHM_EMERGENCY_SERVICES_PHONE: str = ''
    RHM_PUBLIC_BASE_URL: str = ''

    LOG_LEVEL: str = 'INFO'
    
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

@lru_cache
def get_settings() -> Settings:
    return Settings()
