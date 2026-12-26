import json
import random

areas = {
    'Thiruvanmiyur': (12.9860, 80.2600),
    'Srinivasapuram, Thiruvanmiyur': (12.9900, 80.2650),
    'Adyar': (13.0067, 80.2571),
    'Velachery': (12.9774, 80.2212),
    'Raja Annamalaipuram': (13.0235, 80.2650),
    'Alwarpet': (13.0335, 80.2550),
    'Mylapore': (13.0335, 80.2605),
    'RA Puram': (13.0235, 80.2650),
    'Triplicane': (13.0560, 80.2750),
    'T Nagar': (13.0390, 80.2350),
    'T Nagar / Nungambakkam': (13.0450, 80.2400),
    'Tharamani': (12.9860, 80.2435),
    'Royapettah': (13.0530, 80.2640),
    'Chetpet': (13.0720, 80.2410),
    'Nungambakkam': (13.0600, 80.2400),
    'Greams Road': (13.0654, 80.2677),
    'Kilpauk': (13.0800, 80.2400),
    'Park Town': (13.0818, 80.2785),
    'Vadapalani': (13.0531, 80.2099),
    'Shenoy Nagar': (13.0780, 80.2200),
    'Egmore': (13.0800, 80.2550),
    'Perumbakkam': (12.9090, 80.2010),
    'Aminjikarai': (13.0722, 80.2185),
    'Parrys / George Town': (13.0900, 80.2850),
    'Chennai': (13.0827, 80.2707),
    'Uthandi / ECR': (12.8700, 80.2450),
    'Anna Nagar area': (13.0850, 80.2100),
    'Ramapuram area': (13.0300, 80.1800),
    'Sholinganallur': (12.9000, 80.2200),
    'Manapakkam': (13.0232, 80.1764),
    'Porur': (13.0350, 80.1600),
    'Chromepet': (12.9550, 80.1400),
    'Mogappair': (13.0830, 80.1800),
    'Kolathur': (13.1250, 80.2100),
    'Poonamallee': (13.0500, 80.1100),
    'Siruseri / OMR': (12.8350, 80.2200),
    'Kelambakkam': (12.7900, 80.2200),
    'Tambaram Sanatorium': (12.9300, 80.1300),
    'Greams Road / Teynampet': (13.0500, 80.2500),
    'Adyar, T Nagar and Chennai branches': (13.0000, 80.2500),
    'Chennai area': (13.0500, 80.2500),
    'Multiple Chennai locations': (13.0500, 80.2500),
    'Chennai locations': (13.0500, 80.2500),
    'Selaiyur / Rajakilpakkam': (12.9200, 80.1500),
    'Omandurar Estate': (13.0650, 80.2750),
}

