from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rhm_device import ConnectionState
from app.models.rhm_vital_reading import MeasurementQuality, RHMVitalReading, VitalType
from app.schemas.rhm import (
    DashboardDeviceSummary,
    DashboardVitalSummary,
    LatestVitalResponse,
    RHMDashboardResponse,
    VitalReadingListResponse,
    VitalReadingResponse,
)
from app.services.rhm.device_service import RHMDeviceService
from app.services.rhm.monitoring_service import RHMMonitoringService
from app.services.rhm.safety_service import RHMSafetyService


class RHMDashboardService:
    @staticmethod
    async def get_dashboard(db: AsyncSession, user_session_id: str) -> RHMDashboardResponse:
        state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
        safety_status = await RHMSafetyService.calculate_safety_status(db, user_session_id)
        devices = await RHMDeviceService.list_devices(db, user_session_id)
        device_summaries = [DashboardDeviceSummary(
            id=device.id,
            device_name=device.device_name,
            device_type=device.device_type.value,
            connection_state=device.connection_state.value,
            battery_level=device.battery_level,
            last_sync_at=device.last_sync_at,
        ) for device in devices]

        labels = {
            VitalType.HEART_RATE: ("Heart rate", "bpm"),
            VitalType.SPO2: ("Blood oxygen", "%"),
            VitalType.STEPS: ("Steps", "steps"),
            VitalType.ACTIVE_ZONE_MINUTES: ("Active zone minutes", "minutes/week"),
            VitalType.STRESS_SCORE: ("Stress score", "/100"),
            VitalType.READINESS_SCORE: ("Readiness score", "/100"),
            VitalType.SLEEP_DURATION: ("Sleep duration", "hours"),
            VitalType.RESTLESSNESS: ("Restlessness", "%"),
            VitalType.TEMPERATURE: ("Temperature", "°C"),
            VitalType.RESPIRATORY_RATE: ("Respiratory rate", "rpm"),
        }
        vital_summaries = []
        for vital_type, (label, unit) in labels.items():
            result = await db.execute(select(RHMVitalReading).where(and_(
                RHMVitalReading.user_session_id == user_session_id,
                RHMVitalReading.vital_type == vital_type,
                RHMVitalReading.measurement_quality == MeasurementQuality.VALID,
            )).order_by(desc(RHMVitalReading.measured_at)).limit(1))
            reading = result.scalar_one_or_none()
            vital_summaries.append(DashboardVitalSummary(
                vital_type=vital_type.value,
                label=label,
                value=reading.value if reading else None,
                unit=reading.unit if reading else unit,
                measured_at=reading.measured_at if reading else None,
                source=reading.source if reading else None,
                device_id=reading.device_id if reading else None,
                quality=reading.measurement_quality.value if reading else "no_data",
                has_data=reading is not None,
            ))

        status_label = {
            "NORMAL": "Monitoring normally",
            "ATTENTION": "Needs attention",
            "CRITICAL": "Critical alert",
            "MONITORING_UNAVAILABLE": "Monitoring unavailable",
        }.get(safety_status.value, "Monitoring status unknown")
        return RHMDashboardResponse(
            safety_status=safety_status.value,
            safety_label=status_label,
            monitoring_status=state.status.value,
            monitoring_pause_reason=state.pause_reason,
            last_seen_at=state.last_seen_at,
            last_seen_device=state.last_seen_device,
            last_seen_event_type=state.last_seen_event_type,
            vitals=vital_summaries,
            devices=device_summaries,
        )

    @staticmethod
    async def get_latest_vitals(db: AsyncSession, user_session_id: str) -> LatestVitalResponse:
        readings = []
        for vital_type in VitalType:
            result = await db.execute(select(RHMVitalReading).where(and_(
                RHMVitalReading.user_session_id == user_session_id,
                RHMVitalReading.vital_type == vital_type,
                RHMVitalReading.measurement_quality == MeasurementQuality.VALID,
            )).order_by(desc(RHMVitalReading.measured_at)).limit(1))
            reading = result.scalar_one_or_none()
            if reading:
                readings.append(VitalReadingResponse.model_validate(reading))
        return LatestVitalResponse(readings=readings, count=len(readings))

    @staticmethod
    async def get_vital_history(
        db: AsyncSession,
        user_session_id: str,
        vital_type: Optional[VitalType] = None,
        device_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> VitalReadingListResponse:
        conditions = [RHMVitalReading.user_session_id == user_session_id]
        if vital_type:
            conditions.append(RHMVitalReading.vital_type == vital_type)
        if device_id:
            conditions.append(RHMVitalReading.device_id == device_id)
        if start_date:
            conditions.append(RHMVitalReading.measured_at >= start_date)
        if end_date:
            conditions.append(RHMVitalReading.measured_at <= end_date)
        result = await db.execute(select(RHMVitalReading).where(and_(*conditions))
            .order_by(desc(RHMVitalReading.measured_at)).offset((page - 1) * page_size).limit(page_size))
        readings = result.scalars().all()
        return VitalReadingListResponse(readings=[VitalReadingResponse.model_validate(r) for r in readings], count=len(readings))
