from typing import Any

from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.models.rhm_audit_log import RHMActorType
from app.models.rhm_monitoring_state import RHMMonitoringState
from app.models.rhm_sharing import RHMSharing, ShareType
from app.models.rhm_vital_reading import RHMVitalReading, VitalType
from app.schemas.rhm import SharingCreate, SharingResponse, SharingUpdate
from app.services.rhm.rhm_audit_service import RHMAuditService
from app.services.rhm.monitoring_service import RHMMonitoringService


def _validate_categories(share_type: ShareType, categories: list[str] | None):
    practitioner_only = {"ECG", "AI_SUMMARY", "DETAILED_HISTORY"}
    if share_type == ShareType.CAREGIVER and categories and practitioner_only.intersection(categories):
        raise ValidationError("Caregivers cannot be granted practitioner-only data")


class RHMSharingService:
    @staticmethod
    async def list_sharings(db: AsyncSession, user_session_id: str) -> list[SharingResponse]:
        result = await db.execute(select(RHMSharing).where(
            RHMSharing.user_session_id == user_session_id,
            RHMSharing.is_active.is_(True),
        ))
        return [SharingResponse.model_validate(item) for item in result.scalars().all()]

    @staticmethod
    async def add_sharing(db: AsyncSession, user_session_id: str, data: SharingCreate) -> SharingResponse:
        _validate_categories(data.share_type, data.data_categories)
        sharing = RHMSharing(
            user_session_id=user_session_id,
            share_type=data.share_type,
            recipient_name=data.recipient_name,
            recipient_contact=data.recipient_contact,
            recipient_practitioner_id=data.recipient_practitioner_id,
            data_categories=data.data_categories,
            is_active=True,
        )
        db.add(sharing)
        await db.commit()
        await db.refresh(sharing)
        await RHMAuditService.log_event(db, user_session_id, RHMActorType.USER, "ADD_SHARING", "RHMSharing", str(sharing.id))
        return SharingResponse.model_validate(sharing)

    @staticmethod
    async def update_sharing(db: AsyncSession, user_session_id: str, sharing_id: str, data: SharingUpdate) -> SharingResponse:
        sharing = await db.get(RHMSharing, sharing_id)
        if not sharing or sharing.user_session_id != user_session_id:
            raise NotFoundError("Sharing not found")
        changes = data.model_dump(exclude_unset=True)
        categories = changes.get("data_categories", sharing.data_categories)
        _validate_categories(sharing.share_type, categories)
        for key, value in changes.items():
            setattr(sharing, key, value)
        await db.commit()
        await db.refresh(sharing)
        await RHMAuditService.log_event(db, user_session_id, RHMActorType.USER, "UPDATE_SHARING", "RHMSharing", str(sharing.id))
        return SharingResponse.model_validate(sharing)

    @staticmethod
    async def remove_sharing(db: AsyncSession, user_session_id: str, sharing_id: str) -> None:
        sharing = await db.get(RHMSharing, sharing_id)
        if not sharing or sharing.user_session_id != user_session_id:
            raise NotFoundError("Sharing not found")
        sharing.is_active = False
        await db.commit()
        await RHMAuditService.log_event(db, user_session_id, RHMActorType.USER, "REMOVE_SHARING", "RHMSharing", str(sharing.id))

    @staticmethod
    async def get_authorized_data_for_role(db: AsyncSession, user_session_id: str, accessor_id: str, accessor_type: ShareType) -> dict[str, Any]:
        result = await db.execute(select(RHMSharing).where(and_(
            RHMSharing.user_session_id == user_session_id,
            RHMSharing.recipient_contact == accessor_id,
            RHMSharing.share_type == accessor_type,
            RHMSharing.is_active.is_(True),
        )))
        sharing = result.scalar_one_or_none()
        if not sharing:
            raise AuthorizationError("No active sharing found for this user")
        categories = sharing.data_categories or []
        if accessor_type == ShareType.EMERGENCY_CONTACT:
            state = await RHMMonitoringService.get_or_create_state(db, user_session_id)
            return {"safety_status": state.safety_status.value}
        vital_types = list(VitalType) if "ALL_VITALS" in categories else [vt for vt in VitalType if vt.name in categories or ("BASIC_VITALS" in categories and vt in {VitalType.HEART_RATE, VitalType.BP_SYSTOLIC, VitalType.BP_DIASTOLIC, VitalType.SPO2, VitalType.TEMPERATURE})]
        readings = []
        for vital_type in vital_types:
            rows = await db.execute(select(RHMVitalReading).where(
                RHMVitalReading.user_session_id == user_session_id,
                RHMVitalReading.vital_type == vital_type,
            ).order_by(desc(RHMVitalReading.measured_at)).limit(5 if accessor_type == ShareType.PRACTITIONER else 1))
            readings.extend(rows.scalars().all())
        return {"authorized_vitals" if accessor_type == ShareType.PRACTITIONER else "basic_vitals": readings}
