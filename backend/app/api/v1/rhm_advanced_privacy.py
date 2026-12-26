from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.rhm.privacy_service import RHMPrivacyService
from app.schemas.rhm import DataDeletionRequest
from app.api.v1.rhm import get_current_patient_session

rhm_advanced_privacy_router = APIRouter()

@rhm_advanced_privacy_router.get("/export")
async def export_data(
    user_session_id: str = Depends(get_current_patient_session),
    db: AsyncSession = Depends(get_db)
):
    return await RHMPrivacyService.export_health_data(db, user_session_id)

@rhm_advanced_privacy_router.post("/delete")
async def request_deletion(
    request: DataDeletionRequest,
    user_session_id: str = Depends(get_current_patient_session),
    db: AsyncSession = Depends(get_db)
):
    return await RHMPrivacyService.request_data_deletion(db, user_session_id, request)
