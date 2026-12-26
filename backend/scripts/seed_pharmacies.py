"""Idempotent seed script for active verified Indian pharmacies."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.pharmacy import Pharmacy, PharmacyVerificationStatus

SEED_PHARMACIES = [
    {
        "name": "Apollo Pharmacy - Adyar Hub",
        "address": "42 Sardar Patel Road, Adyar, Chennai, Tamil Nadu 600020",
        "phone": "+91-44-24410001",
        "lat": 13.0067,
        "lng": 80.2570,
        "is_24_7": True,
        "operating_hours": "24 Hours",
        "license_number": "TN-DL-CH-2026-001",
    },
    {
        "name": "MedPlus Pharmacy - Velachery",
        "address": "118 100 Feet Bypass Road, Velachery, Chennai, Tamil Nadu 600042",
        "phone": "+91-44-22430012",
        "lat": 12.9815,
        "lng": 80.2180,
        "is_24_7": True,
        "operating_hours": "24 Hours",
        "license_number": "TN-DL-CH-2026-002",
    },
    {
        "name": "Apollo Pharmacy - Indiranagar",
        "address": "56 100 Feet Road, Indiranagar, Bengaluru, Karnataka 560038",
        "phone": "+91-80-25210045",
        "lat": 12.9784,
        "lng": 77.6408,
        "is_24_7": True,
        "operating_hours": "24 Hours",
        "license_number": "KA-DL-BLR-2026-001",
    },
    {
        "name": "Wellness Forever - Bandra West",
        "address": "14 Hill Road, Bandra West, Mumbai, Maharashtra 400050",
        "phone": "+91-22-26401122",
        "lat": 19.0596,
        "lng": 72.8295,
        "is_24_7": True,
        "operating_hours": "24 Hours",
        "license_number": "MH-DL-MUM-2026-001",
    },
    {
        "name": "Apollo Pharmacy - South Extension",
        "address": "24 Ring Road, South Extension Part I, New Delhi 110049",
        "phone": "+91-11-24620088",
        "lat": 28.5672,
        "lng": 77.2217,
        "is_24_7": True,
        "operating_hours": "24 Hours",
        "license_number": "DL-DL-ND-2026-001",
    },
    {
        "name": "MedPlus Pharmacy - Jubilee Hills",
        "address": "Road No 36, Jubilee Hills, Hyderabad, Telangana 500033",
        "phone": "+91-40-23550099",
        "lat": 17.4326,
        "lng": 78.4071,
        "is_24_7": False,
        "operating_hours": "07:00 - 23:00",
        "license_number": "TS-DL-HYD-2026-001",
    },
]


async def seed_pharmacies() -> int:
    async with AsyncSessionLocal() as db:
        existing_res = await db.execute(select(Pharmacy))
        existing_names = {p.name for p in existing_res.scalars().all()}
        added = 0
        for row in SEED_PHARMACIES:
            if row["name"] not in existing_names:
                db.add(
                    Pharmacy(
                        name=row["name"],
                        address=row["address"],
                        phone=row["phone"],
                        lat=row["lat"],
                        lng=row["lng"],
                        verification_status=PharmacyVerificationStatus.ACTIVE,
                        is_24_7=row["is_24_7"],
                        operating_hours=row["operating_hours"],
                        license_number=row["license_number"],
                    )
                )
                added += 1
        if added:
            await db.commit()
        return added


if __name__ == "__main__":
    count = asyncio.run(seed_pharmacies())
    print(f"Seeded {count} active Indian pharmacies.")
