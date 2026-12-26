import asyncio
import os
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.models.practitioner import Practitioner, PractitionerRole
from app.core.security import hash_password

async def seed_data():
    email = os.environ.get("TEST_PRACTITIONER_EMAIL", "test@eucrasia.local")
    password = os.environ.get("TEST_PRACTITIONER_PASSWORD", "Eucrasia@dev2024")
    
    print(f"Seeding with email: {email}")
    
    async with async_session() as session:
        # Check if exists
        from sqlalchemy import select
        result = await session.execute(select(Practitioner).where(Practitioner.email == email))
        existing = result.scalar_one_or_none()
        if existing:
            print("Practitioner already exists. Skipping.")
            return

        practitioner = Practitioner(
            email=email,
            hashed_password=hash_password(password),
            full_name="Test Practitioner",
            role=PractitionerRole.ADMIN,
            specialty="General Practice",
            professional_info="Test account for local development."
        )
        session.add(practitioner)
        await session.commit()
        await session.refresh(practitioner)
        print(f"Created practitioner with id: {practitioner.id}")
        
if __name__ == "__main__":
    asyncio.run(seed_data())
