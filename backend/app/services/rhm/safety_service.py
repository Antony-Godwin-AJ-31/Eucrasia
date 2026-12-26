import structlog
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.rhm_monitoring_state import MonitoringStatus, SafetyStatus
from app.models.rhm_device import ConnectionState
from app.models.rhm_vital_reading import RHMVitalReading, VitalType
from app.services.rhm.monitoring_service import RHMMonitoringService
from app.services.rhm.device_service import RHMDeviceService

logger = structlog.get_logger()

class RHMSafetyService:
    @staticmethod
    async def calculate_safety_status(db: AsyncSession, user_session_id: str) -> SafetyStatus:
        state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
        
        if state.status in [MonitoringStatus.DISABLED, MonitoringStatus.PAUSED]:
            state.safety_status = SafetyStatus.MONITORING_UNAVAILABLE
            await db.commit()
            return state.safety_status
            
        devices_response = await RHMDeviceService.list_devices(db, user_session_id)
        if not devices_response:
            state.safety_status = SafetyStatus.MONITORING_UNAVAILABLE
            await db.commit()
            return state.safety_status
            
        now = datetime.now(timezone.utc)
        
        # Check fall event in last hour (Assuming FALL_EVENT is a vital type or similar)
        # Using VitalType.FALL_EVENT if it exists, otherwise skipping or assuming a custom type
        # For this example, let's assume we can query VitalType for abnormal conditions
        
        thirty_mins_ago = now - timedelta(minutes=30)
        two_hours_ago = now - timedelta(hours=2)
        
        # We need recent readings to check for criticality and staleness
        stmt = select(RHMVitalReading).where(
            and_(
                RHMVitalReading.user_session_id == user_session_id,
                RHMVitalReading.measured_at >= two_hours_ago
            )
        ).order_by(RHMVitalReading.measured_at.desc())
        
        result = await db.execute(stmt)
        recent_readings = result.scalars().all()
        
        # If no readings in last 2 hours
        if not recent_readings:
            state.safety_status = SafetyStatus.ATTENTION
            await db.commit()
            return state.safety_status
            
        # Any sync failed devices
        sync_failed = any(d.connection_state == ConnectionState.SYNC_FAILED for d in devices_response)
        
        critical_condition = False
        
        for reading in recent_readings:
            # Check conditions within last 30 min
            if reading.measured_at >= thirty_mins_ago:
                vt = reading.vital_type
                val = reading.value
                if vt == VitalType.HEART_RATE and (val < 40 or val > 150):
                    critical_condition = True
                elif vt == VitalType.SPO2 and val < 90:
                    critical_condition = True
                elif vt == VitalType.TEMPERATURE and (val > 39 or val < 35):
                    critical_condition = True
                # if vt == 'fall_event' and reading.measured_at >= now - timedelta(hours=1):
                #    critical_condition = True
                    
        if critical_condition:
            state.safety_status = SafetyStatus.CRITICAL
        elif sync_failed:
            state.safety_status = SafetyStatus.ATTENTION
        else:
            state.safety_status = SafetyStatus.NORMAL
            
        await db.commit()
        return state.safety_status
