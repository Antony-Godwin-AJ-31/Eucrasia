import pytest
from app.services.ai.ai_service import AIService
from app.schemas.ai.request import AIAssessmentRequest
from app.schemas.ai.response import UrgencyLevel

@pytest.mark.asyncio
async def test_ai_service_mock_provider():
    service = AIService(provider_override="mock")
    request = AIAssessmentRequest(symptoms_text="I have a headache")
    
    response = await service.process_assessment(request)
    
    assert response.assessment_id is not None
    assert response.summary is not None
    assert isinstance(response.urgency, UrgencyLevel)
    assert len(response.key_findings) > 0
    assert len(response.follow_up_questions) > 0
    assert response.provider == "mock"
