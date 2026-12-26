import structlog
from typing import List, Tuple
from datetime import timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.rhm_vital_reading import RHMVitalReading, VitalType, MeasurementQuality
from app.schemas.rhm import VitalReadingCreate, VitalReadingBatchCreate, VitalReadingResponse
from app.services.rhm.monitoring_service import RHMMonitoringService

logger = structlog.get_logger()

class RHMDataIngestionService:
    
    @staticmethod
    def _normalize_unit(vital_type: VitalType, value: float, unit: str) -> Tuple[float, str]:
        normalized_value = float(value)
        standard_unit = unit.lower()
        
        if vital_type == VitalType.TEMPERATURE:
            if standard_unit in ["f", "fahrenheit"]:
                normalized_value = (normalized_value - 32) * 5.0 / 9.0
            standard_unit = "celsius"
        elif vital_type in [VitalType.BP_SYSTOLIC, VitalType.BP_DIASTOLIC]:
            standard_unit = "mmhg"
        elif vital_type == VitalType.BLOOD_GLUCOSE:
            if standard_unit == "mmol/l":
                normalized_value = normalized_value * 18.0182
            standard_unit = "mg/dl"
        elif vital_type == VitalType.HEART_RATE:
            standard_unit = "bpm"
        elif vital_type == VitalType.SPO2:
            standard_unit = "%"
        elif vital_type == VitalType.RESPIRATORY_RATE:
            standard_unit = "rpm"
        elif vital_type == VitalType.SLEEP_DURATION:
            if standard_unit in ["minute", "minutes", "min"]:
                normalized_value /= 60
            elif standard_unit in ["second", "seconds", "sec", "s"]:
                normalized_value /= 3600
            standard_unit = "hours"
        elif vital_type == VitalType.ACTIVE_ZONE_MINUTES:
            standard_unit = "minutes/week"
        elif vital_type == VitalType.STEPS:
            standard_unit = "steps/day"
        elif vital_type == VitalType.DISTANCE:
            if standard_unit in ["m", "meter", "meters"]:
                normalized_value /= 1000
            standard_unit = "km"
        elif vital_type == VitalType.RESTLESSNESS:
            standard_unit = "%"
        elif vital_type in [VitalType.STRESS_SCORE, VitalType.READINESS_SCORE]:
            standard_unit = "/100"
            
        return round(normalized_value, 2), standard_unit

    @staticmethod
    def _validate_reading(vital_type: VitalType, value: float) -> MeasurementQuality:
        if vital_type == VitalType.HEART_RATE:
            return MeasurementQuality.VALID if 20 <= value <= 300 else MeasurementQuality.INVALID
        elif vital_type in [VitalType.BP_SYSTOLIC, VitalType.BP_DIASTOLIC]:
            return MeasurementQuality.VALID if 20 <= value <= 350 else MeasurementQuality.INVALID
        elif vital_type == VitalType.SPO2:
            return MeasurementQuality.VALID if 0 <= value <= 100 else MeasurementQuality.INVALID
        elif vital_type == VitalType.TEMPERATURE:
            return MeasurementQuality.VALID if 25 <= value <= 45 else MeasurementQuality.INVALID
        elif vital_type == VitalType.RESPIRATORY_RATE:
            return MeasurementQuality.VALID if 4 <= value <= 60 else MeasurementQuality.INVALID
        elif vital_type == VitalType.BLOOD_GLUCOSE:
            return MeasurementQuality.VALID if 20 <= value <= 600 else MeasurementQuality.INVALID
        elif vital_type == VitalType.STEPS:
            return MeasurementQuality.VALID if value >= 0 else MeasurementQuality.INVALID
        elif vital_type in [VitalType.STRESS_SCORE, VitalType.READINESS_SCORE, VitalType.RESTLESSNESS]:
            return MeasurementQuality.VALID if 0 <= value <= 100 else MeasurementQuality.INVALID
        elif vital_type == VitalType.SLEEP_DURATION:
            return MeasurementQuality.VALID if 0 <= value <= 24 else MeasurementQuality.INVALID
        elif vital_type == VitalType.ACTIVE_ZONE_MINUTES:
            return MeasurementQuality.VALID if 0 <= value <= 10080 else MeasurementQuality.INVALID
        elif vital_type == VitalType.DISTANCE:
            return MeasurementQuality.VALID if value >= 0 else MeasurementQuality.INVALID
            
        return MeasurementQuality.VALID

    @staticmethod
    async def _check_dedup(db: AsyncSession, user_session_id: str, reading: VitalReadingCreate) -> bool:
        time_lower = reading.measured_at - timedelta(seconds=5)
        time_upper = reading.measured_at + timedelta(seconds=5)
        
        stmt = select(RHMVitalReading).where(
            and_(
                RHMVitalReading.user_session_id == user_session_id,
                RHMVitalReading.vital_type == reading.vital_type,
                RHMVitalReading.device_id == reading.device_id,
                RHMVitalReading.measured_at >= time_lower,
                RHMVitalReading.measured_at <= time_upper
            )
        )
        result = await db.execute(stmt)
        existing = result.scalars().first()
        return existing is not None

    @staticmethod
    async def ingest_reading(db: AsyncSession, user_session_id: str, data: VitalReadingCreate) -> VitalReadingResponse:
        norm_val, norm_unit = RHMDataIngestionService._normalize_unit(data.vital_type, data.value, data.unit)
        quality = RHMDataIngestionService._validate_reading(data.vital_type, norm_val)
        
        is_duplicate = await RHMDataIngestionService._check_dedup(db, user_session_id, data)
        if is_duplicate:
            # We skip insertion if duplicate, maybe just return an empty/fake response or query the existing one
            # To be safe, we'll return the existing one.
            time_lower = data.measured_at - timedelta(seconds=5)
            time_upper = data.measured_at + timedelta(seconds=5)
            stmt = select(RHMVitalReading).where(
                and_(
                RHMVitalReading.user_session_id == user_session_id,
                    RHMVitalReading.vital_type == data.vital_type,
                    RHMVitalReading.measured_at >= time_lower,
                    RHMVitalReading.measured_at <= time_upper
                )
            )
            res = await db.execute(stmt)
            existing = res.scalars().first()
            return VitalReadingResponse.model_validate(existing)
            
        reading = RHMVitalReading(
            user_session_id=user_session_id,
            device_id=data.device_id,
            vital_type=data.vital_type,
            value=norm_val,
            unit=norm_unit,
            measured_at=data.measured_at,
            measurement_quality=quality,
            source=data.source,
            source_metadata=data.source_metadata
        )
        db.add(reading)
        await db.flush()
        
        # Update monitoring state last_seen
        device_name = data.source if data.source else "unknown_device"
        await RHMMonitoringService.update_last_seen(
            db, user_session_id, device_name, "VITAL_READING_INGESTED"
        )
        
        await db.commit()
        await db.refresh(reading)

        from app.services.rhm.threshold_monitor import RHMThresholdMonitor
        await RHMThresholdMonitor.evaluate_reading(db, user_session_id, reading)
        
        return VitalReadingResponse.model_validate(reading)

    @staticmethod
    async def ingest_batch(db: AsyncSession, user_session_id: str, batch: VitalReadingBatchCreate) -> List[VitalReadingResponse]:
        successful_readings = []
        for reading_data in batch.readings:
            try:
                norm_val, norm_unit = RHMDataIngestionService._normalize_unit(reading_data.vital_type, reading_data.value, reading_data.unit)
                quality = RHMDataIngestionService._validate_reading(reading_data.vital_type, norm_val)
                
                if quality == MeasurementQuality.INVALID:
                    continue # Skip invalid ones
                    
                is_duplicate = await RHMDataIngestionService._check_dedup(db, user_session_id, reading_data)
                if is_duplicate:
                    continue
                    
                reading = RHMVitalReading(
                    user_session_id=user_session_id,
                    device_id=reading_data.device_id,
                    vital_type=reading_data.vital_type,
                    value=norm_val,
                    unit=norm_unit,
                    measured_at=reading_data.measured_at,
                    measurement_quality=quality,
                    source=reading_data.source,
                    source_metadata=reading_data.source_metadata
                )
                db.add(reading)
                successful_readings.append(reading)
            except Exception as e:
                logger.error(f"Error ingesting reading: {e}")
                
        await db.flush()
        
        if successful_readings:
            # Update monitoring state last_seen with the last reading's source
            last_reading = batch.readings[-1]
            device_name = last_reading.source if last_reading.source else "unknown_device"
            await RHMMonitoringService.update_last_seen(
                db, user_session_id, device_name, "BATCH_VITAL_READING_INGESTED"
            )
            
        await db.commit()
        
        # Refresh all
        for r in successful_readings:
            await db.refresh(r)

        from app.services.rhm.threshold_monitor import RHMThresholdMonitor
        for reading in successful_readings:
            await RHMThresholdMonitor.evaluate_reading(db, user_session_id, reading)
            
        return [VitalReadingResponse.model_validate(r) for r in successful_readings]
