import json
import os
import hashlib
from datetime import datetime, timezone
from uuid import UUID
from typing import List, Optional, Dict
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Cookie, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.core.security import verify_token
from app.models.consultation import Consultation, ConsultationStatus, CaseStatus
from app.models.patient_session import PatientSession
from app.models.intake_response import IntakeResponse
from app.models.symptom import Symptom
from app.models.vitals import Vitals
from app.models.medical_report import MedicalReport
from app.models.safety_event import SafetyEvent, SafetyState
from app.models.clinical_assessment import ClinicalAssessment
from app.models.follow_up import FollowUpPlan
from app.models.prescription import Prescription, PrescriptionStatus

from app.schemas.phase2 import IntakeResponseCreate, SymptomCreate, VitalsCreate, ConsultationResponse
from app.schemas.clinical import PatientOutcomeResponse, FollowUpPlanResponse, PrescriptionResponse
from app.services.file_service import FileService
from app.services.ai.ai_service import AIService
from app.services.safety_engine import analyze_safety

router = APIRouter()
ai_service = AIService()


async def get_patient_session(
    eucrasia_session: Optional[str] = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> PatientSession:
    """Resolve the patient session from the httpOnly cookie. Raises 401 if missing/invalid."""
    if not eucrasia_session:
        raise HTTPException(status_code=401, detail="Patient session required")
    token_hash = hashlib.sha256(eucrasia_session.encode()).hexdigest()
    result = await db.execute(
        select(PatientSession).where(
            PatientSession.session_token_hash == token_hash,
            PatientSession.is_active == True
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired patient session")
    return session


async def get_patient_session_optional(
    eucrasia_session: Optional[str] = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> Optional[PatientSession]:
    """Resolve patient session if present without raising 401."""
    if not eucrasia_session:
        return None
    token_hash = hashlib.sha256(eucrasia_session.encode()).hexdigest()
    result = await db.execute(
        select(PatientSession).where(
            PatientSession.session_token_hash == token_hash,
            PatientSession.is_active == True
        )
    )
    return result.scalar_one_or_none()


async def _get_consultation_owned(
    consultation_id: UUID,
    session: PatientSession,
    db: AsyncSession,
) -> Consultation:
    """Get a consultation, raising 404 if not found or 403 if the session doesn't own it."""
    consultation = await db.get(Consultation, consultation_id)
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation not found")
    if consultation.patient_session_id != session.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return consultation


class ReviewPreferenceRequest(BaseModel):
    share_with_practitioner: bool


@router.post("/", response_model=ConsultationResponse)
async def create_consultation(
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    consultation = Consultation(patient_session_id=session.id)
    db.add(consultation)
    await db.commit()
    await db.refresh(consultation)
    return consultation


@router.get("/", response_model=List[ConsultationResponse])
async def list_consultations(
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Consultation).filter(Consultation.patient_session_id == session.id)
    )
    return result.scalars().all()


@router.get("/{id}", response_model=ConsultationResponse)
async def get_consultation(
    id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    return await _get_consultation_owned(id, session, db)


@router.patch("/{id}/review-preference")
async def update_review_preference(
    id: UUID,
    payload: ReviewPreferenceRequest,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    """Linkage 1 (Optional): Patient decides whether to share this assessment with practitioners."""
    consultation = await _get_consultation_owned(id, session, db)
    consultation.share_with_practitioner = payload.share_with_practitioner
    consultation.practitioner_decision_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(consultation)
    return {
        "consultation_id": str(consultation.id),
        "share_with_practitioner": consultation.share_with_practitioner,
        "practitioner_decision_at": consultation.practitioner_decision_at.isoformat() if consultation.practitioner_decision_at else None,
    }


@router.post("/{id}/intake")
async def add_intake(
    id: UUID,
    intake: IntakeResponseCreate,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    await _get_consultation_owned(id, session, db)

    existing = await db.execute(select(IntakeResponse).filter(IntakeResponse.consultation_id == id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Intake already exists")

    intake_resp = IntakeResponse(
        consultation_id=id,
        responses_json=json.dumps(intake.responses)
    )
    db.add(intake_resp)
    await db.commit()
    return {"status": "success"}


@router.post("/{id}/symptoms")
async def add_symptom(
    id: UUID,
    symptom: SymptomCreate,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    await _get_consultation_owned(id, session, db)
    sym = Symptom(
        consultation_id=id,
        name=symptom.name,
        severity=symptom.severity,
        duration_days=symptom.duration_days,
        notes=symptom.notes
    )
    db.add(sym)
    await db.commit()
    return {"status": "success"}


@router.post("/{id}/vitals")
async def add_vitals(
    id: UUID,
    vitals: VitalsCreate,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    await _get_consultation_owned(id, session, db)

    existing = await db.execute(select(Vitals).filter(Vitals.consultation_id == id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Vitals already exist")

    v = Vitals(
        consultation_id=id,
        heart_rate=vitals.heart_rate,
        temperature=vitals.temperature,
        blood_pressure_systolic=vitals.blood_pressure_systolic,
        blood_pressure_diastolic=vitals.blood_pressure_diastolic,
    )
    db.add(v)
    await db.commit()
    return {"status": "success"}


@router.post("/{id}/reports")
async def upload_report(
    id: UUID,
    file: UploadFile = File(...),
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    await _get_consultation_owned(id, session, db)

    file_path = await FileService.save_file(file)

    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    report = MedicalReport(
        consultation_id=id,
        file_name=file.filename,
        file_path=file_path,
        file_size=file_size
    )
    db.add(report)
    await db.commit()
    return {"status": "success", "file_name": file.filename}


class AssessRequest(BaseModel):
    follow_up_answers: Optional[Dict[str, str]] = None


@router.post("/{id}/assess")
async def assess_consultation(
    id: UUID,
    request: Optional[AssessRequest] = None,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    consultation = await db.execute(select(Consultation).options(
        selectinload(Consultation.intake_response),
        selectinload(Consultation.symptoms)
    ).filter(Consultation.id == id))
    c = consultation.scalar_one_or_none()

    if not c:
        raise HTTPException(status_code=404, detail="Consultation not found")
    if c.patient_session_id != session.id:
        raise HTTPException(status_code=403, detail="Access denied")

    intake_data = json.loads(c.intake_response.responses_json) if c.intake_response else {}
    symptoms = [s.name for s in c.symptoms]

    answers = request.follow_up_answers if request else None
    ai_response = await ai_service.process_intake_async(intake_data, symptoms, previous_follow_ups=answers)

    patient_input = json.dumps(intake_data)
    if answers:
        patient_input += " " + json.dumps(answers)
    safety_state = analyze_safety(patient_input, symptoms, ai_response.get("safety_flags", []), ai_response.get("urgency", "NORMAL"))

    event = SafetyEvent(
        consultation_id=id,
        state=safety_state,
        reason=f"AI Urgency: {ai_response.get('urgency')}. AI Flags: {ai_response.get('safety_flags')}. Symptoms: {symptoms}"
    )
    db.add(event)
    await db.commit()

    return {
        "ai_response": ai_response,
        "safety_state": safety_state
    }


@router.get("/{id}/outcome", response_model=PatientOutcomeResponse)
async def get_patient_outcome(
    id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    """
    Patient-safe endpoint: retrieves final clinician decisions, treatment instructions,
    active prescriptions, and follow-up guidance WITHOUT exposing confidential clinician notes.
    """
    stmt = select(Consultation).options(
        selectinload(Consultation.clinical_assessment),
        selectinload(Consultation.follow_up_plan),
        selectinload(Consultation.prescriptions).selectinload(Prescription.items)
    ).where(Consultation.id == id)

    res = await db.execute(stmt)
    c = res.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Consultation not found")
    if c.patient_session_id != session.id:
        raise HTTPException(status_code=403, detail="Access denied")

    diagnostic_summary = None
    patient_instructions = None
    treatment_plan = None
    reviewed_at = None

    if c.clinical_assessment:
        diagnostic_summary = c.clinical_assessment.diagnostic_impression
        patient_instructions = c.clinical_assessment.patient_instructions
        treatment_plan = c.clinical_assessment.treatment_plan
        reviewed_at = c.clinical_assessment.created_at

    active_prescriptions = [rx for rx in c.prescriptions if rx.status == PrescriptionStatus.ACTIVE] if c.prescriptions else []

    return PatientOutcomeResponse(
        consultation_id=c.id,
        case_status=c.case_status,
        reviewed_at=reviewed_at,
        diagnostic_summary=diagnostic_summary,
        patient_instructions=patient_instructions,
        treatment_plan=treatment_plan,
        follow_up=c.follow_up_plan,
        prescriptions=active_prescriptions
    )


@router.get("/{id}/export")
async def export_consultation(
    id: UUID,
    request: Request,
    session: Optional[PatientSession] = Depends(get_patient_session_optional),
    db: AsyncSession = Depends(get_db)
):
    """Export consultation data for the owning patient session or an authorized practitioner."""
    result = await db.execute(select(Consultation).options(
        selectinload(Consultation.intake_response),
        selectinload(Consultation.symptoms),
        selectinload(Consultation.vitals),
        selectinload(Consultation.reports),
        selectinload(Consultation.safety_events),
        selectinload(Consultation.clinical_assessment),
        selectinload(Consultation.follow_up_plan),
        selectinload(Consultation.prescriptions).selectinload(Prescription.items)
    ).filter(Consultation.id == id))
    consultation = result.scalar_one_or_none()
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation not found")

    is_owner = session is not None and consultation.patient_session_id == session.id
    is_authorized_practitioner = False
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
                role = payload.get("role")
                sub = payload.get("sub")
                if role in ("PRACTITIONER", "ADMIN", "SUPER_ADMIN"):
                    if consultation.share_with_practitioner or (sub and str(consultation.assigned_practitioner_id) == str(sub)):
                        is_authorized_practitioner = True
            except Exception:
                pass

    if not is_owner and not is_authorized_practitioner:
        raise HTTPException(status_code=403, detail="Access denied")

    return {
        "id": str(consultation.id),
        "status": consultation.status,
        "case_status": consultation.case_status.value,
        "share_with_practitioner": consultation.share_with_practitioner,
        "assigned_practitioner_id": str(consultation.assigned_practitioner_id) if consultation.assigned_practitioner_id else None,
        "intake_response": json.loads(consultation.intake_response.responses_json) if consultation.intake_response else None,
        "symptoms": [{"name": s.name, "severity": s.severity} for s in consultation.symptoms],
        "vitals": {
            "heart_rate": consultation.vitals.heart_rate,
            "temp": consultation.vitals.temperature,
            "temperature": consultation.vitals.temperature,
            "blood_pressure_systolic": consultation.vitals.blood_pressure_systolic,
            "blood_pressure_diastolic": consultation.vitals.blood_pressure_diastolic,
        } if consultation.vitals else None,
        "reports": [{"file_name": r.file_name} for r in consultation.reports],
        "safety_events": [{"state": e.state, "reason": e.reason} for e in consultation.safety_events],
        "clinical_assessment": {
            "diagnostic_impression": consultation.clinical_assessment.diagnostic_impression,
            "treatment_plan": consultation.clinical_assessment.treatment_plan,
            "patient_instructions": consultation.clinical_assessment.patient_instructions
        } if consultation.clinical_assessment else None,
        "follow_up": {
            "is_required": consultation.follow_up_plan.is_required,
            "timeframe_days": consultation.follow_up_plan.timeframe_days,
            "instructions": consultation.follow_up_plan.instructions
        } if consultation.follow_up_plan else None,
        "prescriptions": [
            {
                "id": str(rx.id),
                "status": rx.status.value,
                "issued_at": rx.issued_at.isoformat(),
                "items": [
                    {
                        "id": str(item.id),
                        "medicine_id": item.medicine_id,
                        "medication_name": item.medication_name,
                        "dosage": item.dosage,
                        "frequency": item.frequency,
                        "duration_days": item.duration_days,
                        "quantity": item.quantity,
                        "instructions": item.instructions
                    } for item in rx.items
                ]
            } for rx in consultation.prescriptions
        ] if consultation.prescriptions else []
    }


@router.delete("/{id}")
async def delete_consultation(
    id: UUID,
    session: PatientSession = Depends(get_patient_session),
    db: AsyncSession = Depends(get_db)
):
    """Delete a consultation and all associated files. Only the owning patient session can delete."""
    result = await db.execute(select(Consultation).options(
        selectinload(Consultation.reports)
    ).filter(Consultation.id == id))
    consultation = result.scalar_one_or_none()
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation not found")
    if consultation.patient_session_id != session.id:
        raise HTTPException(status_code=403, detail="Access denied")

    for report in consultation.reports:
        FileService.delete_file(report.file_path)

    await db.delete(consultation)
    await db.commit()
    return {"status": "success"}
