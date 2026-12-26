import json
import os
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.schemas.auth import PractitionerResponse
from app.schemas.practitioner import CaseListItem, CaseStatusUpdate, NoteCreate, NoteResponse
from app.schemas.clinical import (
    ClinicalAssessmentCreate, ClinicalAssessmentResponse,
    FollowUpPlanCreate, FollowUpPlanResponse,
    PrescriptionCreate, PrescriptionResponse, PrescriptionStatusUpdate,
    CompleteCaseRequest
)
from app.services.rbac import require_practitioner, require_case_access
from app.services.case_lifecycle import transition_case_status
from app.services.prescription_service import create_prescription
from app.services.audit_service import log_audit_event

from app.models.consultation import Consultation, CaseStatus
from app.models.practitioner_note import PractitionerNote
from app.models.medical_report import MedicalReport
from app.models.clinical_assessment import ClinicalAssessment
from app.models.follow_up import FollowUpPlan
from app.models.prescription import Prescription, PrescriptionStatus
from app.models.medicine_order import MedicineOrder

router = APIRouter()

@router.get("/", response_model=list[CaseListItem])
async def list_cases(
    status: CaseStatus | None = Query(None),
    urgency: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    stmt = (
        select(Consultation)
        .options(
            selectinload(Consultation.intake_response),
            selectinload(Consultation.safety_events)
        )
        .where(Consultation.share_with_practitioner == True)
        .order_by(Consultation.updated_at.desc())
    )
    if status:
        stmt = stmt.where(Consultation.case_status == status)
        
    result = await db.execute(stmt)
    consultations = result.scalars().all()
    
    items = []
    for c in consultations:
        primary_concern = None
        c_urgency = None
        if c.intake_response and c.intake_response.responses_json:
            try:
                rj = json.loads(c.intake_response.responses_json)
                primary_concern = rj.get("reason") or rj.get("primary_concern")
                c_urgency = rj.get("urgency")
            except Exception:
                pass
                
        if urgency and c_urgency != urgency:
            continue
            
        latest_safety = None
        if c.safety_events:
            state_val = sorted(c.safety_events, key=lambda x: x.created_at, reverse=True)[0].state
            latest_safety = state_val.value if hasattr(state_val, 'value') else state_val
            
        items.append(CaseListItem(
            id=c.id,
            case_status=c.case_status,
            primary_concern=primary_concern,
            urgency=c_urgency or (latest_safety if latest_safety != "NORMAL" else "NORMAL"),
            safety_state=latest_safety,
            assigned_practitioner_id=c.assigned_practitioner_id,
            share_with_practitioner=c.share_with_practitioner,
            created_at=c.created_at,
            updated_at=c.updated_at
        ))
    return items

@router.post("/{case_id}/claim")
async def claim_case(
    case_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    """Linkage 1: Practitioner explicitly claims an opted-in case so clinical writes pass RBAC."""
    c = await db.get(Consultation, case_id)
    if not c:
        raise HTTPException(status_code=404, detail="Case not found")
    if not c.share_with_practitioner and current_user.role not in ("ADMIN", "SUPER_ADMIN"):
        raise HTTPException(status_code=403, detail="Patient opted out of practitioner review for this assessment")
    if c.assigned_practitioner_id and str(c.assigned_practitioner_id) != str(current_user.id):
        if current_user.role not in ("ADMIN", "SUPER_ADMIN"):
            raise HTTPException(status_code=409, detail="This case has already been claimed by another practitioner")

    c.assigned_practitioner_id = current_user.id
    if c.case_status == CaseStatus.NEW:
        c.case_status = CaseStatus.UNDER_REVIEW

    await log_audit_event(
        db=db,
        event_type="case_claimed",
        actor_id=current_user.id,
        actor_type="practitioner",
        ip_address=request.client.host if request.client else None,
        details={"consultation_id": str(case_id)}
    )
    await db.commit()
    await db.refresh(c)
    return {
        "status": "claimed",
        "case_id": str(c.id),
        "assigned_practitioner_id": str(c.assigned_practitioner_id),
        "case_status": c.case_status.value,
    }

@router.get("/{case_id}")
async def get_case_detail(
    case_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    stmt = select(Consultation).options(
        selectinload(Consultation.intake_response),
        selectinload(Consultation.symptoms),
        selectinload(Consultation.vitals),
        selectinload(Consultation.reports),
        selectinload(Consultation.safety_events),
        selectinload(Consultation.practitioner_notes),
        selectinload(Consultation.clinical_assessment),
        selectinload(Consultation.follow_up_plan),
        selectinload(Consultation.prescriptions).selectinload(Prescription.items)
    ).where(Consultation.id == case_id)
    
    result = await db.execute(stmt)
    c = result.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Case not found")
        
    notes = [n for n in c.practitioner_notes if n.author_id == current_user.id or not n.is_private]

    # Parse intake JSON for clean response
    intake_data = {}
    if c.intake_response and c.intake_response.responses_json:
        try:
            intake_data = json.loads(c.intake_response.responses_json)
        except Exception:
            pass

    # Log audit event for case access
    await log_audit_event(
        db=db,
        event_type="case_viewed",
        actor_id=current_user.id,
        actor_type="practitioner",
        ip_address=request.client.host if request.client else None,
        details={"consultation_id": str(case_id)}
    )
    await db.commit()

    # Fetch linked medicine orders for this case's prescriptions (Linkage 2 -> 5 visibility)
    rx_ids = [rx.id for rx in (c.prescriptions or [])]
    rx_orders = []
    if rx_ids:
        orders_res = await db.execute(
            select(MedicineOrder).where(MedicineOrder.prescription_id.in_(rx_ids)).order_by(MedicineOrder.created_at.desc())
        )
        for o in orders_res.scalars().all():
            rx_orders.append({
                "order_id": str(o.id),
                "prescription_id": str(o.prescription_id) if o.prescription_id else None,
                "status": o.status.value,
                "pharmacy_name": o.pharmacy_name,
                "delivery_partner_id": str(o.delivery_partner_id) if o.delivery_partner_id else None,
                "estimated_delivery_at": o.estimated_delivery_at.isoformat() if o.estimated_delivery_at else None,
            })

    return {
        "id": c.id,
        "status": c.status,
        "case_status": c.case_status,
        "assigned_practitioner_id": str(c.assigned_practitioner_id) if c.assigned_practitioner_id else None,
        "share_with_practitioner": c.share_with_practitioner,
        "created_at": c.created_at,
        "updated_at": c.updated_at,
        "patient_data": {
            "intake_response": intake_data,
            "symptoms": c.symptoms,
            "vitals": c.vitals,
            "reports": c.reports
        },
        "ai_data": {
            "safety_events": c.safety_events
        },
        "clinical_assessment": c.clinical_assessment,
        "follow_up_plan": c.follow_up_plan,
        "prescriptions": c.prescriptions,
        "prescription_orders": rx_orders,
        "practitioner_data": {
            "notes": notes
        }
    }

@router.patch("/{case_id}/status")
async def update_case_status(
    case_id: UUID,
    update: CaseStatusUpdate,
    c: Consultation = Depends(require_case_access),
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    consultation = await transition_case_status(
        db=db,
        consultation=c,
        target_status=update.case_status,
        practitioner_id=current_user.id,
        reason="Manual status update by clinician"
    )
    return {"message": "Status updated successfully", "case_status": consultation.case_status.value}

# --- Clinical Assessment ---
@router.post("/{case_id}/assessment", response_model=ClinicalAssessmentResponse, status_code=200)
async def save_clinical_assessment(
    case_id: UUID,
    payload: ClinicalAssessmentCreate,
    c: Consultation = Depends(require_case_access),
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    stmt = select(ClinicalAssessment).where(ClinicalAssessment.consultation_id == case_id)
    res = await db.execute(stmt)
    assessment = res.scalar_one_or_none()

    if assessment:
        assessment.diagnostic_impression = payload.diagnostic_impression
        assessment.clinical_observations = payload.clinical_observations
        assessment.treatment_plan = payload.treatment_plan
        assessment.patient_instructions = payload.patient_instructions
        assessment.ai_alignment = payload.ai_alignment
        assessment.ai_override_rationale = payload.ai_override_rationale
        assessment.practitioner_id = current_user.id
    else:
        assessment = ClinicalAssessment(
            consultation_id=case_id,
            practitioner_id=current_user.id,
            diagnostic_impression=payload.diagnostic_impression,
            clinical_observations=payload.clinical_observations,
            treatment_plan=payload.treatment_plan,
            patient_instructions=payload.patient_instructions,
            ai_alignment=payload.ai_alignment,
            ai_override_rationale=payload.ai_override_rationale
        )
        db.add(assessment)

    # Transition to REVIEWED if in NEW or UNDER_REVIEW
    if c.case_status in (CaseStatus.NEW, CaseStatus.UNDER_REVIEW):
        c.case_status = CaseStatus.REVIEWED

    await log_audit_event(
        db=db,
        event_type="clinical_assessment_saved",
        actor_id=current_user.id,
        actor_type="practitioner",
        details={
            "consultation_id": str(case_id),
            "ai_alignment": payload.ai_alignment.value
        }
    )

    await db.commit()
    await db.refresh(assessment)
    return assessment

@router.get("/{case_id}/assessment", response_model=ClinicalAssessmentResponse | None)
async def get_clinical_assessment(
    case_id: UUID,
    c: Consultation = Depends(require_case_access),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(ClinicalAssessment).where(ClinicalAssessment.consultation_id == case_id)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()

# --- Follow-Up Plan ---
@router.post("/{case_id}/follow-up", response_model=FollowUpPlanResponse, status_code=200)
async def save_follow_up_plan(
    case_id: UUID,
    payload: FollowUpPlanCreate,
    c: Consultation = Depends(require_case_access),
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    stmt = select(FollowUpPlan).where(FollowUpPlan.consultation_id == case_id)
    res = await db.execute(stmt)
    plan = res.scalar_one_or_none()

    if plan:
        plan.is_required = payload.is_required
        plan.timeframe_days = payload.timeframe_days
        plan.recommended_date = payload.recommended_date
        plan.reason = payload.reason
        plan.instructions = payload.instructions
    else:
        plan = FollowUpPlan(
            consultation_id=case_id,
            is_required=payload.is_required,
            timeframe_days=payload.timeframe_days,
            recommended_date=payload.recommended_date,
            reason=payload.reason,
            instructions=payload.instructions
        )
        db.add(plan)

    if payload.is_required and c.case_status != CaseStatus.COMPLETED:
        c.case_status = CaseStatus.FOLLOW_UP_REQUIRED

    await log_audit_event(
        db=db,
        event_type="follow_up_plan_saved",
        actor_id=current_user.id,
        actor_type="practitioner",
        details={"consultation_id": str(case_id), "is_required": payload.is_required}
    )

    await db.commit()
    await db.refresh(plan)
    return plan

# --- Prescriptions ---
@router.post("/{case_id}/prescriptions", response_model=PrescriptionResponse, status_code=201)
async def create_case_prescription(
    case_id: UUID,
    payload: PrescriptionCreate,
    c: Consultation = Depends(require_case_access),
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    return await create_prescription(
        db=db,
        consultation_id=case_id,
        practitioner_id=current_user.id,
        payload=payload
    )

@router.get("/{case_id}/prescriptions", response_model=list[PrescriptionResponse])
async def list_case_prescriptions(
    case_id: UUID,
    c: Consultation = Depends(require_case_access),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Prescription).options(selectinload(Prescription.items)).where(Prescription.consultation_id == case_id)
    res = await db.execute(stmt)
    return res.scalars().all()

@router.patch("/{case_id}/prescriptions/{rx_id}/status")
async def update_prescription_status(
    case_id: UUID,
    rx_id: UUID,
    payload: PrescriptionStatusUpdate,
    c: Consultation = Depends(require_case_access),
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    stmt = select(Prescription).where(Prescription.id == rx_id, Prescription.consultation_id == case_id)
    res = await db.execute(stmt)
    rx = res.scalar_one_or_none()
    if not rx:
        raise HTTPException(status_code=404, detail="Prescription not found")

    rx.status = payload.status
    await log_audit_event(
        db=db,
        event_type="prescription_status_updated",
        actor_id=current_user.id,
        actor_type="practitioner",
        details={"prescription_id": str(rx_id), "status": payload.status.value}
    )
    await db.commit()
    return {"message": "Prescription status updated", "status": rx.status.value}

# --- Case Completion ---
@router.post("/{case_id}/complete")
async def complete_case(
    case_id: UUID,
    payload: CompleteCaseRequest,
    c: Consultation = Depends(require_case_access),
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    # Ensure clinical assessment is present before completion
    stmt = select(ClinicalAssessment).where(ClinicalAssessment.consultation_id == case_id)
    res = await db.execute(stmt)
    if not res.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Cannot complete consultation without recording a Clinical Assessment.")

    consultation = await transition_case_status(
        db=db,
        consultation=c,
        target_status=CaseStatus.COMPLETED,
        practitioner_id=current_user.id,
        reason=payload.final_notes or "Consultation clinical review finalized"
    )
    return {"message": "Consultation successfully completed", "case_status": consultation.case_status.value}

# --- Practitioner Notes ---
@router.post("/{case_id}/notes", response_model=NoteResponse, status_code=201)
async def create_note(
    case_id: UUID,
    note: NoteCreate,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    c_res = await db.execute(select(Consultation).where(Consultation.id == case_id))
    if not c_res.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Case not found")
        
    new_note = PractitionerNote(
        consultation_id=case_id,
        author_id=current_user.id,
        note_text=note.note_text,
        is_private=note.is_private
    )
    db.add(new_note)
    await db.commit()
    await db.refresh(new_note)
    return new_note

@router.get("/{case_id}/notes", response_model=list[NoteResponse])
async def list_notes(
    case_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    stmt = select(PractitionerNote).where(
        PractitionerNote.consultation_id == case_id,
        PractitionerNote.author_id == current_user.id
    )
    result = await db.execute(stmt)
    return result.scalars().all()

@router.get("/{case_id}/reports/{report_id}/download")
async def download_report(
    case_id: UUID,
    report_id: UUID,
    request: Request,
    c: Consultation = Depends(require_case_access),
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_practitioner)
):
    stmt = select(MedicalReport).where(
        MedicalReport.id == report_id,
        MedicalReport.consultation_id == case_id
    )
    res = await db.execute(stmt)
    report = res.scalar_one_or_none()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    if not os.path.exists(report.file_path):
        raise HTTPException(status_code=404, detail="File not found on disk")

    await log_audit_event(
        db=db,
        event_type="medical_report_downloaded",
        actor_id=current_user.id,
        actor_type="practitioner",
        ip_address=request.client.host if request.client else None,
        details={"consultation_id": str(case_id), "report_id": str(report_id)}
    )
    await db.commit()
        
    return FileResponse(report.file_path, filename=report.file_name)