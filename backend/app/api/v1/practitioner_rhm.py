from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
from uuid import UUID
import secrets
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func

from app.db.session import get_db
from app.db.datetime_utils import ensure_utc
from app.core.security import verify_token
from app.api.v1.patient_session import get_current_patient_session_id
from app.models.rhm_sharing import RHMSharing, ShareType
from app.models.rhm_emergency_contact import RHMEmergencyContact
from app.models.rhm_event import EventSeverity, EventStatus, EventType, RHMEvent
from app.models.rhm_location import RHMLocation
from app.models.rhm_config import RHMConfig
from app.models.rhm_pairing_code import RHMPairingCode
from app.services.rhm.dashboard_service import RHMDashboardService

practitioner_rhm_router = APIRouter()

PAIRING_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class GeneratePinResponse(BaseModel):
    pin: str
    patient_id: str
    expires_in_seconds: int


class PairWithPinRequest(BaseModel):
    pin: str


class EmergencySettingUpdate(BaseModel):
    caregiver_emergency_enabled: bool


def _extract_caregiver_or_practitioner(request: Request) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Return (role, identifier_email, sub_id) from Authorization Bearer header or role cookies."""
    token = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
    if not token:
        token = (
            request.cookies.get("caregiver_token")
            or request.cookies.get("practitioner_token")
            or request.cookies.get("access_token")
        )
    if not token:
        return None, None, None
    try:
        payload = verify_token(token)
    except Exception:
        return None, None, None

    role = payload.get("role")
    sub = str(payload.get("sub") or "")
    email = payload.get("email") or (sub[len("caregiver_"):] if sub.startswith("caregiver_") else sub)
    if email:
        email = email.strip().lower()
    return role, email, sub


async def _verify_patient_monitor_access(
    db: AsyncSession,
    patient_id: str,
    request: Request,
) -> tuple[str, str]:
    """Verify caregiver or practitioner has active sharing/contact permission for patient_id."""
    role, identifier, sub = _extract_caregiver_or_practitioner(request)
    if not role and not identifier:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to view patient health monitor",
        )

    if role in ("PRACTITIONER", "ADMIN", "SUPER_ADMIN"):
        sh_res = await db.execute(
            select(RHMSharing).where(
                RHMSharing.user_session_id == patient_id,
                RHMSharing.share_type == ShareType.PRACTITIONER,
                RHMSharing.is_active == True,
            )
        )
        if sh_res.scalars().first() or role in ("ADMIN", "SUPER_ADMIN"):
            return role or "PRACTITIONER", identifier or sub or "practitioner"

    if identifier:
        sh_res = await db.execute(
            select(RHMSharing).where(
                RHMSharing.user_session_id == patient_id,
                RHMSharing.share_type == ShareType.CAREGIVER,
                RHMSharing.is_active == True,
                func.lower(RHMSharing.recipient_contact) == identifier,
            )
        )
        if sh_res.scalars().first():
            return role or "CAREGIVER", identifier

        c_res = await db.execute(
            select(RHMEmergencyContact).where(
                RHMEmergencyContact.user_session_id == patient_id,
                or_(
                    func.lower(RHMEmergencyContact.email) == identifier,
                    RHMEmergencyContact.phone == identifier,
                ),
            )
        )
        if c_res.scalars().first():
            return role or "CAREGIVER", identifier

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You are not paired or authorized to monitor this patient",
    )


@practitioner_rhm_router.post("/pairing-pin/generate", response_model=GeneratePinResponse)
async def generate_pairing_pin(
    patient_id: str = Depends(get_current_patient_session_id),
    db: AsyncSession = Depends(get_db),
):
    """Linkage 3: Generate a DB-backed 6-character pairing code valid for 15 minutes."""
    pin = "".join(secrets.choice(PAIRING_ALPHABET) for _ in range(6))
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=15)

    record = RHMPairingCode(
        code=pin,
        patient_session_id=patient_id,
        expires_at=expires_at,
    )
    db.add(record)
    await db.commit()
    return GeneratePinResponse(pin=pin, patient_id=patient_id, expires_in_seconds=900)


@practitioner_rhm_router.post("/pairing-pin/claim")
async def claim_pairing_pin(
    payload: PairWithPinRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Linkage 3: Caregiver claims a 6-character pairing code to establish persistent RHMSharing."""
    role, caregiver_email, _ = _extract_caregiver_or_practitioner(request)
    if not caregiver_email:
        raise HTTPException(status_code=401, detail="Please sign in as a caregiver before pairing a patient.")

    raw_pin = payload.pin.strip().upper().replace("EUC-", "").replace("-", "")
    if len(raw_pin) < 4:
        raise HTTPException(status_code=400, detail="Enter the 6-character pairing code from the patient's Health Monitor.")

    res = await db.execute(select(RHMPairingCode).where(RHMPairingCode.code == raw_pin))
    record = res.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=400, detail="Invalid pairing code. Generate a fresh code on the patient's device.")

    now = datetime.now(timezone.utc)
    exp = ensure_utc(record.expires_at)
    if exp and now > exp:
        raise HTTPException(status_code=400, detail="Pairing code expired. Generate a fresh code on the patient's device.")
    if record.claimed_by and record.claimed_by.lower() != caregiver_email.lower():
        raise HTTPException(status_code=409, detail="This pairing code was already claimed by another caregiver.")

    patient_id = record.patient_session_id
    record.claimed_by = caregiver_email
    record.claimed_at = now

    existing_res = await db.execute(
        select(RHMSharing).where(
            RHMSharing.user_session_id == patient_id,
            RHMSharing.share_type == ShareType.CAREGIVER,
            func.lower(RHMSharing.recipient_contact) == caregiver_email.lower(),
        )
    )
    sharing = existing_res.scalars().first()
    if sharing:
        sharing.is_active = True
    else:
        db.add(
            RHMSharing(
                user_session_id=patient_id,
                share_type=ShareType.CAREGIVER,
                recipient_name=f"Caregiver ({caregiver_email})",
                recipient_contact=caregiver_email.lower(),
                is_active=True,
            )
        )

    await db.commit()
    return {
        "status": "success",
        "patient_id": patient_id,
        "caregiver_email": caregiver_email.lower(),
        "message": f"Successfully paired with patient {patient_id[:8]}",
    }


