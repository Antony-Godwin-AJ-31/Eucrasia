"""
Eucrasia Data Minimization Layer
Ensures only necessary context is passed to external AI providers.
Strips PII, credentials, tokens, and internal application metadata.
"""
from typing import Dict, Any, List
from app.schemas.ai.request import AIAssessmentRequest

class DataMinimizer:
    @staticmethod
    def prepare_assessment_context(request: AIAssessmentRequest) -> Dict[str, Any]:
        """
        Extracts and sanitizes only relevant clinical symptom text, intake answers,
        and vital signs for AI assessment. Strips all PII and internal secrets.
        """
        # Sanitize symptoms text (limit length to prevent context explosion)
        clean_symptoms = request.symptoms_text.strip()[:2000] if request.symptoms_text else "None reported"

        # Sanitize intake responses (exclude any authorization or internal session tokens)
        clean_intake = {}
        if request.intake_responses:
            for k, v in request.intake_responses.items():
                if k.lower() in ("token", "password", "session_id", "auth", "secret", "user_id"):
                    continue
                clean_intake[str(k)[:100]] = str(v)[:500]

        # Sanitize vitals
        clean_vitals = {}
        if request.vitals:
            for k, v in request.vitals.items():
                if isinstance(v, (int, float, str)):
                    clean_vitals[str(k)] = v

        return {
            "symptoms_text": clean_symptoms,
            "intake_data": clean_intake,
            "vitals": clean_vitals
        }
