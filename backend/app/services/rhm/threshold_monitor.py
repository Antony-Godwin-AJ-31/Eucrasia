"""Age-aware RHM thresholds and alert creation for wearable readings."""
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import asyncio

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rhm_config import RHMConfig
from app.models.rhm_event import EventContext, EventSeverity, EventStatus, EventType, RHMEvent
from app.models.rhm_vital_reading import RHMVitalReading, VitalType
from app.models.rhm_sharing import RHMSharing, ShareType
from app.api.v1.ws import ws_manager


def _age_band(age: int | None) -> str:
    if age is None:
        return "middle"
    if age < 18:
        return "pediatric"
    if age < 40:
        return "young"
    if age < 65:
        return "middle"
    return "older"


def evaluate_threshold(vital_type: VitalType, value: float, age: int | None) -> tuple[str, EventSeverity] | None:
    """Return an alert label/severity when a supplied healthy range is missed."""
    band = _age_band(age)
    thresholds: dict[VitalType, tuple[float, float, float | None, float | None, str, bool]] = {
        VitalType.HEART_RATE: ({"young": (50, 90, 40, 120), "middle": (55, 100, 45, 120), "older": (55, 100, 50, 110), "pediatric": (60, 100, 45, 120)}[band] + (" bpm", True)),
        VitalType.SPO2: (92, 100, 90, None, "%", True),
        VitalType.BP_SYSTOLIC: (90, 140, 80, 175, " mmHg", True),
        VitalType.BP_DIASTOLIC: (60, 90, 50, 110, " mmHg", True),
        VitalType.TEMPERATURE: (35.5, 37.8, 35.0, 39.2, " C", True),
        VitalType.BLOOD_GLUCOSE: (70, 180, 55, 280, " mg/dl", True),
        VitalType.STEPS: ({"young": (10000, 12000), "middle": (8000, 10000), "older": (4400, 7500), "pediatric": (8000, 10000)}[band][0], {"young": 12000, "middle": 10000, "older": 7500, "pediatric": 10000}[band], None, None, " steps/day", False),
        VitalType.ACTIVE_ZONE_MINUTES: (150, 300, None, None, " min/week", False),
        VitalType.STRESS_SCORE: ({"young": (75, 100), "middle": (70, 100), "older": (65, 100), "pediatric": (70, 100)}[band][0], 100, None, None, " /100", False),
        VitalType.READINESS_SCORE: ({"young": (75, 100), "middle": (70, 100), "older": (65, 100), "pediatric": (70, 100)}[band][0], 100, None, None, " /100", False),
        VitalType.SLEEP_DURATION: ({"young": (7, 9), "middle": (7, 8), "older": (7, 8), "pediatric": (7, 8)}[band][0], {"young": 9, "middle": 8, "older": 8, "pediatric": 8}[band], {"older": 5.5}.get(band), 9, " hours", False),
        VitalType.RESTLESSNESS: (0, {"young": 10, "middle": 10, "older": 15, "pediatric": 10}[band], None, {"young": 12, "middle": 12, "older": 20, "pediatric": 12}[band], "% restless", False),
    }
    if band == "pediatric":
        return None
    rule = thresholds.get(vital_type)
    if not rule:
        return None
    low_good, high_good, danger_low, danger_high, unit, clinical = rule
    if low_good <= value <= high_good:
        return None
    dangerous = clinical and ((danger_low is not None and value < danger_low) or (danger_high is not None and value > danger_high))
    if vital_type == VitalType.SLEEP_DURATION and band == "older" and value < 5.5:
        dangerous = False
    severity = EventSeverity.CRITICAL if dangerous else EventSeverity.WARNING
    label = f"{vital_type.value.replace('_', ' ').title()} outside target: {value:g}{unit}"
    return label, severity


async def broadcast_event_to_caregivers(db: AsyncSession, user_session_id: str, event_payload: dict) -> None:
    """Push an alert or vital update to all linked caregivers via WebSocket."""
    try:
        res = await db.execute(
            select(RHMSharing.recipient_contact).where(
                and_(
                    RHMSharing.user_session_id == user_session_id,
                    RHMSharing.share_type == ShareType.CAREGIVER,
                    RHMSharing.is_active == True,
                )
            )
        )
        contacts = [c for c in res.scalars().all() if c]
        for contact in contacts:
            await ws_manager.broadcast_caregiver_event(contact, {
                "patient_id": user_session_id,
                **event_payload,
            })
    except Exception:
        pass


class RHMThresholdMonitor:
    @staticmethod
    async def evaluate_reading(db: AsyncSession, user_session_id: str, reading: RHMVitalReading) -> RHMEvent | None:
        if reading.measurement_quality.value != "VALID":
            return None
        metadata = reading.source_metadata or {}
        if reading.vital_type == VitalType.HEART_RATE and str(metadata.get("context", "")).upper() == "EXERCISE":
            return None
        required_period = {
            VitalType.STEPS: "DAY",
            VitalType.ACTIVE_ZONE_MINUTES: "WEEK",
            VitalType.SLEEP_DURATION: "NIGHT",
            VitalType.RESTLESSNESS: "NIGHT",
        }.get(reading.vital_type)
        if required_period and not (str(metadata.get("period", "")).upper() == required_period and metadata.get("period_complete") is True):
            return None
        config = await db.get(RHMConfig, user_session_id)
        age = config.patient_age if config else None
        result = evaluate_threshold(reading.vital_type, reading.value, age)
        if result is None:
            return None

        description, severity = result
        since = datetime.now(timezone.utc) - timedelta(minutes=15)
        duplicate = await db.execute(
            select(RHMEvent).where(
                RHMEvent.user_session_id == user_session_id,
                RHMEvent.event_type == EventType.VITAL_ABNORMAL,
                RHMEvent.description.startswith(f"{reading.vital_type.value.replace('_', ' ').title()} outside target:"),
                RHMEvent.status.in_([EventStatus.ACTIVE, EventStatus.ESCALATING]),
                RHMEvent.created_at >= since,
            ).limit(1)
        )
        event = duplicate.scalar_one_or_none()
        if event:
            signals = list(event.contributing_signals or [])
            if str(reading.id) not in signals:
                signals.append(str(reading.id))
            event.contributing_signals = signals
            await db.commit()
            return event

        ack_token = secrets.token_urlsafe(32)
        event = RHMEvent(
            user_session_id=user_session_id,
            event_type=EventType.VITAL_ABNORMAL,
            severity=severity,
            status=EventStatus.ACTIVE,
            context=EventContext.UNKNOWN,
            contributing_signals=[str(reading.id)],
            description=description,
            escalation_due_at=datetime.now(timezone.utc) + timedelta(hours=2),
            escalation_state="CONTACTS_PENDING",
            acknowledgment_token_hash=hashlib.sha256(ack_token.encode()).hexdigest(),
        )
        db.add(event)
        await db.commit()
        await db.refresh(event)

        event_payload = {
            "event_id": str(event.id),
            "event_type": event.event_type.value,
            "severity": event.severity.value,
            "description": event.description,
        }
        asyncio.create_task(ws_manager.broadcast_rhm_update(user_session_id, {"event": event_payload}))
        await broadcast_event_to_caregivers(db, user_session_id, event_payload)

        from app.services.rhm.rhm_escalation_service import RHMEscalationService
        await RHMEscalationService.notify_contacts(db, event, ack_token)
        return event
