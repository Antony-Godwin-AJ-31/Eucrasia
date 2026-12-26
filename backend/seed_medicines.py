"""Recreate DB tables for Phase 2 — adds new models and extended columns."""
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.db.base import Base

# Import ALL models so they register with Base.metadata
import app.models.medicine
import app.models.medicine_order
import app.models.delivery_partner
import app.models.pharmacy
import app.models.prescription
import app.models.patient_session
import app.models.consultation
import app.models.practitioner
import app.models.clinical_assessment
import app.models.follow_up
import app.models.booking
import app.models.review
import app.models.audit_event
import app.models.intake_response
import app.models.medical_report
import app.models.practitioner_note
import app.models.safety_event
import app.models.symptom
import app.models.virtual_consultation_request
import app.models.vitals

from app.services.medicine_classification import seed_medicines


async def main():
    engine = create_async_engine('sqlite+aiosqlite:///./local.db', echo=False)
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    print("Dropping and recreating all tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    print("Tables recreated. Seeding medicines...")
    async with async_session() as session:
        count = await seed_medicines(session)
        print(f"Seeded {count} medicines.")

    print("Phase 2 database migration complete.")

if __name__ == "__main__":
    asyncio.run(main())
