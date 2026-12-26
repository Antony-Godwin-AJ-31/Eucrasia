import json
from uuid import UUID
from typing import Optional, List
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.virtual_consultation_request import VirtualConsultationRequest, VCRequestStatus
from app.models.patient_session import PatientSession
from app.models.practitioner import Practitioner
from app.schemas.virtual_consultation import (
    VirtualConsultationRequestCreate,
    VirtualConsultationRequestResponse,
    VirtualConsultationRequestListItem,
    VCStatusUpdate
)
from app.schemas.auth import PractitionerResponse
from app.api.v1.consultations import get_patient_session, get_patient_session_optional
from app.services.rbac import require_practitioner
from app.services.virtual_consultation_service import recommend_specialty_from_ai

router = APIRouter()


def _to_response(req: VirtualConsultationRequest) -> dict:
    """Serialize VirtualConsultationRequest to response dict, including practitioner name."""
    data = {
        'id': req.id,
        'consultation_id': req.consultation_id,
        'patient_session_id': req.patient_session_id,
        'requested_specialty': req.requested_specialty,
        'ai_recommended_specialty': req.ai_recommended_specialty,
        'preferred_date': req.preferred_date,
        'preferred_time_window': req.preferred_time_window,
        'status': req.status,
        'assigned_practitioner_id': req.assigned_practitioner_id,
        'assigned_practitioner_name': req.assigned_practitioner.full_name if req.assigned_practitioner else None,
        'assessment_summary': req.assessment_summary,
        'urgency_level': req.urgency_level,
        'created_at': req.created_at,
        'updated_at': req.updated_at,
    }
    return data


