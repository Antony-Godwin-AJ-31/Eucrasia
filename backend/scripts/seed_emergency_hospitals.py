"""Idempotent seed script for verified major Indian emergency hospitals across cities."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.emergency_facility import EmergencyFacility

VERIFIED_INDIAN_HOSPITALS = [
    # Chennai
    {"name": "Apollo Hospitals Greams Road", "address": "21 Greams Lane, Off Greams Road, Chennai 600006", "city": "Chennai", "state": "Tamil Nadu", "lat": 13.0630, "lng": 80.2518, "phone": "+91-44-28290200", "specialties": ["Cardiology", "Neurology", "Trauma", "General Emergency"]},
    {"name": "Rajiv Gandhi Government General Hospital", "address": "E.V.R Periyar Salai, Park Town, Chennai 600003", "city": "Chennai", "state": "Tamil Nadu", "lat": 13.0815, "lng": 80.2764, "phone": "+91-44-25305000", "specialties": ["Trauma", "General Emergency", "Neurology", "Cardiology"]},
    {"name": "MIOT International Hospital", "address": "4/112 Mount Poonamallee Road, Manapakkam, Chennai 600089", "city": "Chennai", "state": "Tamil Nadu", "lat": 13.0211, "lng": 80.1856, "phone": "+91-44-42002288", "specialties": ["Trauma", "Orthopedics", "Cardiology", "Neurology"]},
    {"name": "Kauvery Hospital Alwarpet", "address": "199 Luz Church Road, Mylapore, Chennai 600004", "city": "Chennai", "state": "Tamil Nadu", "lat": 13.0352, "lng": 80.2602, "phone": "+91-44-40006000", "specialties": ["Cardiology", "Neurology", "General Emergency"]},
    {"name": "GEM Hospital Perungudi", "address": "227 MGR Main Road, Perungudi, Chennai 600096", "city": "Chennai", "state": "Tamil Nadu", "lat": 12.9698, "lng": 80.2449, "phone": "+91-44-24966000", "specialties": ["General Emergency", "Trauma"]},
    {"name": "Gleneagles Global Health City Perumbakkam", "address": "439 Cheran Nagar, Perumbakkam, Chennai 600100", "city": "Chennai", "state": "Tamil Nadu", "lat": 12.8992, "lng": 80.2073, "phone": "+91-44-44777000", "specialties": ["Cardiology", "Neurology", "Trauma", "General Emergency"]},
    {"name": "Sri Ramachandra Medical Centre Porur", "address": "1 Ramachandra Nagar, Porur, Chennai 600116", "city": "Chennai", "state": "Tamil Nadu", "lat": 13.0394, "lng": 80.1436, "phone": "+91-44-45928500", "specialties": ["General Emergency", "Trauma", "Pediatrics", "Neurology"]},
    # Bengaluru
    {"name": "Manipal Hospital Old Airport Road", "address": "98 HAL Old Airport Road, Bengaluru 560017", "city": "Bengaluru", "state": "Karnataka", "lat": 12.9585, "lng": 77.6489, "phone": "+91-80-25024444", "specialties": ["Cardiology", "Neurology", "Trauma", "Pediatrics"]},
    {"name": "NIMHANS Emergency & Neuro Trauma Centre", "address": "Hosur Road, Lakkasandra, Bengaluru 560029", "city": "Bengaluru", "state": "Karnataka", "lat": 12.9403, "lng": 77.5968, "phone": "+91-80-26995000", "specialties": ["Neurology", "Trauma"]},
    {"name": "St. Johns Medical College Hospital", "address": "Sarjapur Road, Koramangala, Bengaluru 560034", "city": "Bengaluru", "state": "Karnataka", "lat": 12.9293, "lng": 77.6208, "phone": "+91-80-22065000", "specialties": ["General Emergency", "Trauma", "Pediatrics", "Maternity"]},
    {"name": "Fortis Hospital Bannerghatta Road", "address": "154/9 Bannerghatta Road, Bengaluru 560076", "city": "Bengaluru", "state": "Karnataka", "lat": 12.8958, "lng": 77.5986, "phone": "+91-80-66214444", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    {"name": "Aster CMI Hospital Hebbal", "address": "43/2 New Airport Road, Sahakarnagar, Bengaluru 560092", "city": "Bengaluru", "state": "Karnataka", "lat": 13.0544, "lng": 77.5919, "phone": "+91-80-43420100", "specialties": ["Cardiology", "Neurology", "Trauma", "General Emergency"]},
    {"name": "Victoria Government Hospital", "address": "Fort Road, KR Market, Bengaluru 560002", "city": "Bengaluru", "state": "Karnataka", "lat": 12.9634, "lng": 77.5736, "phone": "+91-80-26701150", "specialties": ["General Emergency", "Trauma"]},
    # Mumbai
    {"name": "KEM Hospital Parel", "address": "Acharya Donde Marg, Parel, Mumbai 400012", "city": "Mumbai", "state": "Maharashtra", "lat": 19.0022, "lng": 72.8421, "phone": "+91-22-24107000", "specialties": ["General Emergency", "Trauma", "Cardiology", "Neurology"]},
    {"name": "Lilavati Hospital & Research Centre", "address": "A-791 Bandra Reclamation, Bandra West, Mumbai 400050", "city": "Mumbai", "state": "Maharashtra", "lat": 19.0510, "lng": 72.8286, "phone": "+91-22-26751000", "specialties": ["Cardiology", "Neurology", "Trauma", "General Emergency"]},
    {"name": "Kokilaben Dhirubhai Ambani Hospital", "address": "Rao Saheb Achutrao Patwardhan Marg, Andheri West, Mumbai 400053", "city": "Mumbai", "state": "Maharashtra", "lat": 19.1313, "lng": 72.8249, "phone": "+91-22-42696969", "specialties": ["Cardiology", "Neurology", "Trauma", "Pediatrics"]},
    {"name": "Hinduja Hospital Mahim", "address": "Veer Savarkar Marg, Mahim West, Mumbai 400016", "city": "Mumbai", "state": "Maharashtra", "lat": 19.0334, "lng": 72.8384, "phone": "+91-22-24452222", "specialties": ["Cardiology", "Neurology", "General Emergency"]},
    {"name": "Nanavati Max Super Speciality Hospital", "address": "S.V. Road, Vile Parle West, Mumbai 400056", "city": "Mumbai", "state": "Maharashtra", "lat": 19.0958, "lng": 72.8402, "phone": "+91-22-26267500", "specialties": ["Trauma", "Cardiology", "Neurology"]},
    {"name": "Bombay Hospital Marine Lines", "address": "12 Vitthaldas Thackersey Marg, Marine Lines, Mumbai 400020", "city": "Mumbai", "state": "Maharashtra", "lat": 18.9408, "lng": 72.8283, "phone": "+91-22-22067676", "specialties": ["Cardiology", "Neurology", "General Emergency"]},
    # Delhi NCR
    {"name": "AIIMS New Delhi & JPN Apex Trauma Centre", "address": "Sri Aurobindo Marg, Ansari Nagar, New Delhi 110029", "city": "New Delhi", "state": "Delhi", "lat": 28.5672, "lng": 77.2100, "phone": "+91-11-26588500", "specialties": ["Trauma", "Cardiology", "Neurology", "Pediatrics", "General Emergency"]},
    {"name": "Safdarjung Hospital", "address": "Ansari Nagar West, Ring Road, New Delhi 110029", "city": "New Delhi", "state": "Delhi", "lat": 28.5680, "lng": 77.2063, "phone": "+91-11-26730000", "specialties": ["Trauma", "General Emergency", "Maternity"]},
    {"name": "Indraprastha Apollo Hospital Sarita Vihar", "address": "Mathura Road, Sarita Vihar, New Delhi 110076", "city": "New Delhi", "state": "Delhi", "lat": 28.5416, "lng": 77.2833, "phone": "+91-11-26925858", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    {"name": "Sir Ganga Ram Hospital", "address": "Rajinder Nagar, New Delhi 110060", "city": "New Delhi", "state": "Delhi", "lat": 28.6386, "lng": 77.1896, "phone": "+91-11-25750000", "specialties": ["Cardiology", "Neurology", "General Emergency", "Pediatrics"]},
    {"name": "Max Super Speciality Hospital Saket", "address": "1-2 Press Enclave Marg, Saket, New Delhi 110017", "city": "New Delhi", "state": "Delhi", "lat": 28.5276, "lng": 77.2121, "phone": "+91-11-26515050", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    {"name": "Medanta The Medicity Gurugram", "address": "CH Baktawar Singh Road, Sector 38, Gurugram 122001", "city": "Gurugram", "state": "Haryana", "lat": 28.4395, "lng": 77.0407, "phone": "+91-124-4141414", "specialties": ["Cardiology", "Neurology", "Trauma", "General Emergency"]},
    # Hyderabad
    {"name": "NIMS Panjagutta", "address": "Panjagutta Main Road, Hyderabad 500082", "city": "Hyderabad", "state": "Telangana", "lat": 17.4220, "lng": 78.4521, "phone": "+91-40-23489000", "specialties": ["Trauma", "Cardiology", "Neurology", "General Emergency"]},
    {"name": "Apollo Health City Jubilee Hills", "address": "Road No 72, Jubilee Hills, Hyderabad 500033", "city": "Hyderabad", "state": "Telangana", "lat": 17.4161, "lng": 78.4126, "phone": "+91-40-23607777", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    {"name": "Yashoda Hospital Somajiguda", "address": "Raj Bhavan Road, Somajiguda, Hyderabad 500082", "city": "Hyderabad", "state": "Telangana", "lat": 17.4257, "lng": 78.4567, "phone": "+91-40-45674567", "specialties": ["Cardiology", "Neurology", "General Emergency"]},
    {"name": "Osmania General Hospital", "address": "Afzal Gunj, Hyderabad 500012", "city": "Hyderabad", "state": "Telangana", "lat": 17.3746, "lng": 78.4748, "phone": "+91-40-24600146", "specialties": ["General Emergency", "Trauma"]},
    # Kolkata
    {"name": "SSKM Government Hospital (IPGMER)", "address": "244 A.J.C. Bose Road, Bhowanipore, Kolkata 700020", "city": "Kolkata", "state": "West Bengal", "lat": 22.5396, "lng": 88.3422, "phone": "+91-33-22041100", "specialties": ["General Emergency", "Trauma", "Cardiology", "Neurology"]},
    {"name": "Apollo Multispeciality Hospital Canal Circular Road", "address": "58 Canal Circular Road, Kadapara, Kolkata 700054", "city": "Kolkata", "state": "West Bengal", "lat": 22.5746, "lng": 88.4017, "phone": "+91-33-23203040", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    {"name": "AMRI Hospital Dhakuria", "address": "P-4 & 5 CIT Scheme LXXII, Gariahat Road, Kolkata 700029", "city": "Kolkata", "state": "West Bengal", "lat": 22.5113, "lng": 88.3645, "phone": "+91-33-66800000", "specialties": ["Cardiology", "Neurology", "General Emergency"]},
    # Pune
    {"name": "Ruby Hall Clinic", "address": "40 Sassoon Road, Sangamvadi, Pune 411001", "city": "Pune", "state": "Maharashtra", "lat": 18.5334, "lng": 73.8772, "phone": "+91-20-66455100", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    {"name": "Sassoon General Hospital", "address": "Near Pune Railway Station, Pune 411001", "city": "Pune", "state": "Maharashtra", "lat": 18.5262, "lng": 73.8712, "phone": "+91-20-26128000", "specialties": ["General Emergency", "Trauma"]},
    {"name": "Jehangir Hospital", "address": "32 Sassoon Road, Pune 411001", "city": "Pune", "state": "Maharashtra", "lat": 18.5299, "lng": 73.8763, "phone": "+91-20-66819999", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    # Ahmedabad
    {"name": "Civil Hospital Ahmedabad", "address": "Asarwa, Ahmedabad 380016", "city": "Ahmedabad", "state": "Gujarat", "lat": 23.0528, "lng": 72.6025, "phone": "+91-79-22683721", "specialties": ["Trauma", "General Emergency", "Cardiology"]},
    {"name": "Zydus Hospital SG Highway", "address": "Zydus Hospital Road, Thaltej, Ahmedabad 380054", "city": "Ahmedabad", "state": "Gujarat", "lat": 23.0580, "lng": 72.5177, "phone": "+91-79-66190200", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    # Kochi & Trivandrum
    {"name": "Amrita Hospital Kochi", "address": "AIMS Ponekkara P.O., Edappally, Kochi 682041", "city": "Kochi", "state": "Kerala", "lat": 10.0329, "lng": 76.2923, "phone": "+91-484-2851234", "specialties": ["Cardiology", "Neurology", "Trauma", "Pediatrics"]},
    {"name": "Aster Medcity Cheranallur", "address": "Kuttisahib Road, South Chittoor, Kochi 682027", "city": "Kochi", "state": "Kerala", "lat": 10.0445, "lng": 76.2759, "phone": "+91-484-6699999", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    {"name": "KIMS Health Trivandrum", "address": "Anayara P.O., Thiruvananthapuram 695029", "city": "Thiruvananthapuram", "state": "Kerala", "lat": 8.5142, "lng": 76.9091, "phone": "+91-471-2941400", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    # Other Tier-1/2 Cities
    {"name": "Kovai Medical Center and Hospital (KMCH)", "address": "99 Avinashi Road, Peelamedu, Coimbatore 641014", "city": "Coimbatore", "state": "Tamil Nadu", "lat": 11.0419, "lng": 77.0418, "phone": "+91-422-4323800", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    {"name": "Meenakshi Mission Hospital Madurai", "address": "Lake Area, Melur Road, Madurai 625107", "city": "Madurai", "state": "Tamil Nadu", "lat": 9.9463, "lng": 78.1636, "phone": "+91-452-4263000", "specialties": ["Cardiology", "Neurology", "Trauma"]},
    {"name": "PGIMER Chandigarh", "address": "Sector 12, Chandigarh 160012", "city": "Chandigarh", "state": "Chandigarh", "lat": 30.7647, "lng": 76.7751, "phone": "+91-172-2747585", "specialties": ["Trauma", "Cardiology", "Neurology", "Pediatrics"]},
    {"name": "SMS Hospital Jaipur", "address": "Jawahar Lal Nehru Marg, Jaipur 302004", "city": "Jaipur", "state": "Rajasthan", "lat": 26.9061, "lng": 75.8162, "phone": "+91-141-2518222", "specialties": ["General Emergency", "Trauma", "Cardiology"]},
    {"name": "KGMU Hospital Lucknow", "address": "Shah Mina Road, Chowk, Lucknow 226003", "city": "Lucknow", "state": "Uttar Pradesh", "lat": 26.8689, "lng": 80.9163, "phone": "+91-522-2257540", "specialties": ["Trauma", "Cardiology", "Neurology", "General Emergency"]},
]


async def seed_hospitals() -> int:
    async with AsyncSessionLocal() as db:
        existing_res = await db.execute(select(EmergencyFacility))
        existing_names = {h.name for h in existing_res.scalars().all()}
        added = 0
        for row in VERIFIED_INDIAN_HOSPITALS:
            if row["name"] not in existing_names:
                db.add(
                    EmergencyFacility(
                        name=row["name"],
                        facility_type="hospital",
                        address=row["address"],
                        city=row["city"],
                        state=row["state"],
                        lat=row["lat"],
                        lng=row["lng"],
                        phone=row["phone"],
                        emergency_capable=True,
                        is_24x7=True,
                        specialties_json=row["specialties"],
                        source="verified_india_directory",
                    )
                )
                added += 1
        if added:
            await db.commit()
        return added


if __name__ == "__main__":
    count = asyncio.run(seed_hospitals())
    print(f"Seeded {count} verified Indian emergency hospitals.")
