import pytest
from app.schemas.ai.request import AIAssessmentRequest
from app.schemas.ai.response import AIAssessmentResponse, UrgencyLevel
from app.services.ai.providers.groq_provider import GroqAIProvider
from app.services.ai.providers.openrouter_provider import OpenRouterAIProvider
from app.services.ai.providers.cerebras_provider import CerebrasAIProvider
from app.services.ai.providers.huggingface_provider import HuggingFaceAIProvider
from app.services.ai.mock_provider import MockAIProvider
from app.services.ai.orchestrator import AIOrchestrator
from app.services.ai.data_minimizer import DataMinimizer
from app.services.safety_engine import analyze_safety

@pytest.mark.asyncio
async def test_groq_provider_assessment():
    """Test Provider 1 (Groq) integration using live credentials."""
    provider = GroqAIProvider()
    assert provider.provider_name == "Groq"
    assert provider.is_configured is True

    req = AIAssessmentRequest(
        symptoms_text="Patient reporting severe headache and sensitivity to light for 2 days.",
        intake_responses={"severity": "7/10", "onset": "gradual"}
    )
    res = await provider.assess(req)
    assert isinstance(res, AIAssessmentResponse)
    assert res.summary is not None
    assert "Groq" in res.provider

@pytest.mark.asyncio
async def test_openrouter_provider_assessment():
    """Test Provider 2 (OpenRouter) integration using live credentials."""
    provider = OpenRouterAIProvider()
    assert provider.provider_name == "OpenRouter"
    assert provider.is_configured is True

    req = AIAssessmentRequest(
        symptoms_text="Dry cough and mild fever of 100.2F",
        intake_responses={"duration": "3 days"}
    )
    res = await provider.assess(req)
    assert isinstance(res, AIAssessmentResponse)
    assert res.summary is not None
    assert "OpenRouter" in res.provider

@pytest.mark.asyncio
async def test_orchestrator_failover_and_routing():
    """Test AI Orchestrator automatic multi-provider routing and failover."""
    orchestrator = AIOrchestrator()
    req = AIAssessmentRequest(
        symptoms_text="Chest pain radiating to left arm",
        intake_responses={"reason": "chest tightness"}
    )
    res = await orchestrator.assess(req)
    assert isinstance(res, AIAssessmentResponse)
    assert res.provider is not None

@pytest.mark.asyncio
async def test_data_minimization_layer():
    """Verify data minimizer strips PII, tokens, and unnecessary context."""
    req = AIAssessmentRequest(
        symptoms_text="  Shortness of breath  ",
        intake_responses={
            "token": "secret_token_123",
            "password": "my_password",
            "user_id": "usr_999",
            "valid_key": "asthma history"
        }
    )
    sanitized = DataMinimizer.prepare_assessment_context(req)
    assert "token" not in sanitized["intake_data"]
    assert "password" not in sanitized["intake_data"]
    assert "user_id" not in sanitized["intake_data"]
    assert sanitized["intake_data"].get("valid_key") == "asthma history"
    assert sanitized["symptoms_text"] == "Shortness of breath"

@pytest.mark.asyncio
async def test_ai_output_safety_engine_override():
    """
    CRITICAL RULE 10: Verify AI output NEVER directly controls safety behavior.
    Deterministic Safety Engine must remain authoritative.
    """
    # Case 1: AI says routine, but patient input contains 'chest pain' -> Safety Engine MUST force EMERGENCY
    ai_urgency = "ROUTINE"
    ai_flags = []
    patient_input = "I am experiencing severe chest pain"
    symptoms = ["chest pain"]

    state = analyze_safety(patient_input, symptoms, ai_flags, ai_urgency)
    assert state == "EMERGENCY", "Safety Engine must override AI if emergency keywords present"

    # Case 2: AI says routine, but patient input contains crisis keywords -> Safety Engine MUST force CRISIS
    patient_input_crisis = "Feeling completely hopeless"
    symptoms_crisis = ["hopeless"]
    state_crisis = analyze_safety(patient_input_crisis, symptoms_crisis, ai_flags, ai_urgency)
    assert state_crisis == "CRISIS", "Safety Engine must override AI for suicide/self-harm risk"
