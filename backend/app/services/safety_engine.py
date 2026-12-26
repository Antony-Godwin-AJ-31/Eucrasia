from app.models.safety_event import SafetyState
from typing import Dict, Any, List

def analyze_safety(patient_input: str, symptoms: List[str], ai_flags: List[str], ai_urgency: str) -> SafetyState:
    text = patient_input.lower()
    symptoms_joined = " ".join([s.lower() for s in symptoms])
    
    emergency_keywords = ["chest pain", "heart attack", "stroke"]
    crisis_keywords = ["suicide", "harm", "hopeless"]
    
    for kw in crisis_keywords:
        if kw in text or kw in symptoms_joined:
            return SafetyState.CRISIS
            
    for flag in ai_flags:
        if "suicide" in flag.lower() or "self-harm" in flag.lower() or "harm" in flag.lower():
            return SafetyState.CRISIS
            
    for kw in emergency_keywords:
        if kw in text or kw in symptoms_joined:
            return SafetyState.EMERGENCY
            
    if ai_urgency.upper() == "EMERGENCY":
        return SafetyState.EMERGENCY
        
    return SafetyState.NORMAL
