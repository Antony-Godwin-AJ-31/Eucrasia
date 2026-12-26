import structlog
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.rhm_monitoring_state import RHMMonitoringState, MonitoringStatus
from app.models.rhm_audit_log import RHMActorType
from app.schemas.rhm import MonitoringStateResponse
from app.services.rhm.rhm_audit_service import RHMAuditService
from app.services.rhm.device_service import RHMDeviceService
from app.models.rhm_device import ConnectionState
# Need to import ConsentCategory and verify_consent lazily to avoid circular imports

logger = structlog.get_logger()

class RHMMonitoringService:

    @staticmethod
    async def get_or_create_state(db: AsyncSession, user_session_id: str) -> RHMMonitoringState:
        stmt = select(RHMMonitoringState).where(RHMMonitoringState.user_session_id == user_session_id)
        result = await db.execute(stmt)
        state = result.scalar_one_or_none()
        
        if not state:
            state = RHMMonitoringState(
                user_session_id=user_session_id,
                status=MonitoringStatus.DISABLED
            )
            db.add(state)
            await db.flush()
            await db.commit()
            await db.refresh(state)
            
        return state

    @staticmethod
    async def get_monitoring_state(db: AsyncSession, user_session_id: str) -> MonitoringStateResponse:
        state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
        return MonitoringStateResponse.model_validate(state)

    @staticmethod
    async def enable_monitoring(db: AsyncSession, user_session_id: str) -> MonitoringStateResponse:
        state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
        state.status = MonitoringStatus.ACTIVE
        state.enabled_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(state)
        
        await RHMAuditService.log_event(
            db=db,
            actor_id=user_session_id,
            actor_type=RHMActorType.USER,
            action="ENABLE_MONITORING",
            resource_type="RHMMonitoringState",
            resource_id=str(state.id)
        )
        return MonitoringStateResponse.model_validate(state)

    @staticmethod
    async def disable_monitoring(db: AsyncSession, user_session_id: str) -> MonitoringStateResponse:
        state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
        state.status = MonitoringStatus.DISABLED
        await db.commit()
        await db.refresh(state)
        
        await RHMAuditService.log_event(
            db=db,
            actor_id=user_session_id,
            actor_type=RHMActorType.USER,
            action="DISABLE_MONITORING",
            resource_type="RHMMonitoringState",
            resource_id=str(state.id)
        )
        return MonitoringStateResponse.model_validate(state)

    @staticmethod
    async def pause_monitoring(db: AsyncSession, user_session_id: str, reason: str) -> MonitoringStateResponse:
        state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
        state.status = MonitoringStatus.PAUSED
        state.pause_reason = reason
        await db.commit()
        await db.refresh(state)
        
        await RHMAuditService.log_event(
            db=db,
            actor_id=user_session_id,
            actor_type=RHMActorType.SYSTEM,
            action="PAUSE_MONITORING",
            resource_type="RHMMonitoringState",
            resource_id=str(state.id),
            metadata={"reason": reason}
        )
        return MonitoringStateResponse.model_validate(state)

    @staticmethod
    async def resume_monitoring(db: AsyncSession, user_session_id: str) -> MonitoringStateResponse:
        state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
        if state.status == MonitoringStatus.PAUSED:
            state.status = MonitoringStatus.ACTIVE
            state.pause_reason = None
            await db.commit()
            await db.refresh(state)
            
            await RHMAuditService.log_event(
                db=db,
                actor_id=user_session_id,
                actor_type=RHMActorType.USER,
                action="RESUME_MONITORING",
                resource_type="RHMMonitoringState",
                resource_id=str(state.id)
            )
        return MonitoringStateResponse.model_validate(state)

    @staticmethod
    async def update_last_seen(db: AsyncSession, user_session_id: str, device_name: str, event_type: str) -> None:
        state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
        state.last_seen_at = datetime.now(timezone.utc)
        state.last_seen_device = device_name
        state.last_seen_event_type = event_type
        
        # Don't log this to audit as it's too noisy, just commit
        await db.commit()

    @staticmethod
    async def auto_pause_check(db: AsyncSession, user_session_id: str) -> None:
        state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
        if state.status != MonitoringStatus.ACTIVE:
            return
            
        devices_response = await RHMDeviceService.list_devices(db, user_session_id)
        active_connected = [d for d in devices_response if d.connection_state == ConnectionState.CONNECTED]
        
        if not active_connected:
            await RHMMonitoringService.pause_monitoring(db, user_session_id, "No connected devices available")
            return
            
        # Check critical permissions
        from app.services.rhm.consent_service import RHMConsentService
        from app.models.rhm_consent import ConsentCategory
        
        critical_consents = [ConsentCategory.HEART_RATE, ConsentCategory.BLOOD_PRESSURE, ConsentCategory.SPO2]
        for cat in critical_consents:
            has_consent = await RHMConsentService.verify_consent(db, user_session_id, cat)
            if not has_consent:
                await RHMMonitoringService.pause_monitoring(db, user_session_id, f"Critical permission revoked: {cat.value}")
                return
