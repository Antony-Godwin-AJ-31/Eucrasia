import structlog
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.rhm_vital_reading import RHMVitalReading

logger = structlog.get_logger(__name__)

class RHMTrendsService:
    async def get_trends(self, db: AsyncSession, user_session_id: str, period: str) -> dict:
        now = datetime.now(timezone.utc)
        if period == "24h":
            delta = timedelta(hours=24)
        elif period == "7d":
            delta = timedelta(days=7)
        elif period == "30d":
            delta = timedelta(days=30)
        else:
            delta = timedelta(hours=24) # default
            
        start_time = now - delta
        
        stmt = select(RHMVitalReading).where(
            RHMVitalReading.user_session_id == user_session_id,
            RHMVitalReading.measured_at >= start_time
        )
        res = await db.execute(stmt)
        vitals = res.scalars().all()
        
        grouped = {}
        for v in vitals:
            # Using value of enum as key
            key = v.vital_type.value if hasattr(v.vital_type, "value") else str(v.vital_type)
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(v)
            
        trends = {}
        for v_type, readings in grouped.items():
            values = [r.value for r in readings if isinstance(r.value, (int, float))]
            if values:
                trends[v_type] = {
                    "avg": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                    "count": len(values)
                }
                
        # Identify periods with missing data
        # For simplicity, check if we have vitals spanning at least 50% of the requested period
        missing_data = False
        if vitals:
            timestamps = sorted([v.measured_at for v in vitals])
            actual_span = (timestamps[-1] - timestamps[0]).total_seconds()
            expected_span = delta.total_seconds()
            if actual_span < (expected_span * 0.5):
                missing_data = True
        else:
            missing_data = True
            
        return {
            "period": period,
            "trends": trends,
            "missing_data": missing_data
        }
