"""
Virtual Consultation Service
Handles AI specialty recommendation and practitioner matching.
"""
import json
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.practitioner import Practitioner

# Keyword → specialty mapping for AI recommendation
SPECIALTY_KEYWORD_MAP = {
    'Cardiologist': ['chest pain', 'heart', 'cardiac', 'palpitation', 'arrhythmia', 'hypertension', 'blood pressure', 'angina', 'myocardial'],
    'Pulmonologist': ['breathing', 'lung', 'respiratory', 'asthma', 'copd', 'shortness of breath', 'cough', 'pneumonia', 'bronchitis', 'pulmonary'],
    'Neurologist': ['headache', 'migraine', 'seizure', 'stroke', 'neurological', 'brain', 'nerve', 'numbness', 'tremor', 'dizziness', 'vertigo'],
    'Gastroenterologist': ['stomach', 'digestive', 'nausea', 'vomiting', 'diarrhea', 'constipation', 'abdominal pain', 'bowel', 'intestine', 'liver', 'gastrointestinal'],
    'Endocrinologist': ['diabetes', 'thyroid', 'hormone', 'metabolism', 'blood sugar', 'insulin', 'adrenal'],
    'Nephrologist': ['kidney', 'renal', 'urinary', 'proteinuria', 'creatinine'],
    'Dermatologist': ['skin', 'rash', 'eczema', 'acne', 'dermatitis', 'psoriasis', 'itching', 'hair loss'],
    'Orthopedic Specialist': ['bone', 'joint', 'fracture', 'back pain', 'knee', 'hip', 'shoulder pain', 'spine', 'arthritis'],
    'Physiotherapist': ['mobility', 'rehabilitation', 'muscle', 'physiotherapy', 'sprain', 'strain', 'sports injury', 'physical therapy'],
    'ENT Specialist': ['ear', 'nose', 'throat', 'sinusitis', 'tonsil', 'hearing loss', 'ear pain', 'nasal', 'sore throat'],
    'Gynecologist': ['women', 'menstrual', 'pregnancy', 'ovary', 'uterus', 'gynecological', 'pelvic pain'],
    'Pediatrician': ['child', 'infant', 'pediatric', 'baby', 'growth', 'vaccination'],
    'Ophthalmologist': ['eye', 'vision', 'blurred vision', 'ocular', 'glaucoma', 'cataract'],
    'Urologist': ['urinary tract', 'prostate', 'bladder', 'uti', 'incontinence'],
    'Rheumatologist': ['autoimmune', 'lupus', 'rheumatoid', 'inflammation', 'joint pain', 'fibromyalgia'],
    'Oncologist': ['cancer', 'tumor', 'malignancy', 'chemotherapy', 'radiation'],
    'Psychiatrist': ['suicidal', 'severe depression', 'psychosis', 'schizophrenia', 'bipolar', 'psychiatric medication', 'hallucination'],
    'Psychologist': ['anxiety', 'depression', 'mental health', 'stress', 'trauma', 'ptsd', 'phobia', 'ocd'],
    'Therapist': ['emotional support', 'counselling', 'therapy', 'relationship issues', 'grief', 'burnout'],
    'Counsellor': ['support', 'guidance', 'life stress', 'family issues', 'work stress'],
}

def recommend_specialty_from_ai(ai_assessment_json: Optional[str]) -> Optional[str]:
    """Parse AI assessment JSON and recommend the most relevant specialty."""
    if not ai_assessment_json:
        return 'General Practitioner'
    
    try:
        data = json.loads(ai_assessment_json)
    except (json.JSONDecodeError, TypeError):
        return 'General Practitioner'
    
    # Combine all textual signals
    text_signals = []
    text_signals.append(str(data.get('summary', '')))
    for concern in data.get('possible_concerns', []):
        text_signals.append(str(concern))
    for finding in data.get('key_findings', []):
        text_signals.append(str(finding))
    
    combined = ' '.join(text_signals).lower()
    
    # Score each specialty
    scores = {}
    for specialty, keywords in SPECIALTY_KEYWORD_MAP.items():
        score = sum(1 for kw in keywords if kw in combined)
        if score > 0:
            scores[specialty] = score
    
    if not scores:
        return 'General Practitioner'
    
    return max(scores, key=scores.get)


async def get_eligible_practitioners(
    db: AsyncSession,
    specialty: str
) -> List[Practitioner]:
    """Get practitioners eligible for a given specialty request."""
    # Match by specialty field (case-insensitive substring match)
    result = await db.execute(
        select(Practitioner).where(
            Practitioner.is_active == True,
            Practitioner.is_available_for_virtual == True,
        )
    )
    all_practitioners = result.scalars().all()
    
    # Filter by specialty match
    specialty_lower = specialty.lower()
    matched = [
        p for p in all_practitioners
        if p.specialty and (
            specialty_lower in p.specialty.lower() or
            p.specialty.lower() in specialty_lower or
            # General practitioners can see all requests if no specialty match found
            'general' in p.specialty.lower()
        )
    ]
    
    # If no specific match, allow general practitioners
    if not matched:
        matched = [
            p for p in all_practitioners
            if p.specialty and 'general' in p.specialty.lower()
        ]
    
    return matched
