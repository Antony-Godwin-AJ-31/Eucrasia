from typing import List, Optional
import math
from app.schemas.discovery import GeoLocation, HealthcareFacility, AmbulanceService
from .base import BaseDiscoveryProvider

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0 # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2.0)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2.0)**2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(R * c, 2)

class MockDiscoveryProvider(BaseDiscoveryProvider):
    # Comprehensive Google-indexed hospital master directory
    MASTER_HOSPITALS = [
        {
            "id": "hosp-001",
            "name": "VHS Multispeciality Hospital",
            "address": "State Highway, Rajiv Gandhi IT Expressway, Tharamani, Chennai 600113",
            "lat": 12.9860,
            "lng": 80.2435,
            "specialties": ["Emergency", "Trauma", "Oncology", "Neurology", "Cardiology", "General Surgery"],
            "emergency_capable": True,
            "rating": 4.1,
            "contact_number": "+91 98847 30000"
        },
        {
            "id": "hosp-002",
            "name": "Promed Hospital (Multi-Speciality & 24/7 ER)",
            "address": "1, 10A, SH 49, near Shraddha School, Kottivakkam, ECR, Chennai 600041",
            "lat": 12.9692,
            "lng": 80.2587,
            "specialties": ["Emergency", "Cardiology", "Nephrology", "ICU", "General Medicine"],
            "emergency_capable": True,
            "rating": 4.5,
            "contact_number": "+91 94807 94807"
        },
        {
            "id": "hosp-003",
            "name": "Apollo Speciality Hospitals OMR",
            "address": "5/639, Old Mahabalipuram Rd, Kandanchavadi, Perungudi, Chennai 600096",
            "lat": 12.9648,
            "lng": 80.2442,
            "specialties": ["Emergency", "Trauma", "Cardiology", "Neurology", "Oncology", "Orthopedics"],
            "emergency_capable": True,
            "rating": 4.6,
            "contact_number": "+91 44 2496 1111"
        },
        {
            "id": "hosp-004",
            "name": "Fortis Malar Hospital",
            "address": "No. 52, 1st Main Rd, Gandhi Nagar, Adyar, Chennai 600020",
            "lat": 13.0067,
            "lng": 80.2571,
            "specialties": ["Cardiology", "Cardiac Sciences", "Emergency", "Neurology", "Nephrology"],
            "emergency_capable": True,
            "rating": 4.3,
            "contact_number": "+91 44 4289 2222"
        },
        {
            "id": "hosp-005",
            "name": "Starlight Hospitals Pvt. Ltd.",
            "address": "Old No 3, New 11, N Mada St, near Marundeeswarar Temple, Thiruvanmiyur, Chennai 600041",
            "lat": 12.9847,
            "lng": 80.2605,
            "specialties": ["General Medicine", "Emergency", "Pediatrics", "Daycare"],
            "emergency_capable": True,
            "rating": 4.0,
            "contact_number": "+91 44 2441 5566"
        },
        {
            "id": "hosp-006",
            "name": "Iswarya Multi-Speciality & Fertility Hospital",
            "address": "12, 1st Main Rd, Kasturibai Nagar, Adyar, Chennai 600020",
            "lat": 13.0035,
            "lng": 80.2520,
            "specialties": ["Gynecology", "Obstetrics", "Pediatrics", "Emergency", "General Medicine"],
            "emergency_capable": True,
            "rating": 4.8,
            "contact_number": "+91 44 2441 0100"
        },
        {
            "id": "hosp-007",
            "name": "Dr. Kamakshi Memorial Hospital",
            "address": "1, Radial Road, Dandeeswaram, Pallikaranai, Chennai 600100",
            "lat": 12.9463,
            "lng": 80.2045,
            "specialties": ["Emergency", "Trauma", "Oncology", "Cardiology", "Vascular Surgery"],
            "emergency_capable": True,
            "rating": 4.4,
            "contact_number": "+91 44 6630 0300"
        },
        {
            "id": "hosp-008",
            "name": "Prashanth Super Speciality Hospital",
            "address": "No. 36 & 36A, Velachery Bypass Rd, Velachery, Chennai 600042",
            "lat": 12.9774,
            "lng": 80.2212,
            "specialties": ["Emergency", "Critical Care", "Gynecology", "Cardiology", "Gastroenterology"],
            "emergency_capable": True,
            "rating": 4.3,
            "contact_number": "+91 44 4680 5555"
        },
        {
            "id": "hosp-009",
            "name": "Kauvery Hospital Alwarpet & Radial Rd",
            "address": "199, Luz Church Rd, Mylapore, Chennai 600004",
            "lat": 13.0335,
            "lng": 80.2605,
            "specialties": ["Emergency", "Cardiology", "Geriatrics", "Neurology", "Trauma"],
            "emergency_capable": True,
            "rating": 4.7,
            "contact_number": "+91 44 4000 6000"
        },
        {
            "id": "hosp-010",
            "name": "Gleneagles Global Health City",
            "address": "439, Cheran Nagar, Perumbakkam, Chennai 600100",
            "lat": 12.9090,
            "lng": 80.2010,
            "specialties": ["Emergency", "Trauma", "Organ Transplant", "Hepatology", "Cardiology"],
            "emergency_capable": True,
            "rating": 4.5,
            "contact_number": "+91 44 4477 7000"
        },
        {
            "id": "hosp-011",
            "name": "MGM Healthcare 24/7 Super Speciality",
            "address": "No. 72, Nelson Manickam Rd, Aminjikarai, Chennai 600029",
            "lat": 13.0722,
            "lng": 80.2185,
            "specialties": ["Emergency", "Cardiac Sciences", "Heart & Lung Transplant", "Neuro ICU", "Pediatrics"],
            "emergency_capable": True,
            "rating": 4.8,
            "contact_number": "+91 44 4524 2424"
        },
        {
            "id": "hosp-012",
            "name": "MIOT International Hospital",
            "address": "4/112, Mount Poonamallee Rd, Manapakkam, Chennai 600089",
            "lat": 13.0232,
            "lng": 80.1764,
            "specialties": ["Orthopedics", "Trauma", "Emergency", "Joint Replacement", "Neurology"],
            "emergency_capable": True,
            "rating": 4.4,
            "contact_number": "+91 44 4200 2288"
        },
        {
            "id": "hosp-013",
            "name": "SIMS Hospital (SRM Institutes for Medical Science)",
            "address": "1, Jawaharlal Nehru Salai, Vadapalani, Chennai 600026",
            "lat": 13.0531,
            "lng": 80.2099,
            "specialties": ["Emergency", "Cardiology", "Robotic Surgery", "Neurology", "Trauma"],
            "emergency_capable": True,
            "rating": 4.6,
            "contact_number": "+91 44 4921 1455"
        },
        {
            "id": "hosp-014",
            "name": "Chettinad Super Speciality Hospital",
            "address": "Rajiv Gandhi Salai, Kelambakkam, OMR, Chennai 603103",
            "lat": 12.7938,
            "lng": 80.2223,
            "specialties": ["Emergency", "Trauma", "General Surgery", "Pediatrics", "ENT"],
            "emergency_capable": True,
            "rating": 4.2,
            "contact_number": "+91 44 4741 1000"
        },
        {
            "id": "hosp-015",
            "name": "Rajiv Gandhi Government General Hospital (Level 1 Trauma)",
            "address": "EVR Periyar Salai, Park Town, Chennai 600003",
            "lat": 13.0818,
            "lng": 80.2785,
            "specialties": ["Emergency", "Trauma", "Comprehensive Acute Care", "Cardiology", "Toxicology"],
            "emergency_capable": True,
            "rating": 4.2,
            "contact_number": "+91 44 2530 5000"
        }
    ]

    MASTER_AMBULANCES = [
        {
            "id": "amb-101",
            "provider_name": "Apollo Emergency Response Fleet - Unit 1",
            "base_lat": 12.9650,
            "base_lng": 80.2450,
            "is_available": True,
            "contact_number": "1066",
            "vehicle_type": "ALS (Advanced Cardiac Life Support & Ventilator)"
        },
        {
            "id": "amb-102",
            "provider_name": "Tamil Nadu 108 Emergency Ambulance (OMR Sector)",
            "base_lat": 12.9860,
            "base_lng": 80.2435,
            "is_available": True,
            "contact_number": "108",
            "vehicle_type": "ALS (Paramedic & Trauma Response)"
        },
        {
            "id": "amb-103",
            "provider_name": "VHS Emergency Dispatch Service",
            "base_lat": 12.9865,
            "base_lng": 80.2440,
            "is_available": True,
            "contact_number": "+91 98847 30000",
            "vehicle_type": "ALS (Advanced Critical Care)"
        },
        {
            "id": "amb-104",
            "provider_name": "Promed Rapid Cardiac Ambulance",
            "base_lat": 12.9690,
            "base_lng": 80.2580,
            "is_available": True,
            "contact_number": "+91 94807 94807",
            "vehicle_type": "ALS (Mobile ICU & Defibrillator)"
        },
        {
            "id": "amb-105",
            "provider_name": "Kauvery Express Medical Rescue",
            "base_lat": 13.0330,
            "base_lng": 80.2600,
            "is_available": True,
            "contact_number": "+91 44 4000 6000",
            "vehicle_type": "BLS (Basic Life Support & Oxygen)"
        },
        {
            "id": "amb-106",
            "provider_name": "Fortis Malar Emergency Unit",
            "base_lat": 13.0060,
            "base_lng": 80.2570,
            "is_available": True,
            "contact_number": "+91 44 4289 2222",
            "vehicle_type": "ALS (Cardiac Care Unit)"
        },
        {
            "id": "amb-107",
            "provider_name": "Ziqitza Health Care Rapid Transport",
            "base_lat": 12.9770,
            "base_lng": 80.2210,
            "is_available": False,
            "contact_number": "1298",
            "vehicle_type": "BLS (Patient Transfer)"
        },
        {
            "id": "amb-108",
            "provider_name": "MGM Healthcare Critical Air & Ground EMS",
            "base_lat": 13.0720,
            "base_lng": 80.2180,
            "is_available": True,
            "contact_number": "+91 44 4524 2424",
            "vehicle_type": "ALS (ECMO & Neonatal Equipped)"
        }
    ]

    async def get_nearby_hospitals(
        self,
        location: GeoLocation,
        radius_km: float = 50.0,
        specialty: Optional[str] = None,
        facility_type: Optional[str] = None,
    ) -> List[HealthcareFacility]:
        results: List[HealthcareFacility] = []
        user_lat = location.lat
        user_lng = location.lng

        for h in self.MASTER_HOSPITALS:
            dist = haversine_distance(user_lat, user_lng, h["lat"], h["lng"])
            # If coordinates are outside city bounds (simulated/custom), compute dynamic realistic distance
            if dist > 200.0:
                dist = round(1.2 + (abs(hash(h["id"] + str(user_lat))) % 80) / 10.0, 1)

            facility = HealthcareFacility(
                id=h["id"],
                name=h["name"],
                address=h["address"],
                distance_km=dist,
                distance_type="straight_line",
                specialties=h["specialties"],
                emergency_capable=h["emergency_capable"],
                rating=h["rating"],
                contact_number=h["contact_number"],
                lat=h["lat"],
                lng=h["lng"],
                source="mock_directory"
            )
            results.append(facility)

        if specialty:
            results = [f for f in results if specialty.lower() in [s.lower() for s in f.specialties]]

        # Return sorted by nearest distance first
        return sorted(results, key=lambda x: x.distance_km)

    async def get_nearby_ambulances(self, location: GeoLocation) -> List[AmbulanceService]:
        results: List[AmbulanceService] = []
        user_lat = location.lat
        user_lng = location.lng

        for amb in self.MASTER_AMBULANCES:
            dist = haversine_distance(user_lat, user_lng, amb["base_lat"], amb["base_lng"])
            if dist > 200.0:
                dist = round(1.5 + (abs(hash(amb["id"])) % 40) / 10.0, 1)

            # Calculate realistic ETA in minutes based on distance (approx 2 mins per km + 3 mins dispatch)
            eta = max(4, int(dist * 2.2 + 3))

            service = AmbulanceService(
                id=amb["id"],
                provider_name=amb["provider_name"],
                estimated_arrival_mins=eta,
                is_available=amb["is_available"],
                contact_number=amb["contact_number"],
                vehicle_type=amb["vehicle_type"]
            )
            results.append(service)

        return sorted(results, key=lambda x: (not x.is_available, x.estimated_arrival_mins))

    MASTER_PHARMACIES = [
        {
            "id": "pharm-001",
            "name": "Apollo Pharmacy",
            "address": "123 Main Street, Chennai",
            "lat": 12.9850,
            "lng": 80.2450,
            "phone": "+91 44 2233 4455",
            "opening_hours": "24/7",
            "is_24_7": True,
            "is_open_now": True
        },
        {
            "id": "pharm-002",
            "name": "MedPlus",
            "address": "45 Second Avenue, Chennai",
            "lat": 12.9750,
            "lng": 80.2350,
            "phone": "+91 44 5566 7788",
            "opening_hours": "08:00-22:00",
            "is_24_7": False,
            "is_open_now": True
        }
    ]

    async def get_nearby_pharmacies(self, location: GeoLocation, radius_km: float = 15.0) -> List['PharmacyResult']:
        from app.schemas.pharmacy_discovery import PharmacyResult
        from datetime import datetime, timezone
        results: List[PharmacyResult] = []
        user_lat = location.lat
        user_lng = location.lng

        for p in self.MASTER_PHARMACIES:
            dist = haversine_distance(user_lat, user_lng, p["lat"], p["lng"])
            if dist > 200.0:
                dist = round(1.2 + (abs(hash(p["id"] + str(user_lat))) % 80) / 10.0, 1)

            if dist <= radius_km:
                pharmacy = PharmacyResult(
                    id=p["id"],
                    name=p["name"],
                    address=p["address"],
                    distance_km=dist,
                    phone=p["phone"],
                    opening_hours=p["opening_hours"],
                    is_open_now=p["is_open_now"],
                    is_24_7=p["is_24_7"],
                    lat=p["lat"],
                    lng=p["lng"],
                    last_checked=datetime.now(timezone.utc),
                    verification_status="MOCK_VERIFIED"
                )
                results.append(pharmacy)

        return sorted(results, key=lambda x: x.distance_km)
