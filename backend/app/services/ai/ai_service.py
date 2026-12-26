from typing import Dict, Any, List
from app.services.ai.factory import get_ai_provider
from app.schemas.ai.request import AIAssessmentRequest
from app.schemas.ai.response import AIAssessmentResponse
from app.core.exceptions import AIServiceError

class AIService:
    def __init__(self, provider_override: str = None):
        self.provider = get_ai_provider(provider_override)

    async def process_assessment(self, request: AIAssessmentRequest) -> AIAssessmentResponse:
        try:
            return await self.provider.assess(request)
        except Exception as e:
            raise AIServiceError(f"Failed to process AI assessment: {str(e)}")

    async def process_intake_async(self, intake_data: Dict[str, Any], symptoms: List[str], previous_follow_ups: Dict[str, str] = None) -> Dict[str, Any]:
        """
        Async intake processing through the AI Orchestration layer.
        Returns a dict compatible with Eucrasia's safety engine and frontend.
        """
        symptoms_text = ", ".join(symptoms) if symptoms else "General consultation"
        request = AIAssessmentRequest(
            symptoms_text=symptoms_text,
            intake_responses=intake_data,
            # We can smuggle previous_follow_ups inside intake_responses or create a new field in AIAssessmentRequest
        )
        if previous_follow_ups:
            if not request.intake_responses:
                request.intake_responses = {}
            request.intake_responses["previous_follow_ups"] = previous_follow_ups
            
        response: AIAssessmentResponse = await self.process_assessment(request)

        # Convert structured AIAssessmentResponse into dictionary for safety processing
        return {
            "urgency": response.urgency.value.upper(),
            "safety_flags": [f.indicator for f in response.safety_flags],
            "follow_up_questions": [q.question_text for q in response.follow_up_questions],
            "summary": response.summary,
            "key_findings": response.key_findings,
            "possible_concerns": response.possible_concerns,
            "recommended_next_action": response.recommended_next_action,
            "home_remedies": response.home_remedies,
            "otc_medications": getattr(response, "otc_medications", []),
            "escalate_to_practitioner": response.escalate_to_practitioner,
            "confidence_score": response.confidence_score,
            "provider": response.provider
        }