@practitioner_rhm_router.get("/caregiver/patients")
async def list_caregiver_linked_patients(request: Request, db: AsyncSession = Depends(get_db)):
    """Linkage 3: Returns patients strictly paired with the signed-in caregiver (no demo fallback)."""
    role, caregiver_identifier, _ = _extract_caregiver_or_practitioner(request)
    if not caregiver_identifier:
        raise HTTPException(status_code=401, detail="Caregiver authentication required")

    linked_patients: List[Dict[str, Any]] = []
    seen_ids = set()

    # 1. Active RHMSharing records matching this caregiver
    sharing_res = await db.execute(
        select(RHMSharing).where(
            func.lower(RHMSharing.recipient_contact) == caregiver_identifier.lower(),
            RHMSharing.share_type == ShareType.CAREGIVER,
            RHMSharing.is_active == True,
        )
    )
    for sh in sharing_res.scalars().all():
        if sh.user_session_id not in seen_ids:
            seen_ids.add(sh.user_session_id)
            linked_patients.append({
                "patient_id": sh.user_session_id,
                "patient_name": f"Monitored Patient ({sh.user_session_id[:8]})",
                "relationship": "Paired Dependent",
                "priority": 1,
            })

    # 2. Emergency contacts matching this caregiver email or phone
    contacts_res = await db.execute(
        select(RHMEmergencyContact).where(
            or_(
                func.lower(RHMEmergencyContact.email) == caregiver_identifier.lower(),
                RHMEmergencyContact.phone == caregiver_identifier,
            )
        )
    )
    for contact in contacts_res.scalars().all():
        if contact.user_session_id not in seen_ids:
            seen_ids.add(contact.user_session_id)
            db.add(
                RHMSharing(
                    user_session_id=contact.user_session_id,
                    share_type=ShareType.CAREGIVER,
                    recipient_name=contact.name,
                    recipient_contact=(contact.email or contact.phone or caregiver_identifier).lower(),
                    is_active=True,
                )
            )
            linked_patients.append({
                "patient_id": contact.user_session_id,
                "patient_name": f"{contact.name} ({contact.relationship or 'Dependent'})",
                "relationship": contact.relationship or "Emergency Contact",
                "priority": contact.priority,
            })

    if linked_patients:
        await db.commit()

    return {"patients": linked_patients}