@router.post('/', response_model=VirtualConsultationRequestResponse)
async def create_virtual_consultation_request(
    body: VirtualConsultationRequestCreate,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    """Patient creates a virtual consultation request."""
    # Auto-recommend specialty from assessment summary if not provided
    ai_rec = body.ai_recommended_specialty
    if not ai_rec and body.assessment_summary:
        ai_rec = recommend_specialty_from_ai(body.assessment_summary)
    
    req = VirtualConsultationRequest(
        consultation_id=UUID(body.consultation_id),
        patient_session_id=session.id,
        requested_specialty=body.requested_specialty,
        ai_recommended_specialty=ai_rec,
        preferred_date=body.preferred_date,
        preferred_time_window=body.preferred_time_window,
        status=VCRequestStatus.OPEN,
        assessment_summary=body.assessment_summary,
        urgency_level=body.urgency_level,
    )
    db.add(req)
    await db.commit()
    await db.refresh(req, attribute_names=['assigned_practitioner'])
    return _to_response(req)


@router.get('/open', response_model=List[VirtualConsultationRequestListItem])
async def list_open_requests(
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    """Practitioner sees open requests relevant to their specialty."""
    # Get practitioner specialty
    result = await db.execute(select(Practitioner).where(Practitioner.id == current_user.id))
    practitioner = result.scalar_one_or_none()
    if not practitioner:
        raise HTTPException(status_code=404, detail='Practitioner not found')
    
    practitioner_specialty = (practitioner.specialty or '').lower()
    
    # Fetch all OPEN requests
    stmt = select(VirtualConsultationRequest).where(
        VirtualConsultationRequest.status == VCRequestStatus.OPEN
    ).order_by(VirtualConsultationRequest.created_at.asc())
    
    result = await db.execute(stmt)
    all_open = result.scalars().all()
    
    # Filter by specialty match - GP sees everything, specialists see their specialty
    def matches(req: VirtualConsultationRequest) -> bool:
        if not practitioner_specialty or 'general' in practitioner_specialty:
            return True
        requested = req.requested_specialty.lower()
        return practitioner_specialty in requested or requested in practitioner_specialty
    
    filtered = [req for req in all_open if matches(req)]
    
    return [
        VirtualConsultationRequestListItem(
            id=r.id,
            consultation_id=r.consultation_id,
            requested_specialty=r.requested_specialty,
            ai_recommended_specialty=r.ai_recommended_specialty,
            preferred_date=r.preferred_date,
            preferred_time_window=r.preferred_time_window,
            status=r.status,
            assessment_summary=r.assessment_summary,
            urgency_level=r.urgency_level,
            created_at=r.created_at,
        )
        for r in filtered
    ]


@router.get('/my-accepted', response_model=List[VirtualConsultationRequestListItem])
async def list_my_accepted(
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    """Practitioner sees their accepted/in-progress consultations."""
    stmt = select(VirtualConsultationRequest).where(
        VirtualConsultationRequest.assigned_practitioner_id == current_user.id,
        VirtualConsultationRequest.status.in_([
            VCRequestStatus.ACCEPTED,
            VCRequestStatus.IN_PROGRESS,
        ])
    ).order_by(VirtualConsultationRequest.created_at.desc())
    
    result = await db.execute(stmt)
    reqs = result.scalars().all()
    
    return [
        VirtualConsultationRequestListItem(
            id=r.id,
            consultation_id=r.consultation_id,
            requested_specialty=r.requested_specialty,
            ai_recommended_specialty=r.ai_recommended_specialty,
            preferred_date=r.preferred_date,
            preferred_time_window=r.preferred_time_window,
            status=r.status,
            assessment_summary=r.assessment_summary,
            urgency_level=r.urgency_level,
            created_at=r.created_at,
        )
        for r in reqs
    ]


@router.get('/{request_id}', response_model=VirtualConsultationRequestResponse)
async def get_virtual_consultation_request(
    request_id: UUID,
    request: Request,
    session: Optional[PatientSession] = Depends(get_patient_session_optional),
    db: AsyncSession = Depends(get_db)
):
    """Patient or authenticated practitioner retrieves virtual consultation request status."""
    from app.core.security import verify_token

    result = await db.execute(
        select(VirtualConsultationRequest)
        .options(selectinload(VirtualConsultationRequest.assigned_practitioner))
        .where(VirtualConsultationRequest.id == request_id)
    )
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail='Request not found')

    is_owner = session is not None and req.patient_session_id == session.id
    is_prac = False
    if not is_owner:
        token = None
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]
        if not token:
            token = request.cookies.get("practitioner_token") or request.cookies.get("access_token")
        if token:
            try:
                payload = verify_token(token)
                if payload.get("role") in ("PRACTITIONER", "ADMIN", "SUPER_ADMIN"):
                    is_prac = True
            except Exception:
                pass

    if not is_owner and not is_prac:
        raise HTTPException(status_code=403, detail='Access denied')
    return _to_response(req)


@router.post('/{request_id}/claim', response_model=VirtualConsultationRequestResponse)
async def claim_consultation_request(
    request_id: UUID,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    """
    Atomic first-accept-wins claim.
    Uses SELECT FOR UPDATE to prevent two practitioners from both claiming the same request.
    """
    from app.models.consultation import Consultation, CaseStatus

    result = await db.execute(
        select(VirtualConsultationRequest)
        .options(selectinload(VirtualConsultationRequest.assigned_practitioner))
        .where(VirtualConsultationRequest.id == request_id)
        .with_for_update()
    )
    req = result.scalar_one_or_none()
    
    if not req:
        raise HTTPException(status_code=404, detail='Consultation request not found')
    
    if req.status != VCRequestStatus.OPEN:
        raise HTTPException(
            status_code=409,
            detail=f'This consultation has already been {req.status.value.lower()} by another practitioner.'
        )
    
    req.status = VCRequestStatus.ACCEPTED
    req.assigned_practitioner_id = current_user.id
    req.updated_at = datetime.now(timezone.utc)

    # Link underlying Consultation so practitioner can assess & prescribe cleanly
    if req.consultation_id:
        c = await db.get(Consultation, req.consultation_id)
        if c:
            c.assigned_practitioner_id = current_user.id
            c.share_with_practitioner = True
            if c.case_status == CaseStatus.NEW:
                c.case_status = CaseStatus.UNDER_REVIEW
    
    await db.commit()
    await db.refresh(req, attribute_names=['assigned_practitioner'])
    
    return _to_response(req)


@router.patch('/{request_id}/status', response_model=VirtualConsultationRequestResponse)
async def update_request_status(
    request_id: UUID,
    body: VCStatusUpdate,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db)
):
    """Practitioner updates their accepted consultation status."""
    result = await db.execute(
        select(VirtualConsultationRequest)
        .options(selectinload(VirtualConsultationRequest.assigned_practitioner))
        .where(VirtualConsultationRequest.id == request_id)
    )
    req = result.scalar_one_or_none()
    
    if not req:
        raise HTTPException(status_code=404, detail='Request not found')
    if req.assigned_practitioner_id != current_user.id:
        raise HTTPException(status_code=403, detail='You are not assigned to this consultation')
    
    req.status = body.status
    req.updated_at = datetime.now(timezone.utc)
    
    await db.commit()
    await db.refresh(req, attribute_names=['assigned_practitioner'])
    
    return _to_response(req)


@router.delete('/{request_id}', status_code=204)
async def cancel_consultation_request(
    request_id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    """Patient cancels their open request."""
    result = await db.execute(
        select(VirtualConsultationRequest)
        .where(VirtualConsultationRequest.id == request_id)
    )
    req = result.scalar_one_or_none()
    
    if not req:
        raise HTTPException(status_code=404, detail='Request not found')
    if req.patient_session_id != session.id:
        raise HTTPException(status_code=403, detail='Access denied')
    if req.status not in (VCRequestStatus.OPEN,):
        raise HTTPException(status_code=400, detail='Cannot cancel an accepted or completed request')
    
    req.status = VCRequestStatus.CANCELLED
    await db.commit()
