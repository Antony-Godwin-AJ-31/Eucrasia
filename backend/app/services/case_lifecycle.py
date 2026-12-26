from uuid import UUID
from typing import Optional, Set
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.consultation import Consultation, CaseStatus, ConsultationStatus
from app.services.audit_service import log_audit_event

# Valid state machine transition mappings
VALID_TRANSITIONS: dict[CaseStatus, Set[CaseStatus]] = {
    CaseStatus.NEW: {
        CaseStatus.UNDER_REVIEW,
        CaseStatus.REVIEWED,
        CaseStatus.COMPLETED
    },
    CaseStatus.UNDER_REVIEW: {
        CaseStatus.REVIEWED,
        CaseStatus.FOLLOW_UP_REQUIRED,
        CaseStatus.COMPLETED
    },
    CaseStatus.REVIEWED: {
        CaseStatus.FOLLOW_UP_REQUIRED,
        CaseStatus.COMPLETED,
        CaseStatus.UNDER_REVIEW
    },
    CaseStatus.FOLLOW_UP_REQUIRED: {
        CaseStatus.COMPLETED,
        CaseStatus.UNDER_REVIEW
    },
    CaseStatus.COMPLETED: set()  # Terminal state
}

async def transition_case_status(
    db: AsyncSession,
    consultation: Consultation,
    target_status: CaseStatus,
    practitioner_id: Optional[UUID] = None,
    reason: Optional[str] = None
) -> Consultation:
    """
    Validates and executes a state transition on a consultation case lifecycle.
    Logs an audit event for compliance and traceability.
    """
    current = consultation.case_status
    if current == target_status:
        return consultation

    allowed = VALID_TRANSITIONS.get(current, set())
    if target_status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid case lifecycle transition from '{current.value}' to '{target_status.value}'. Allowed transitions: {[s.value for s in allowed]}"
        )

    consultation.case_status = target_status

    # If completed, also sync ConsultationStatus
    if target_status == CaseStatus.COMPLETED:
        consultation.status = ConsultationStatus.COMPLETED

    await log_audit_event(
        db=db,
        event_type="case_status_transition",
        actor_id=practitioner_id,
        actor_type="practitioner",
        details={
            "consultation_id": str(consultation.id),
            "from_status": current.value,
            "to_status": target_status.value,
            "reason": reason
        }
    )

    await db.commit()
    await db.refresh(consultation)
    return consultation