@practitioner_rhm_router.get("/{patient_id}/rhm")
async def get_patient_rhm_dashboard(
    patient_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Linkage 3: Authorized caregiver or practitioner retrieves live patient RHM telemetry."""
    await _verify_patient_monitor_access(db, patient_id, request)

    try:
        dashboard = await RHMDashboardService.get_dashboard(db, patient_id)
        dashboard_data = dashboard.model_dump()
    except Exception:
        dashboard_data = {"vitals": [], "latest_vitals": {}, "devices": []}

    loc_result = await db.execute(
        select(RHMLocation)
        .where(RHMLocation.user_session_id == patient_id)
        .order_by(RHMLocation.recorded_at.desc())
        .limit(1)
    )
    latest_loc = loc_result.scalar_one_or_none()
    dashboard_data["location"] = (
        {
            "latitude": latest_loc.latitude,
            "longitude": latest_loc.longitude,
            "accuracy": latest_loc.accuracy,
            "recorded_at": latest_loc.recorded_at.isoformat() if latest_loc.recorded_at else None,
        }
        if latest_loc
        else None
    )

    events_result = await db.execute(
        select(RHMEvent)
        .where(RHMEvent.user_session_id == patient_id)
        .order_by(RHMEvent.created_at.desc())
        .limit(20)
    )
    dashboard_data["events"] = [
        {
            "id": str(event.id),
            "event_type": event.event_type.value,
            "severity": event.severity.value,
            "status": event.status.value,
            "description": event.description,
            "created_at": event.created_at.isoformat(),
            "acknowledged_at": event.acknowledged_at.isoformat() if event.acknowledged_at else None,
            "escalation_due_at": event.escalation_due_at.isoformat() if event.escalation_due_at else None,
            "escalation_state": event.escalation_state,
        }
        for event in events_result.scalars().all()
    ]

    cfg = (await db.execute(select(RHMConfig).where(RHMConfig.user_session_id == patient_id))).scalar_one_or_none()
    dashboard_data["caregiver_emergency_enabled"] = cfg.caregiver_emergency_enabled if cfg else False
    return dashboard_data


@practitioner_rhm_router.post("/{patient_id}/rhm/events/{event_id}/acknowledge")
async def caregiver_acknowledge_event(
    patient_id: str,
    event_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Linkage 3: Paired caregiver acknowledges and resolves a patient alert."""
    _, actor_email = await _verify_patient_monitor_access(db, patient_id, request)
    event = await db.get(RHMEvent, event_id)
    if not event or event.user_session_id != patient_id:
        raise HTTPException(status_code=404, detail="Alert event not found")

    now = datetime.now(timezone.utc)
    event.status = EventStatus.RESOLVED
    event.resolved_at = now
    event.acknowledged_at = now
    event.escalation_state = "ACKNOWLEDGED_BY_CAREGIVER"
    event.acknowledgment_token_hash = None
    await db.commit()

    try:
        from app.api.v1.ws import ws_manager
        payload = {
            "type": "event_acknowledged",
            "event_id": str(event.id),
            "status": event.status.value,
            "escalation_state": event.escalation_state,
            "acknowledged_by": actor_email,
        }
        await ws_manager.broadcast_rhm_update(patient_id, payload)
        await ws_manager.broadcast_caregiver_alert(actor_email, payload)
    except Exception:
        pass

    return {"status": "acknowledged", "event_id": str(event.id), "escalation_state": event.escalation_state}


@practitioner_rhm_router.patch("/{patient_id}/emergency-setting")
async def update_caregiver_emergency_setting(
    patient_id: str,
    payload: EmergencySettingUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Linkage 4 (Optional): Caregiver toggles optional emergency escalation for this patient."""
    await _verify_patient_monitor_access(db, patient_id, request)

    cfg = (await db.execute(select(RHMConfig).where(RHMConfig.user_session_id == patient_id))).scalar_one_or_none()
    if not cfg:
        cfg = RHMConfig(
            user_session_id=patient_id,
            caregiver_emergency_enabled=payload.caregiver_emergency_enabled,
        )
        db.add(cfg)
    else:
        cfg.caregiver_emergency_enabled = payload.caregiver_emergency_enabled
    await db.commit()
    await db.refresh(cfg)

    try:
        from app.api.v1.ws import ws_manager
        await ws_manager.broadcast_rhm_update(
            patient_id,
            {
                "type": "emergency_setting_updated",
                "caregiver_emergency_enabled": cfg.caregiver_emergency_enabled,
            },
        )
    except Exception:
        pass

    return {"patient_id": patient_id, "caregiver_emergency_enabled": cfg.caregiver_emergency_enabled}


@practitioner_rhm_router.post("/{patient_id}/trigger-emergency")
async def caregiver_trigger_emergency(
    patient_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Linkage 4 (Optional): Paired caregiver explicitly escalates a patient to Emergency Services."""
    _, actor_email = await _verify_patient_monitor_access(db, patient_id, request)

    loc_result = await db.execute(
        select(RHMLocation)
        .where(RHMLocation.user_session_id == patient_id)
        .order_by(RHMLocation.recorded_at.desc())
        .limit(1)
    )
    latest_loc = loc_result.scalar_one_or_none()

    event = RHMEvent(
        user_session_id=patient_id,
        event_type=EventType.SOS_TRIGGERED,
        severity=EventSeverity.CRITICAL,
        status=EventStatus.ESCALATING,
        escalation_state="CAREGIVER_ESCALATED",
        escalation_due_at=datetime.now(timezone.utc),
        description=f"Caregiver ({actor_email}) initiated emergency escalation to 112 / 108 Emergency Services.",
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)

    try:
        from app.api.v1.ws import ws_manager
        ws_payload = {
            "type": "caregiver_emergency_triggered",
            "event_id": str(event.id),
            "severity": "CRITICAL",
            "description": event.description,
            "latitude": latest_loc.latitude if latest_loc else None,
            "longitude": latest_loc.longitude if latest_loc else None,
        }
        await ws_manager.broadcast_rhm_update(patient_id, ws_payload)
        await ws_manager.broadcast_caregiver_alert(actor_email, ws_payload)
    except Exception:
        pass

    return {
        "status": "escalated",
        "event_id": str(event.id),
        "location": (
            {"latitude": latest_loc.latitude, "longitude": latest_loc.longitude}
            if latest_loc
            else None
        ),
        "emergency_numbers": {"national_erp": "112", "ambulance": "108", "maternal_child": "102"},
    }
