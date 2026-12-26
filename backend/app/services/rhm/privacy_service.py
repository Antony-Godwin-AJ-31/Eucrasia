import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.models.rhm_vital_reading import RHMVitalReading
from app.models.rhm_event import RHMEvent
from app.models.rhm_consent import RHMConsent
from app.models.rhm_audit_log import RHMAuditLog, RHMActorType

logger = structlog.get_logger(__name__)

class RHMPrivacyService:
    async def export_data(self, db: AsyncSession, user_session_id: str) -> dict:
        vitals_stmt = select(RHMVitalReading).where(RHMVitalReading.user_session_id == user_session_id)
        vitals = (await db.execute(vitals_stmt)).scalars().all()
        
        events_stmt = select(RHMEvent).where(RHMEvent.user_session_id == user_session_id)
        events = (await db.execute(events_stmt)).scalars().all()
        
        consents_stmt = select(RHMConsent).where(RHMConsent.user_session_id == user_session_id)
        consents = (await db.execute(consents_stmt)).scalars().all()
        
        export_dict = {
            "vitals": [{"id": str(v.id), "type": v.vital_type.value if hasattr(v.vital_type, "value") else str(v.vital_type), "value": v.value, "timestamp": v.measured_at.isoformat()} for v in vitals],
            "events": [{"id": str(e.id), "type": e.event_type.value if hasattr(e.event_type, "value") else str(e.event_type), "details": e.description, "timestamp": e.created_at.isoformat()} for e in events],
            "consents": [{"id": str(c.id), "category": c.data_category.value if hasattr(c.data_category, "value") else str(c.data_category), "granted": c.is_granted} for c in consents]
        }
        
        audit_log = RHMAuditLog(
            actor_id=user_session_id,
            actor_type=RHMActorType.SYSTEM,
            action="export_data",
            resource_type="privacy_data",
            result="success",
            metadata_={"user_session_id": user_session_id}
        )
        db.add(audit_log)
        await db.commit()
        
        return export_dict
        
    async def request_deletion(self, db: AsyncSession, user_session_id: str) -> dict:
        await db.execute(delete(RHMVitalReading).where(RHMVitalReading.user_session_id == user_session_id))
        await db.execute(delete(RHMEvent).where(RHMEvent.user_session_id == user_session_id))
        
        audit_log = RHMAuditLog(
            actor_id=user_session_id,
            actor_type=RHMActorType.SYSTEM,
            action="request_deletion",
            resource_type="privacy_data",
            result="success",
            metadata_={"user_session_id": user_session_id, "notes": "Vitals and events deleted, audit logs retained for legal reasons."}
        )
        db.add(audit_log)
        await db.commit()
        
        return {"status": "success", "message": "Data deleted. Audit logs retained."}
