from datetime import datetime, timezone, timedelta
from typing import List
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.prescription import Prescription, PrescriptionItem, PrescriptionStatus
from app.schemas.clinical import PrescriptionCreate, PrescriptionItemCreate
from app.services.audit_service import log_audit_event

async def create_prescription(
    db: AsyncSession,
    consultation_id: UUID,
    practitioner_id: UUID,
    payload: PrescriptionCreate
) -> Prescription:
    """
    Validates and creates a clinical prescription with line items.
    """
    if not payload.items or len(payload.items) == 0:
        raise HTTPException(status_code=400, detail="Prescription must contain at least one medication item.")

    # Validate individual items
    for item in payload.items:
        if item.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"Medication quantity for {item.medication_name} must be greater than 0.")
        if item.duration_days <= 0:
            raise HTTPException(status_code=400, detail=f"Duration for {item.medication_name} must be at least 1 day.")
        if not item.dosage.strip():
            raise HTTPException(status_code=400, detail=f"Dosage is required for {item.medication_name}.")
        if not item.frequency.strip():
            raise HTTPException(status_code=400, detail=f"Frequency is required for {item.medication_name}.")

    valid_until = payload.valid_until or (datetime.now(timezone.utc) + timedelta(days=payload.validity_days or 30))

    prescription = Prescription(
        consultation_id=consultation_id,
        practitioner_id=practitioner_id,
        status=PrescriptionStatus.ACTIVE,
        notes=payload.notes,
        valid_until=valid_until
    )
    db.add(prescription)
    await db.flush()

    for item in payload.items:
        rx_item = PrescriptionItem(
            prescription_id=prescription.id,
            medicine_id=item.medicine_id,
            medication_name=item.medication_name.strip(),
            dosage=item.dosage.strip(),
            frequency=item.frequency.strip(),
            duration_days=item.duration_days,
            quantity=item.quantity,
            instructions=item.instructions.strip() if item.instructions else None
        )
        db.add(rx_item)

    await log_audit_event(
        db=db,
        event_type="prescription_created",
        actor_id=practitioner_id,
        actor_type="practitioner",
        details={
            "consultation_id": str(consultation_id),
            "prescription_id": str(prescription.id),
            "item_count": len(payload.items)
        }
    )

    await db.commit()
    
    # Reload with items
    result = await db.execute(
        select(Prescription)
        .options(selectinload(Prescription.items))
        .where(Prescription.id == prescription.id)
    )
    return result.scalar_one()