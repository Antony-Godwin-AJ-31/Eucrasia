import json
from typing import Dict, Any

class MockAIService:
    def process_intake(self, intake_data: Dict[str, Any], symptoms: list[str]) -> Dict[str, Any]:
        """
        Mock AI service for processing patient intake and generating structured output.
        """
        response: Dict[str, Any] = {
            "urgency": "NORMAL",
            "safety_flags": [],
            "follow_up_questions": [],
            "summary": "Patient intake processed."
        }
        
        # Check for vague symptoms
        vague_symptoms = ["pain", "hurt", "bad"]
        for sym in symptoms:
            if sym.lower() in vague_symptoms:
                response["follow_up_questions"].append(f"Can you describe the {sym} in more detail?")
                
        # Simulate trigger words
        emergency_triggers = ["chest pain", "heart attack", "stroke"]
        crisis_triggers = ["suicide", "harm", "hopeless"]
        
        all_text = " ".join([str(v).lower() for v in intake_data.values()]) + " " + " ".join([s.lower() for s in symptoms])
        
        for kw in emergency_triggers:
            if kw in all_text:
                response["urgency"] = "EMERGENCY"
                
        for kw in crisis_triggers:
            if kw in all_text:
                response["safety_flags"].append("self-harm risk detected")
                
        return response
