import structlog
from typing import List
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.rhm_consent import RHMConsent, ConsentCategory
from app.models.rhm_audit_log import RHMActorType
from app.schemas.rhm import ConsentCreate, ConsentResponse, ConsentListResponse
from app.core.exceptions import NotFoundError, AuthorizationError
from app.services.rhm.rhm_audit_service import RHMAuditService
from app.services.rhm.monitoring_service import RHMMonitoringService

logger = structlog.get_logger()

class RHMConsentService:
    @staticmethod
    async def get_consents(db: AsyncSession, user_session_id: str) -> ConsentListResponse:
        stmt = select(RHMConsent).where(RHMConsent.user_id == user_session_id)
        result = await db.execute(stmt)
        consents = result.scalars().all()
        return ConsentListResponse(consents=[ConsentResponse.model_validate(c) for c in consents])

    @staticmethod
    async def grant_consent(db: AsyncSession, user_session_id: str, data: ConsentCreate) -> ConsentResponse:
        stmt = select(RHMConsent).where(
            and_(RHMConsent.user_id == user_session_id, RHMConsent.category == data.category)
        )
        result = await db.execute(stmt)
        consent = result.scalar_one_or_none()
        
        now = datetime.now(timezone.utc)
        if not consent:
            consent = RHMConsent(
                user_id=user_session_id,
                category=data.category,
                purpose_description=data.purpose_description,
                is_granted=True,
                granted_at=now,
                revoked_at=None
            )
            db.add(consent)
        else:
            consent.is_granted = True
            consent.granted_at = now
            consent.revoked_at = None
            if data.purpose_description:
                consent.purpose_description = data.purpose_description
                
        await db.flush()
        await db.commit()
        await db.refresh(consent)
        
        await RHMAuditService.log_event(
            db=db,
            actor_id=user_session_id,
            actor_type=RHMActorType.USER,
            action="GRANT_CONSENT",
            resource_type="RHMConsent",
            resource_id=str(consent.id),
            metadata={"category": consent.category.value}
        )
        return ConsentResponse.model_validate(consent)

    @staticmethod
    async def revoke_consent(db: AsyncSession, user_session_id: str, consent_id: str) -> ConsentResponse:
        stmt = select(RHMConsent).where(RHMConsent.id == consent_id)
        result = await db.execute(stmt)
        consent = result.scalar_one_or_none()
        
        if not consent:
            raise NotFoundError(detail="Consent not found")
        if str(consent.user_id) != user_session_id:
            raise AuthorizationError(detail="Not authorized to modify this consent")
            
        consent.is_granted = False
        consent.revoked_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(consent)
        
        await RHMAuditService.log_event(
            db=db,
            actor_id=user_session_id,
            actor_type=RHMActorType.USER,
            action="REVOKE_CONSENT",
            resource_type="RHMConsent",
            resource_id=str(consent.id),
            metadata={"category": consent.category.value}
        )
        
        # Trigger monitoring pause check if critical category
        if consent.category in [ConsentCategory.HEART_RATE, ConsentCategory.BLOOD_PRESSURE, ConsentCategory.SPO2]:
            await RHMMonitoringService.auto_pause_check(db, user_session_id)
            
        return ConsentResponse.model_validate(consent)

    @staticmethod
    async def verify_consent(db: AsyncSession, user_session_id: str, category: ConsentCategory) -> bool:
        stmt = select(RHMConsent).where(
            and_(
                RHMConsent.user_id == user_session_id,
                RHMConsent.category == category,
                RHMConsent.is_granted == True
            )
        )
        result = await db.execute(stmt)
        consent = result.scalar_one_or_none()
        return consent is not None

    @staticmethod
    async def initialize_default_consents(db: AsyncSession, user_session_id: str) -> List[ConsentResponse]:
        purposes = {
            ConsentCategory.HEART_RATE: "Remote health monitoring and alert detection",
            ConsentCategory.BLOOD_PRESSURE: "Blood pressure tracking and hypertension monitoring",
            ConsentCategory.SPO2: "Blood oxygen monitoring and respiratory health tracking",
            ConsentCategory.TEMPERATURE: "Body temperature monitoring and fever detection",
            ConsentCategory.ACTIVITY: "Activity tracking and movement monitoring",
            ConsentCategory.SLEEP: "Sleep pattern analysis and rest quality assessment",
            ConsentCategory.ECG: "Electrocardiogram event detection and heart rhythm monitoring",
            ConsentCategory.LOCATION: "Emergency location assistance when explicitly enabled",
            ConsentCategory.EMERGENCY_ALERTS: "Critical health alert notifications to designated contacts",
            ConsentCategory.CAREGIVER_SHARING: "User-authorized care monitoring by designated caregivers",
            ConsentCategory.PRACTITIONER_SHARING: "User-authorized clinical monitoring by healthcare providers",
            ConsentCategory.AI_SUMMARY: "Generate user-facing health monitoring summary using AI analysis"
        }
        
        created = []
        for cat, purpose in purposes.items():
            stmt = select(RHMConsent).where(
                and_(RHMConsent.user_id == user_session_id, RHMConsent.category == cat)
            )
            result = await db.execute(stmt)
            if not result.scalar_one_or_none():
                consent = RHMConsent(
                    user_id=user_session_id,
                    category=cat,
                    purpose_description=purpose,
                    is_granted=False
                )
                db.add(consent)
                created.append(consent)
                
        if created:
            await db.commit()
            for c in created:
                await db.refresh(c)
                
        return await RHMConsentService.get_consents(db, user_session_id)
