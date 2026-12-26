import math
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.models.rhm_vital_reading import RHMVitalReading, VitalType
from app.models.rhm_baseline import RHMBaseline

class RHMBaselineService:
    @staticmethod
    def calculate_baselines(db: Session, user_session_id: str) -> list[RHMBaseline]:
        seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
        
        # Get all readings for the user in the last 7 days
        stmt = (
            select(RHMVitalReading)
            .where(
                RHMVitalReading.user_session_id == user_session_id,
                RHMVitalReading.measured_at >= seven_days_ago
            )
        )
        readings = db.scalars(stmt).all()
        
        # Group by vital_type
        grouped_readings = {}
        for r in readings:
            if r.vital_type not in grouped_readings:
                grouped_readings[r.vital_type] = []
            grouped_readings[r.vital_type].append(r.value)
            
        baselines = []
        for vital_type, values in grouped_readings.items():
            if len(values) > 20:
                mean = sum(values) / len(values)
                variance = sum((x - mean) ** 2 for x in values) / len(values)
                
                baseline = RHMBaseline(
                    user_session_id=user_session_id,
                    vital_type=vital_type.value,
                    baseline_value=mean,
                    variance=variance,
                    data_points_used=len(values),
                    calculated_at=datetime.now(timezone.utc)
                )
                db.add(baseline)
                baselines.append(baseline)
                
        db.commit()
        for b in baselines:
            db.refresh(b)
            
        return baselines
