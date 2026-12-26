from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any

from app.db.session import get_db
from app.services.rhm.rhm_ai_service import RHMAIService
from app.api.v1.rhm import get_current_patient_session

rhm_ai_router = APIRouter()

@rhm_ai_router.get("/summary/daily")
async def get_daily_summary(
    user_session_id: str = Depends(get_current_patient_session),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    service = RHMAIService()
    return await service.generate_daily_summary(db, user_session_id)
