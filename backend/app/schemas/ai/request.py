from pydantic import BaseModel
from typing import Optional, Dict, Any

class AIAssessmentRequest(BaseModel):
    symptoms_text: str
    intake_responses: Optional[Dict[str, Any]] = None
    vitals: Optional[Dict[str, Any]] = None
    locale: str = "en"
