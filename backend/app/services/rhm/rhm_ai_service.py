import structlog
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.rhm_event import RHMEvent
from app.models.rhm_vital_reading import RHMVitalReading
from app.models.rhm_audit_log import RHMAuditLog, RHMActorType
from app.services.ai.ai_service import AIService
from app.schemas.ai.request import AIAssessmentRequest

logger = structlog.get_logger(__name__)

class RHMAIService:
    async def generate_daily_summary(self, db: AsyncSession, user_session_id: str) -> str:
        try:
            now = datetime.now(timezone.utc)
            last_24h = now - timedelta(hours=24)
            
            # Fetch events
            events_stmt = select(RHMEvent).where(
                RHMEvent.user_session_id == user_session_id,
                RHMEvent.created_at >= last_24h
            )
            events_res = await db.execute(events_stmt)
            events = events_res.scalars().all()
            
            # Fetch vitals
            vitals_stmt = select(RHMVitalReading).where(
                RHMVitalReading.user_session_id == user_session_id,
                RHMVitalReading.measured_at >= last_24h
            )
            vitals_res = await db.execute(vitals_stmt)
            vitals = vitals_res.scalars().all()
            
            data_str = "Events:\n" + "\n".join([f"- {e.event_type.value}: {e.description}" for e in events])
            data_str += "\nVitals:\n" + "\n".join([f"- {v.vital_type.value}: {v.value} {v.unit}" for v in vitals])
            
            symptoms_text = f"GENERATE A DAILY RHM SUMMARY based on this data: {data_str}. STRICT RULES: Do not diagnose. Do not prescribe. Do not invent. Summarize observations only. Format exactly as 'TODAY'S RHM SUMMARY'."
            
            ai_service = AIService()
            ai_req = AIAssessmentRequest(symptoms_text=symptoms_text)
            ai_res = await ai_service.process_assessment(ai_req)
            summary = ai_res.summary
            
            # Audit log
            audit_log = RHMAuditLog(
                actor_id=user_session_id,
                actor_type=RHMActorType.SYSTEM,
                action="generate_daily_summary",
                resource_type="rhm_ai_summary",
                result="success",
                metadata_={"user_session_id": user_session_id}
            )
            db.add(audit_log)
            await db.commit()
            
            return summary
        except Exception as e:
            logger.error("Error generating daily summary", error=str(e), user_session_id=user_session_id)
            audit_log = RHMAuditLog(
                actor_id=user_session_id,
                actor_type=RHMActorType.SYSTEM,
                action="generate_daily_summary",
                resource_type="rhm_ai_summary",
                result="failed",
                metadata_={"error": str(e), "user_session_id": user_session_id}
            )
            db.add(audit_log)
            await db.commit()
            return "Daily summary is temporarily unavailable."
