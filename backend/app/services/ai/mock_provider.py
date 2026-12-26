import asyncio
import random
from uuid import uuid4
from datetime import datetime, timezone
from app.services.ai.base import AIProvider
from app.schemas.ai.request import AIAssessmentRequest
from app.schemas.ai.response import (
    AIAssessmentResponse, UrgencyLevel, SafetyFlag, FollowUpQuestion
)

class MockAIProvider(AIProvider):
    async def assess(self, request: AIAssessmentRequest) -> AIAssessmentResponse:
        symptoms = request.symptoms_text.lower()

        
        if "chest pain" in symptoms or "heart" in symptoms:
            return self._generate_chest_pain_response()
        elif "fever" in symptoms or "cough" in symptoms:
            return self._generate_infection_response()
        else:
            return self._generate_general_response()

    async def health_check(self) -> bool:
        return True

    @property
    def provider_name(self) -> str:
        return "mock"
        
    def _generate_chest_pain_response(self):
        return AIAssessmentResponse(
            assessment_id=str(uuid4()),
            summary="Patient reporting chest pain.",
            key_findings=["Chest pain reported"],
            missing_information=["Duration", "Severity", "Radiation"],
            possible_concerns=["Myocardial Infarction", "Angina", "GERD"],
            urgency=UrgencyLevel.EMERGENCY,
            safety_flags=[
                SafetyFlag(flag_type="cardiac_risk", severity="high", indicator="chest pain")
            ],
            follow_up_questions=[
                FollowUpQuestion(
                    question_id="q1",
                    question_text="Does the pain radiate to your arm or jaw?",
                    question_text_ta="வலி உங்கள் கை அல்லது தாடைக்கு பரவுகிறதா?",
                    category="symptom_detail"
                )
            ],
            recommended_next_action="Immediate medical evaluation",
            escalate_to_practitioner=True,
            generated_at=datetime.now(timezone.utc),
            provider=self.provider_name,
            confidence_score=0.95
        )

    def _generate_infection_response(self):
        return AIAssessmentResponse(
            assessment_id=str(uuid4()),
            summary="Patient reporting fever and cough.",
            key_findings=["Fever", "Cough"],
            missing_information=["Duration", "Temperature", "Sputum"],
            possible_concerns=["Upper respiratory infection", "Bronchitis"],
            urgency=UrgencyLevel.SOON,
            safety_flags=[],
            follow_up_questions=[
                FollowUpQuestion(
                    question_id="q1",
                    question_text="How long have you had the fever?",
                    question_text_ta="உங்களுக்கு எவ்வளவு காலமாக காய்ச்சல் உள்ளது?",
                    category="symptom_detail"
                )
            ],
            recommended_next_action="Monitor and rest",
            escalate_to_practitioner=False,
            generated_at=datetime.now(timezone.utc),
            provider=self.provider_name,
            confidence_score=0.85
        )

    def _generate_general_response(self):
        return AIAssessmentResponse(
            assessment_id=str(uuid4()),
            summary="General symptoms reported.",
            key_findings=["Non-specific symptoms"],
            missing_information=["Detailed timeline", "Severity"],
            possible_concerns=["Various"],
            urgency=UrgencyLevel.ROUTINE,
            safety_flags=[],
            follow_up_questions=[
                FollowUpQuestion(
                    question_id="q1",
                    question_text="Can you describe your symptoms in more detail?",
                    question_text_ta="உங்கள் அறிகுறிகளை இன்னும் விரிவாக விவரிக்க முடியுமா?",
                    category="general"
                )
            ],
            recommended_next_action="Routine evaluation",
            escalate_to_practitioner=False,
            generated_at=datetime.now(timezone.utc),
            provider=self.provider_name,
            confidence_score=0.7
        )
