import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.rhm_audit_log import RHMAuditLog

logger = structlog.get_logger(__name__)

class RHMAdminService:
    async def get_audit_logs(self, db: AsyncSession, limit: int = 100) -> list:
        stmt = select(RHMAuditLog).order_by(RHMAuditLog.created_at.desc()).limit(limit)
        res = await db.execute(stmt)
        return res.scalars().all()
        
    async def detect_incidents(self, db: AsyncSession) -> list:
        # Scan recent audit logs for potential incidents
        stmt = select(RHMAuditLog).order_by(RHMAuditLog.created_at.desc()).limit(1000)
        res = await db.execute(stmt)
        logs = res.scalars().all()
        
        incidents = []
        for log in logs:
            action = (log.action or "").lower()
            result = (log.result or "").lower()
            
            if "unauthorized" in action or "unauthorized" in result or "failed" in action or "failed" in result:
                incidents.append({
                    "log_id": str(log.id),
                    "actor_id": str(log.actor_id) if log.actor_id else None,
                    "action": log.action,
                    "result": log.result,
                    "timestamp": log.created_at.isoformat() if log.created_at else None,
                    "flag": "Potential security event."
                })
                
        return incidents
