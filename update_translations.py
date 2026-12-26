import json
import os

en_file = 'd:/Eucrasia/frontend/messages/en.json'
ta_file = 'd:/Eucrasia/frontend/messages/ta.json'

en_updates = {
  "events_timeline": "Event Timeline",
  "caregiver_portal": "Caregiver Portal",
  "emergency_contacts": "Emergency Contacts",
  "baseline": "Personal Baseline",
  "check_in_schedule": "Check-in Schedule",
  "inactivity_timer": "Inactivity Timer",
  "fall_detection": "Fall Detection",
  "severity_info": "Info",
  "severity_warning": "Warning",
  "severity_high": "High",
  "severity_critical": "Critical",
  "status_active": "Active",
  "status_resolved": "Resolved",
  "status_escalating": "Escalating",
  "status_suppressed": "Suppressed",
  "context_resting": "Resting",
  "context_exercise": "Exercise",
  "context_sleeping": "Sleeping",
  "context_unknown": "Unknown",
  "geo_off": "Off",
  "geo_emergency_only": "Emergency Only",
  "geo_always_on": "Always On",
  "im_ok": "I'M OK",
  "need_help": "I NEED HELP",
  "fall_detected_msg": "Fall detected. Are you OK?",
  "inactivity_detected_msg": "No movement has been detected for the configured period. Are you OK?",
  "check_in_msg": "Please confirm that you're OK.",
  "acknowledge": "Acknowledge",
  "call_user": "Call User",
  "view_location": "View Location",
  "call_emergency": "Call Emergency Services"
}

ta_updates = {
  "events_timeline": "நிகழ்வு காலவரிசை",
  "caregiver_portal": "பராமரிப்பாளர் தளம்",
  "emergency_contacts": "அவசர தொடர்புகள்",
  "baseline": "தனிப்பட்ட அடிப்படை",
  "check_in_schedule": "உள்நுழைவு அட்டவணை",
  "inactivity_timer": "செயலற்ற நேர அளவி",
  "fall_detection": "வீழ்ச்சி கண்டறிதல்",
  "severity_info": "தகவல்",
  "severity_warning": "எச்சரிக்கை",
  "severity_high": "உயர்",
  "severity_critical": "அவசரம்",
  "status_active": "செயலில்",
  "status_resolved": "தீர்க்கப்பட்டது",
  "status_escalating": "தீவிரம் அடைகிறது",
  "status_suppressed": "அடக்கப்பட்ட",
  "context_resting": "ஓய்வில்",
  "context_exercise": "உடற்பயிற்சி",
  "context_sleeping": "தூக்கத்தில்",
  "context_unknown": "தெரியாத",
  "geo_off": "முடக்கு",
  "geo_emergency_only": "அவசரத்திற்கு மட்டும்",
  "geo_always_on": "எப்பொழுதும் இயக்கத்தில்",
  "im_ok": "நான் நலமாக இருக்கிறேன்",
  "need_help": "எனக்கு உதவி தேவை",
  "fall_detected_msg": "வீழ்ச்சி கண்டறியப்பட்டது. நீங்கள் நலமாக உள்ளீர்களா?",
  "inactivity_detected_msg": "குறிப்பிட்ட காலத்திற்கு எந்த அசைவும் கண்டறியப்படவில்லை. நீங்கள் நலமாக உள்ளீர்களா?",
  "check_in_msg": "நீங்கள் நலமாக உள்ளீர்கள் என்பதை உறுதிப்படுத்தவும்.",
  "acknowledge": "ஒப்புக்கொள்",
  "call_user": "பயனரை அழை",
  "view_location": "இருப்பிடத்தைக் காண்",
  "call_emergency": "அவசர சேவைகளை அழை"
}

def update_file(filename, updates):
    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if "rhm" not in data:
        data["rhm"] = {}
        
    data["rhm"].update(updates)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

update_file(en_file, en_updates)
update_file(ta_file, ta_updates)
print("Updated en.json and ta.json")
