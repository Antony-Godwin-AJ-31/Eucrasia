from fastapi import APIRouter
from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router
from app.api.v1.patient_session import router as patient_session_router
from app.api.v1.consultations import router as consultations_router
from app.api.v1.cases import router as cases_router
from app.api.v1.practitioners import router as practitioners_router
from app.api.v1.discovery import router as discovery_router
from app.api.v1.pharmacy import router as pharmacy_router
from app.api.v1.virtual_consultations import router as virtual_consultations_router
from app.api.v1.ws import router as ws_router
from app.api.v1.bookings import router as bookings_router
from app.api.v1.reviews import router as reviews_router
from app.api.v1.super_admin import router as super_admin_router

api_router = APIRouter()
api_router.include_router(health_router, prefix="/health", tags=["health"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(patient_session_router, prefix="/session", tags=["session"])
api_router.include_router(consultations_router, prefix="/consultations", tags=["consultations"])
api_router.include_router(cases_router, prefix="/cases", tags=["cases"])
api_router.include_router(practitioners_router, prefix="/practitioners", tags=["practitioners"])
api_router.include_router(discovery_router, prefix="/discovery", tags=["discovery"])
api_router.include_router(pharmacy_router, prefix="/pharmacy", tags=["pharmacy"])
api_router.include_router(virtual_consultations_router, prefix='/virtual-consultations', tags=['virtual-consultations'])
api_router.include_router(ws_router, prefix="/ws", tags=["websocket"])
api_router.include_router(bookings_router, prefix="/bookings", tags=["bookings"])
api_router.include_router(reviews_router, prefix="/reviews", tags=["reviews"])
api_router.include_router(super_admin_router, prefix="/super-admin", tags=["super_admin"])
from app.api.v1.medicines import router as medicines_router
from app.api.v1.delivery_partners import router as delivery_partners_router
from app.api.v1.kyc import router as kyc_router

api_router.include_router(medicines_router, prefix="/medicines", tags=["medicines"])
api_router.include_router(delivery_partners_router, prefix="/delivery-partners", tags=["delivery-partners"])
api_router.include_router(kyc_router, prefix="/kyc", tags=["kyc"])

from app.api.v1.rhm import router as rhm_router
api_router.include_router(rhm_router, prefix="/rhm", tags=["rhm"])

from app.api.v1.rhm_engine import rhm_engine_router
api_router.include_router(rhm_engine_router)

from app.api.v1.rhm_ai import rhm_ai_router
api_router.include_router(rhm_ai_router, prefix="/rhm/ai", tags=["rhm_ai"])

from app.api.v1.rhm_trends import rhm_trends_router
api_router.include_router(rhm_trends_router, prefix="/rhm/trends", tags=["rhm_trends"])

from app.api.v1.rhm_advanced_privacy import rhm_advanced_privacy_router
api_router.include_router(rhm_advanced_privacy_router, prefix="/rhm/privacy", tags=["rhm_privacy"])

from app.api.v1.rhm_admin import rhm_admin_router
api_router.include_router(rhm_admin_router, prefix="/rhm/admin", tags=["rhm_admin"])

from app.api.v1.practitioner_rhm import practitioner_rhm_router
api_router.include_router(practitioner_rhm_router, prefix="/practitioners/patients", tags=["practitioner_rhm"])
