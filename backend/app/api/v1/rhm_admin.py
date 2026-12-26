from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any

from app.db.session import get_db
from app.services.rhm.rhm_admin_service import RHMAdminService

rhm_admin_router = APIRouter()

@rhm_admin_router.get("/audit_logs")
async def get_audit_logs(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    service = RHMAdminService()
    return await service.get_audit_logs(db)

@rhm_admin_router.get("/security_events")
async def detect_incidents(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    service = RHMAdminService()
    return await service.detect_incidents(db)
