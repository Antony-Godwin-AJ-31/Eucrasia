from enum import Enum
from pydantic import BaseModel
from datetime import datetime

class UrgencyLevel(str, Enum):
    ROUTINE = 'routine'
    SOON = 'soon'
    URGENT = 'urgent'
    EMERGENCY = 'emergency'

class SafetyFlag(BaseModel):
    flag_type: str
    severity: str
    indicator: str

class FollowUpQuestion(BaseModel):
    question_id: str
    question_text: str
    question_text_ta: str
    category: str

class AIAssessmentResponse(BaseModel):
    assessment_id: str
    summary: str
    key_findings: list[str]
    missing_information: list[str]
    possible_concerns: list[str]
    urgency: UrgencyLevel
    safety_flags: list[SafetyFlag]
    follow_up_questions: list[FollowUpQuestion]
    recommended_next_action: str
    home_remedies: list[str] = []
    otc_medications: list[str] = []
    escalate_to_practitioner: bool
    generated_at: datetime
    provider: str
    confidence_score: float