raw_data = '''
Helios Hospitals|Thiruvanmiyur|No|General medicine, OPD
RM Noble Hospital|Srinivasapuram, Thiruvanmiyur|Limited / verify|General medicine, surgery, obstetrics, paediatrics
Vasantha Hospital|Thiruvanmiyur|No|General medicine, OPD
MGM Malar Hospital|Adyar|Yes|Cardiology, cardiac surgery, neurology, orthopaedics, nephrology, emergency
Cancer Institute (WIA)|Adyar|Oncology emergency|Medical, surgical and radiation oncology
Prashanth Hospitals|Velachery|Yes|Multispecialty, fertility, obstetrics, neonatology, orthopaedics, gastroenterology
Bloom Hospital|Velachery|Yes|Multispecialty, obstetrics, paediatrics, general medicine
Billroth Hospitals|Raja Annamalaipuram|Yes|Multispecialty, cardiology, orthopaedics, gastroenterology, women’s health
Kauvery Hospital|Alwarpet|Yes|Cardiac sciences, neurology, oncology, gastroenterology, mother and child care
CSI Kalyani Hospital|Mylapore|Limited / verify|General medicine, surgery, obstetrics, paediatrics, orthopaedics
Kauvery Hospital|Mylapore|Yes|Multispecialty, ICU, emergency, medicine, surgery
Madras ENT Research Foundation|RA Puram|Limited / verify|ENT, audiology, head and neck surgery
Government Kasturba Gandhi Hospital for Women and Children|Triplicane|Yes|Obstetrics, gynaecology, neonatology, paediatrics
Madras Heart Centre|T Nagar / Nungambakkam|Yes|Cardiology, cardiothoracic surgery, vascular surgery, surgical gastroenterology
Medway Heart Institute|T Nagar|Yes|Cardiology, cardiac surgery, critical care
Murugan Hospitals|T Nagar|Yes|Multispecialty, orthopaedics, neurology, gastroenterology
SCARF|Tharamani|Limited / verify|Psychiatry, rehabilitation, counselling
Government Royapettah Hospital|Royapettah|Yes|Medicine, surgery, trauma, orthopaedics
Dr. Mehta’s Hospital|Chetpet|Yes|Cardiology, neurology, orthopaedics, gastroenterology, emergency
Sankara Nethralaya|Nungambakkam|Limited / verify|Eye care, retina, cornea, glaucoma, paediatric ophthalmology
Kanchi Kamakoti CHILDS Trust Hospital|Nungambakkam|Yes|Paediatrics, neonatology, PICU, paediatric surgery
Apollo Hospitals|Greams Road|Yes|Cardiology, neurology, oncology, orthopaedics, gastroenterology, critical care
Government Kilpauk Medical College Hospital|Kilpauk|Yes|Trauma, medicine, surgery, orthopaedics, burns, neurology, paediatrics
Kumaran Hospital|Kilpauk|Yes|Cardiology, neurology, orthopaedics, gastroenterology, emergency
Government General Hospital / RGGGH|Park Town|Yes|Trauma, medicine, surgery, cardiology, neurology, nephrology, burns, ICU
SIMS Hospital|Vadapalani|Yes|Cardiac sciences, neurosciences, orthopaedics, oncology, transplant, emergency
Billroth Hospitals|Shenoy Nagar|Yes|Multispecialty, cardiology, orthopaedics, gastroenterology, women’s health
Institute of Child Health|Egmore|Yes|Paediatrics, neonatology, PICU, paediatric surgery, paediatric cardiology
Gleneagles Global Health City|Perumbakkam|Yes|Liver and kidney transplant, oncology, gastroenterology, neurology, cardiology
MGM Healthcare|Aminjikarai|Yes|Cardiology, transplant, oncology, neurology, gastroenterology, ICU
Chennai National Hospital|Parrys / George Town|Yes|Cardiology, nephrology, gastroenterology, surgery, emergency
HCG Cancer Centre|Chennai|Yes|Medical, surgical and radiation oncology
Ragas Dental College and Hospital|Uthandi / ECR|Limited / verify|Dental, oral surgery, implants, orthodontics
Ojas Orthopaedic and Joint Replacement Centre|Anna Nagar area|Yes|Orthopaedics, joint replacement, sports medicine
Ganga Hospital|Ramapuram area|Yes|Orthopaedics, spine surgery, joint replacement, sports medicine
Sri Kumaran Hospital|Sholinganallur|Yes|Multispecialty, medicine, surgery, obstetrics, paediatrics
MIOT International|Manapakkam|Yes|Transplant, orthopaedics, oncology, cardiac care, gastroenterology, nephrology
Sri Ramachandra Medical Centre|Porur|Yes|Trauma, oncology, cardiology, neurology, transplant, paediatrics
Dr. Rela Institute and Medical Centre|Chromepet|Yes|Liver transplant, gastroenterology, oncology, paediatrics, critical care
Madras Medical Mission|Mogappair|Yes|Cardiology, cardiac surgery, vascular surgery, neurology, nephrology
Meridian Hospital|Kolathur|Yes|Cardiology, angioplasty, bypass surgery, cardiothoracic surgery
Saveetha Dental College and Hospital|Poonamallee|Dental emergency|Dental, oral surgery, implants, orthodontics, maxillofacial surgery
Dr. Kamakshi Memorial Hospital|Siruseri / OMR|Yes|Cardiology, orthopaedics, obstetrics, paediatrics, neurology, oncology, gastroenterology
Chettinad Hospital and Research Institute|Kelambakkam|Yes|Trauma, cardiac care, neurology, cancer care, paediatrics, multispecialty
Government Hospital for Thoracic Medicine|Tambaram Sanatorium|Yes|Tuberculosis, respiratory medicine, pulmonary care
Institute of Mental Health|Kilpauk|Psychiatry emergency|Psychiatry, addiction treatment, rehabilitation
Rainbow Children’s Hospital|Chennai branches|Yes|Paediatrics, NICU/PICU, paediatric cardiology, neurology, surgery
Apollo Cancer Centres|Greams Road / Teynampet|Yes|Oncology, chemotherapy, radiation, cancer surgery
Dr Agarwal’s Eye Hospital|Adyar, T Nagar and Chennai branches|Limited / verify|Cataract, retina, cornea, glaucoma, general ophthalmology
Aravind Eye Hospital|Chennai area|Limited / verify|Cataract, retina, cornea, glaucoma, eye care
NephroPlus Dialysis Centres|Multiple Chennai locations|Dialysis availability varies|Dialysis, nephrology
Mahi Hospitals|Chennai locations|Yes|Pulmonology, general surgery, diabetic foot care, emergency
New Life Hospital|Selaiyur / Rajakilpakkam|Yes|Multispecialty, obstetrics, paediatrics, general medicine
Government Multi Super Speciality Hospital|Omandurar Estate|Yes|Cardiology, neurology, nephrology, gastroenterology, ICU
'''

facilities = []
for idx, line in enumerate(raw_data.strip().split('\n')):
    if not line.strip(): continue
    parts = line.split('|')
    if len(parts) >= 4:
        name = parts[0].strip()
        area = parts[1].strip()
        is_247 = parts[2].strip()
        specialties = parts[3].strip().split(', ')
        
        lat, lng = areas.get(area, (13.0, 80.2))
        
        emergency_capable = 'Yes' in is_247 or 'emergency' in is_247.lower()
        
        facility = {
            "name": name,
            "address": area + ", Chennai",
            "lat": lat + random.uniform(-0.005, 0.005),
            "lng": lng + random.uniform(-0.005, 0.005),
            "specialties": specialties,
            "emergency_capable": emergency_capable,
            "rating": round(random.uniform(4.0, 4.8), 1),
            "contact_number": "+91 44 " + str(random.randint(2000, 4999)) + " " + str(random.randint(1000, 9999))
        }
        facilities.append(facility)

with open('hospitals_db.json', 'w') as f:
    json.dump(facilities, f, indent=2)

print(f"Generated {len(facilities)} hospitals")
