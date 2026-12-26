from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.rhm_baseline import RHMBaseline
from app.models.rhm_config import RHMConfig
from app.models.rhm_emergency_contact import RHMEmergencyContact
from app.models.rhm_event import EventSeverity, EventStatus, EventType, RHMEvent
from app.models.rhm_location import RHMLocation
from app.api.v1.patient_session import get_current_patient_session_id
from app.schemas.rhm_engine import (
    CheckInConfirmRequest,
    FallConfirmRequest,
    RHMBaselineResponse,
    RHMConfigResponse,
    RHMConfigUpdate,
    RHMEmergencyContactCreate,
    RHMEmergencyContactResponse,
    RHMEventResponse,
)
from app.services.rhm.rhm_escalation_service import RHMEscalationService

rhm_engine_router = APIRouter(prefix="/rhm/engine", tags=["rhm_engine"])

get_user_session_id = get_current_patient_session_id


@rhm_engine_router.get("/events", response_model=List[RHMEventResponse])
async def get_events(db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    result = await db.execute(select(RHMEvent).where(RHMEvent.user_session_id == user_session_id).order_by(RHMEvent.created_at.desc()).limit(100))
    return result.scalars().all()


@rhm_engine_router.post("/events/{event_id}/acknowledge", response_model=RHMEventResponse)
async def acknowledge_event(event_id: UUID, db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    event = await db.get(RHMEvent, event_id)
    if not event or event.user_session_id != user_session_id:
        raise HTTPException(status_code=404, detail="Event not found")
    event.status = EventStatus.RESOLVED
    event.resolved_at = datetime.now(timezone.utc)
    event.acknowledged_at = event.resolved_at
    event.escalation_state = "ACKNOWLEDGED_BY_PATIENT"
    event.acknowledgment_token_hash = None
    await db.commit()
    await db.refresh(event)
    return event


@rhm_engine_router.post("/events/{event_id}/contact-acknowledge", response_model=RHMEventResponse)
async def acknowledge_as_contact(event_id: UUID, token: str, db: AsyncSession = Depends(get_db)):
    event = await RHMEscalationService.acknowledge(db, event_id, token)
    if not event:
        raise HTTPException(status_code=404, detail="Alert not found or acknowledgement link expired")
    return event


@rhm_engine_router.get("/config", response_model=RHMConfigResponse)
async def get_config(db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    config = await db.get(RHMConfig, user_session_id)
    if not config:
        config = RHMConfig(user_session_id=user_session_id)
        db.add(config)
        await db.commit()
        await db.refresh(config)
    return config


@rhm_engine_router.patch("/config", response_model=RHMConfigResponse)
async def update_config(config_update: RHMConfigUpdate, db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    config = await db.get(RHMConfig, user_session_id)
    if not config:
        config = RHMConfig(user_session_id=user_session_id)
        db.add(config)
    for key, value in config_update.model_dump(exclude_unset=True).items():
        setattr(config, key, value)
    await db.commit()
    await db.refresh(config)
    return config


async def _confirm_event(event_id: UUID, decision: str, db: AsyncSession, user_session_id: str):
    event = await db.get(RHMEvent, event_id)
    if not event or event.user_session_id != user_session_id:
        raise HTTPException(status_code=404, detail="Event not found")
    if decision == "OK":
        event.status = EventStatus.RESOLVED
        event.resolved_at = datetime.now(timezone.utc)
        event.acknowledged_at = event.resolved_at
        event.escalation_state = "ACKNOWLEDGED_BY_PATIENT"
        event.acknowledgment_token_hash = None
    else:
        event.severity = event.severity.__class__.CRITICAL
        event.status = EventStatus.ESCALATING
        event.escalation_state = "CONTACTS_PENDING"
        event.escalation_due_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(event)
        from app.services.rhm.rhm_escalation_service import RHMEscalationService
        import secrets
        import hashlib
        token = secrets.token_urlsafe(32)
        event.acknowledgment_token_hash = hashlib.sha256(token.encode()).hexdigest()
        await db.commit()
        await RHMEscalationService.notify_contacts(db, event, token)
        return event
    await db.commit()
    await db.refresh(event)
    return event


@rhm_engine_router.post("/checkin/confirm", response_model=RHMEventResponse)
async def confirm_checkin(request: CheckInConfirmRequest, event_id: UUID, db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    return await _confirm_event(event_id, request.status, db, user_session_id)


@rhm_engine_router.post("/fall/confirm", response_model=RHMEventResponse)
async def confirm_fall(request: FallConfirmRequest, event_id: UUID, db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    return await _confirm_event(event_id, request.status, db, user_session_id)


@rhm_engine_router.get("/contacts", response_model=List[RHMEmergencyContactResponse])
async def get_contacts(db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    result = await db.execute(select(RHMEmergencyContact).where(RHMEmergencyContact.user_session_id == user_session_id).order_by(RHMEmergencyContact.priority.asc()).limit(5))
    return result.scalars().all()


async def _ensure_contact_slot(db: AsyncSession, user_session_id: str, priority: int, contact_id: UUID | None = None):
    result = await db.execute(select(RHMEmergencyContact).where(RHMEmergencyContact.user_session_id == user_session_id))
    contacts = result.scalars().all()
    if contact_id is None and len(contacts) >= 5:
        raise HTTPException(status_code=400, detail="Up to five emergency contacts can be added")
    if any(c.priority == priority and c.id != contact_id for c in contacts):
        raise HTTPException(status_code=409, detail="Each contact must have a unique priority from 1 to 5")


@rhm_engine_router.post("/contacts", response_model=RHMEmergencyContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(contact: RHMEmergencyContactCreate, db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    await _ensure_contact_slot(db, user_session_id, contact.priority)
    new_contact = RHMEmergencyContact(user_session_id=user_session_id, **contact.model_dump())
    db.add(new_contact)
    await db.commit()
    await db.refresh(new_contact)
    return new_contact


@rhm_engine_router.put("/contacts/{id}", response_model=RHMEmergencyContactResponse)
async def update_contact(id: UUID, contact_update: RHMEmergencyContactCreate, db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    contact = await db.get(RHMEmergencyContact, id)
    if not contact or contact.user_session_id != user_session_id:
        raise HTTPException(status_code=404, detail="Contact not found")
    await _ensure_contact_slot(db, user_session_id, contact_update.priority, contact_id=id)
    for key, value in contact_update.model_dump().items():
        setattr(contact, key, value)
    await db.commit()
    await db.refresh(contact)
    return contact


@rhm_engine_router.delete("/contacts/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(id: UUID, db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    contact = await db.get(RHMEmergencyContact, id)
    if not contact or contact.user_session_id != user_session_id:
        raise HTTPException(status_code=404, detail="Contact not found")
    await db.delete(contact)
    await db.commit()
    return None


@rhm_engine_router.get("/baselines", response_model=List[RHMBaselineResponse])
async def get_baselines(db: AsyncSession = Depends(get_db), user_session_id: str = Depends(get_user_session_id)):
    result = await db.execute(select(RHMBaseline).where(RHMBaseline.user_session_id == user_session_id))
    return result.scalars().all()


class PatientSOSRequest(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    accuracy: Optional[float] = None
    note: Optional[str] = None


@rhm_engine_router.post("/sos", response_model=RHMEventResponse, status_code=status.HTTP_201_CREATED)
async def trigger_patient_sos(
    payload: Optional[PatientSOSRequest] = None,
    db: AsyncSession = Depends(get_db),
    user_session_id: str = Depends(get_user_session_id),
):
    """Patient-initiated SOS: creates a CRITICAL RHMEvent, stores GPS if provided, and alerts paired caregivers."""
    now = datetime.now(timezone.utc)
    if payload and payload.latitude is not None and payload.longitude is not None:
        db.add(
            RHMLocation(
                user_session_id=user_session_id,
                latitude=payload.latitude,
                longitude=payload.longitude,
                accuracy=payload.accuracy,
                recorded_at=now,
            )
        )

    desc = (payload.note.strip() if payload and payload.note else "") or "Patient pressed emergency SOS button."
    event = RHMEvent(
        user_session_id=user_session_id,
        event_type=EventType.SOS_TRIGGERED,
        severity=EventSeverity.CRITICAL,
        status=EventStatus.ESCALATING,
        escalation_state="CONTACTS_PENDING",
        escalation_due_at=now,
        description=desc[:480],
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)

    try:
        import hashlib
        import secrets
        token = secrets.token_urlsafe(32)
        event.acknowledgment_token_hash = hashlib.sha256(token.encode()).hexdigest()
        await db.commit()
        await RHMEscalationService.notify_contacts(db, event, token)
    except Exception:
        pass

    try:
        from app.api.v1.ws import ws_manager
        from app.models.rhm_sharing import RHMSharing, ShareType

        alert_msg = {
            "type": "patient_sos",
            "patient_id": user_session_id,
            "event_id": str(event.id),
            "severity": "CRITICAL",
            "description": event.description,
            "latitude": payload.latitude if payload else None,
            "longitude": payload.longitude if payload else None,
        }
        await ws_manager.broadcast_rhm_update(user_session_id, alert_msg)
        sh_res = await db.execute(
            select(RHMSharing).where(
                RHMSharing.user_session_id == user_session_id,
                RHMSharing.share_type == ShareType.CAREGIVER,
                RHMSharing.is_active == True,
            )
        )
        for sh in sh_res.scalars().all():
            if sh.recipient_contact:
                await ws_manager.broadcast_caregiver_alert(sh.recipient_contact.lower(), alert_msg)
    except Exception:
        pass

    await db.refresh(event)
    return event
