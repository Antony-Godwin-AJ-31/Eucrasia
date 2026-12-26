import json
import httpx
from typing import List, Dict
import structlog

logger = structlog.get_logger()

async def ai_verify_hospital_names(names: List[str]) -> Dict[str, str]:
    if not names:
        return {}
    url = 'https://openrouter.ai/api/v1/chat/completions'
    from app.core.config import get_settings
    settings = get_settings()
    headers = {
        'Authorization': f'Bearer {settings.AI_PROVIDER_2_API_KEY}',
        'Content-Type': 'application/json'
    }
    prompt = f'''Here is a list of hospital names from OpenStreetMap:
{json.dumps(names)}

Some names might be outdated due to acquisitions or rebranding (e.g. Fortis Malar is now MGM Healthcare Adyar). 
Return a valid JSON dictionary mapping the EXACT old name given in the list to its CURRENT real-world name. 
If a name is correct, map it to itself.
Example output format:
{{"Fortis Malar Hospital": "MGM Healthcare Malar - Adyar"}}
ONLY return the JSON object, absolutely no other text.'''
    
    payload = {
        'model': 'meta-llama/llama-3.3-70b-instruct',
        'messages': [{'role': 'user', 'content': prompt}],
        'response_format': {'type': 'json_object'}
    }
    
    try:
        async with httpx.AsyncClient(verify=False) as client:
            resp = await client.post(url, headers=headers, json=payload, timeout=12.0)
            result_text = resp.json()['choices'][0]['message']['content']
            return json.loads(result_text)
    except Exception as e:
        logger.error(f"AI Verification failed: {e}")
        return {name: name for name in names}


from app.schemas.discovery import HealthcareFacility

async def ai_generate_hospitals(lat: float, lng: float, radius: float) -> List[HealthcareFacility]:
    url = 'https://openrouter.ai/api/v1/chat/completions'
    from app.core.config import get_settings
    settings = get_settings()
    headers = {
        'Authorization': f'Bearer {settings.AI_PROVIDER_2_API_KEY}',
        'Content-Type': 'application/json'
    }
    prompt = f'''You are a real-time geographic data API. Find all actual hospitals within {radius}km of coordinates ({lat}, {lng}) in India.
Return a valid JSON object with a single key "facilities" containing a list of objects.
Each object must have:
- "name": String (CURRENT accurate name, e.g. MGM Healthcare instead of Fortis Malar)
- "address": String (approximate address)
- "distance_km": Float (approximate distance from coordinates)
- "specialties": List of strings (e.g. ["Cardiology", "Emergency"])
- "emergency_capable": Boolean
- "rating": Float (approximate rating out of 5.0)
- "contact_number": String
- "lat": Float (approximate latitude)
- "lng": Float (approximate longitude)

Include at least 15 major hospitals in this area. ONLY return JSON without any markdown block.'''
    
    payload = {
        'model': 'meta-llama/llama-3.3-70b-instruct',
        'messages': [{'role': 'user', 'content': prompt}],
        'response_format': {'type': 'json_object'}
    }
    
    try:
        async with httpx.AsyncClient(verify=False) as client:
            resp = await client.post(url, headers=headers, json=payload, timeout=20.0)
            data = json.loads(resp.json()['choices'][0]['message']['content'])
            facilities = []
            for i, h in enumerate(data.get('facilities', [])):
                facilities.append(HealthcareFacility(
                    id=f"ai-{i}-{abs(hash(h.get('name')))}",
                    name=h.get('name'),
                    address=h.get('address'),
                    distance_km=h.get('distance_km'),
                    specialties=h.get('specialties', []),
                    emergency_capable=h.get('emergency_capable', True),
                    rating=h.get('rating', 4.0),
                    contact_number=h.get('contact_number', ''),
                    lat=h.get('lat', lat),
                    lng=h.get('lng', lng)
                ))
            return facilities
    except Exception as e:
        logger.error(f"AI Generation failed: {e}")
        return []
