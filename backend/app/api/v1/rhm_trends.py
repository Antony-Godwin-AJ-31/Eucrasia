from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any

from app.db.session import get_db
from app.services.rhm.rhm_trends_service import RHMTrendsService
from app.api.v1.rhm import get_current_patient_session

rhm_trends_router = APIRouter()

@rhm_trends_router.get("/")
async def get_trends(
    period: str = Query(..., description="The time period for trends"),
    user_session_id: str = Depends(get_current_patient_session),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    service = RHMTrendsService()
    return await service.get_trends(db, user_session_id, period)
