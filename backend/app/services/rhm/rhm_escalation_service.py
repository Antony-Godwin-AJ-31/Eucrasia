from datetime import datetime, timedelta, timezone
import hashlib
import secrets

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.datetime_utils import ensure_utc
from app.models.rhm_config import RHMConfig
from app.models.rhm_emergency_contact import RHMEmergencyContact
from app.models.rhm_event import EventStatus, RHMEvent
from app.services.rhm.rhm_notification_service import RHMNotificationService

logger = structlog.get_logger(__name__)


class RHMEscalationService:
    @staticmethod
    async def notify_contacts(db: AsyncSession, event: RHMEvent, ack_token: str):
        result = await db.execute(
            select(RHMEmergencyContact)
            .where(RHMEmergencyContact.user_session_id == event.user_session_id, RHMEmergencyContact.is_enabled.is_(True))
            .order_by(RHMEmergencyContact.priority.asc())
            .limit(5)
        )
        contacts = result.scalars().all()
        delivered = 0
        for contact in contacts:
            if await RHMNotificationService.send_emergency_alert(contact, event, ack_token):
                delivered += 1
        await RHMNotificationService.notify_caregivers(db, event.user_session_id, event)
        event.escalation_state = "CONTACTS_NOTIFIED" if delivered else "CONTACTS_PENDING_PROVIDER"
        await db.commit()

    @staticmethod
    async def acknowledge(db: AsyncSession, event_id, token: str) -> RHMEvent | None:
        event = await db.get(RHMEvent, event_id)
        if not event or not event.acknowledgment_token_hash:
            return None
        import hmac
        supplied_hash = hashlib.sha256(token.encode()).hexdigest()
        if not hmac.compare_digest(event.acknowledgment_token_hash, supplied_hash):
            return None
        if event.status == EventStatus.RESOLVED:
            return event
        event.status = EventStatus.RESOLVED
        event.resolved_at = datetime.now(timezone.utc)
        event.acknowledged_at = event.resolved_at
        event.escalation_state = "ACKNOWLEDGED"
        event.acknowledgment_token_hash = None
        await db.commit()
        await db.refresh(event)
        return event

    @staticmethod
    async def sweep_due_events(db: AsyncSession) -> int:
        now = datetime.now(timezone.utc)
        result = await db.execute(
            select(RHMEvent).where(
                RHMEvent.status.in_([EventStatus.ACTIVE, EventStatus.ESCALATING]),
                RHMEvent.escalation_due_at.is_not(None),
                RHMEvent.escalation_due_at <= now,
                RHMEvent.escalation_state != "EMERGENCY_SERVICES_CALLED",
            ).order_by(RHMEvent.escalation_due_at.asc()).limit(100).with_for_update(skip_locked=True)
        )
        due_events = result.scalars().all()
        called = 0
        for event in due_events:
            due_at = ensure_utc(event.escalation_due_at)
            if due_at and due_at > now:
                continue
            cfg_res = await db.execute(
                select(RHMConfig).where(RHMConfig.user_session_id == event.user_session_id)
            )
            cfg = cfg_res.scalar_one_or_none()
            if not cfg or not cfg.caregiver_emergency_enabled:
                # Linkage 4 (Optional): Do not auto-call emergency services unless caregiver enabled escalation
                continue
            event.status = EventStatus.ESCALATING
            event.escalation_state = "EMERGENCY_SERVICES_CALLING"
            event.escalation_due_at = now + timedelta(minutes=5)
            await db.commit()
            succeeded = await RHMNotificationService.call_emergency_services(event)
            if succeeded:
                event.escalation_state = "EMERGENCY_SERVICES_CALLED"
                called += 1
            else:
                event.escalation_state = "EMERGENCY_SERVICES_CALL_FAILED"
            await db.commit()
        return called
