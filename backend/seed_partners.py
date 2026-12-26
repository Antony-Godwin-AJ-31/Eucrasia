"""Seed mock delivery partners and pharmacies into the local database."""
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
import hashlib

from app.db.base import Base
from app.models.delivery_partner import DeliveryPartner, DeliveryPartnerStatus
from app.models.pharmacy import Pharmacy, PharmacyVerificationStatus


async def seed_partners():
    engine = create_async_engine('sqlite+aiosqlite:///./local.db', echo=False)
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async with async_session() as db:
        # Check if already seeded
        from sqlalchemy import select
        existing = await db.execute(select(DeliveryPartner).limit(1))
        if existing.scalar_one_or_none():
            print("Delivery partners already seeded.")
            return

        password_hash = hashlib.sha256(b"eucrasia_dp_password123").hexdigest()

        # Seed Partners
        partners = [
            DeliveryPartner(
                full_name="Rajesh Kumar",
                phone="9876543210",
                password_hash=password_hash,
                status=DeliveryPartnerStatus.ACTIVE,
                current_lat=12.9716,
                current_lng=77.5946,
            ),
            DeliveryPartner(
                full_name="Amit Singh",
                phone="9876543211",
                password_hash=password_hash,
                status=DeliveryPartnerStatus.ACTIVE,
                current_lat=12.9720,
                current_lng=77.5950,
            ),
        ]
        for p in partners:
            db.add(p)

        # Seed Pharmacies
        pharmacies = [
            Pharmacy(
                name="Apollo Pharmacy, Indiranagar",
                address="100ft Road, Indiranagar, Bangalore",
                phone="080-22223333",
                verification_status=PharmacyVerificationStatus.ACTIVE,
                lat=12.9784,
                lng=77.6408,
            ),
            Pharmacy(
                name="MedPlus, Koramangala",
                address="80ft Road, Koramangala, Bangalore",
                phone="080-44445555",
                verification_status=PharmacyVerificationStatus.ACTIVE,
                lat=12.9279,
                lng=77.6271,
            )
        ]
        for p in pharmacies:
            db.add(p)

        await db.commit()
        print("Seeded 2 Delivery Partners and 2 Pharmacies.")


if __name__ == "__main__":
    asyncio.run(seed_partners())
