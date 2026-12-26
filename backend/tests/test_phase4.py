import pytest
import pytest_asyncio
from uuid import UUID, uuid4
from httpx import AsyncClient
from app.models.consultation import Consultation, CaseStatus, ConsultationStatus
from app.models.clinical_assessment import AIAlignment
from app.models.prescription import PrescriptionStatus
from app.models.patient_session import PatientSession
from app.models.practitioner import Practitioner
from app.core.security import create_access_token
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.audit_event import AuditEvent
from datetime import datetime, timezone, timedelta

@pytest_asyncio.fixture
async def sample_practitioner_token(sample_practitioner: Practitioner) -> str:
    return create_access_token(subject=str(sample_practitioner.id), role=sample_practitioner.role.value)

@pytest_asyncio.fixture
async def setup_case(test_db: AsyncSession, sample_practitioner: Practitioner):
    import hashlib
    raw_token = "phase4_test_session_token_fixed"
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    session = PatientSession(
        session_token_hash=token_hash,
        locale="en",
        expires_at=datetime.now(timezone.utc) + timedelta(days=1)
    )
    test_db.add(session)
    await test_db.flush()

    consultation = Consultation(
        patient_session_id=session.id,
        status=ConsultationStatus.IN_PROGRESS,
        case_status=CaseStatus.NEW,
        assigned_practitioner_id=sample_practitioner.id
    )
    test_db.add(consultation)
    await test_db.commit()
    await test_db.refresh(consultation)
    # Attach the raw token so tests can use it as the session cookie
    consultation._test_session_cookie = raw_token
    return consultation

@pytest.mark.asyncio
async def test_case_lifecycle_state_machine(async_client: AsyncClient, setup_case, sample_practitioner_token):
    headers = {"Authorization": f"Bearer {sample_practitioner_token}"}
    case_id = str(setup_case.id)

    # Valid transition: NEW -> UNDER_REVIEW
    resp = await async_client.patch(f"/api/v1/cases/{case_id}/status", json={"case_status": "under_review"}, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["case_status"] == "under_review"

    # Valid transition: UNDER_REVIEW -> REVIEWED
    resp = await async_client.patch(f"/api/v1/cases/{case_id}/status", json={"case_status": "reviewed"}, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["case_status"] == "reviewed"

    # Invalid transition: REVIEWED -> NEW (should fail with 400)
    resp = await async_client.patch(f"/api/v1/cases/{case_id}/status", json={"case_status": "new"}, headers=headers)
    assert resp.status_code == 400
    assert "Invalid case lifecycle transition" in resp.json()["detail"]

@pytest.mark.asyncio
async def test_clinical_assessment_and_ai_override(async_client: AsyncClient, setup_case, sample_practitioner_token, test_db: AsyncSession):
    headers = {"Authorization": f"Bearer {sample_practitioner_token}"}
    case_id = str(setup_case.id)

    assessment_payload = {
        "diagnostic_impression": "Acute Bacterial Bronchitis",
        "clinical_observations": "Bilateral wheezing, no stridor, afebrile.",
        "treatment_plan": "Amoxicillin 500mg TDS for 7 days. Hydration and rest.",
        "patient_instructions": "Take medication after food. Rest and drink fluids. Seek immediate ER if breathing worsens.",
        "ai_alignment": "modified",
        "ai_override_rationale": "AI recommended routine viral care, but clinical chest examination indicated secondary bacterial involvement."
    }

    # Save assessment
    resp = await async_client.post(f"/api/v1/cases/{case_id}/assessment", json=assessment_payload, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["diagnostic_impression"] == "Acute Bacterial Bronchitis"
    assert data["ai_alignment"] == "modified"
    assert data["ai_override_rationale"] is not None

    # Fetch assessment
    get_resp = await async_client.get(f"/api/v1/cases/{case_id}/assessment", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["diagnostic_impression"] == "Acute Bacterial Bronchitis"

    # Verify audit event was logged
    audit_res = await test_db.execute(select(AuditEvent).where(AuditEvent.event_type == "clinical_assessment_saved"))
    audit_event = audit_res.scalars().first()
    assert audit_event is not None
    assert audit_event.details["ai_alignment"] == "modified"

@pytest.mark.asyncio
async def test_prescription_creation_and_validation(async_client: AsyncClient, setup_case, sample_practitioner_token):
    headers = {"Authorization": f"Bearer {sample_practitioner_token}"}
    case_id = str(setup_case.id)

    # 1. Invalid prescription: quantity <= 0
    invalid_payload = {
        "items": [
            {
                "medication_name": "Amoxicillin",
                "dosage": "500mg",
                "frequency": "Three times daily",
                "duration_days": 7,
                "quantity": 0,
                "instructions": "After food"
            }
        ]
    }
    resp = await async_client.post(f"/api/v1/cases/{case_id}/prescriptions", json=invalid_payload, headers=headers)
    assert resp.status_code in (400, 422)

    # 2. Valid prescription
    valid_payload = {
        "notes": "Standard antibiotic course",
        "validity_days": 30,
        "items": [
            {
                "medication_name": "Amoxicillin",
                "dosage": "500mg",
                "frequency": "Three times daily",
                "duration_days": 7,
                "quantity": 21,
                "instructions": "Take after meals with plenty of water"
            },
            {
                "medication_name": "Paracetamol",
                "dosage": "650mg",
                "frequency": "As needed for pain/fever (max 4 per day)",
                "duration_days": 5,
                "quantity": 10,
                "instructions": "For fever only"
            }
        ]
    }
    create_resp = await async_client.post(f"/api/v1/cases/{case_id}/prescriptions", json=valid_payload, headers=headers)
    assert create_resp.status_code == 201
    rx_data = create_resp.json()
    assert rx_data["status"] == "active"
    assert len(rx_data["items"]) == 2

    # 3. List prescriptions
    list_resp = await async_client.get(f"/api/v1/cases/{case_id}/prescriptions", headers=headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1

@pytest.mark.asyncio
async def test_follow_up_and_case_completion(async_client: AsyncClient, setup_case, sample_practitioner_token):
    headers = {"Authorization": f"Bearer {sample_practitioner_token}"}
    case_id = str(setup_case.id)

    # Add assessment first (required before completion)
    await async_client.post(f"/api/v1/cases/{case_id}/assessment", json={
        "diagnostic_impression": "Tension Headache",
        "treatment_plan": "Hydration, stress reduction, sleep hygiene.",
        "patient_instructions": "Rest in a quiet, dark room. Take prescribed analgesics if severe.",
        "ai_alignment": "accepted"
    }, headers=headers)

    # Add follow up plan
    follow_up_payload = {
        "is_required": True,
        "timeframe_days": 7,
        "reason": "Re-evaluate headache frequency and pain severity",
        "instructions": "Log headache frequency in symptom tracker daily"
    }
    fu_resp = await async_client.post(f"/api/v1/cases/{case_id}/follow-up", json=follow_up_payload, headers=headers)
    assert fu_resp.status_code == 200
    assert fu_resp.json()["timeframe_days"] == 7

    # Complete case
    complete_resp = await async_client.post(f"/api/v1/cases/{case_id}/complete", json={"final_notes": "Patient advised on lifestyle plan"}, headers=headers)
    assert complete_resp.status_code == 200
    assert complete_resp.json()["case_status"] == "completed"

@pytest.mark.asyncio
async def test_patient_facing_outcome_isolation(async_client: AsyncClient, setup_case, sample_practitioner_token):
    headers = {"Authorization": f"Bearer {sample_practitioner_token}"}
    case_id = str(setup_case.id)
    patient_cookie = {"eucrasia_session": setup_case._test_session_cookie}

    # Clinician adds a private note
    await async_client.post(f"/api/v1/cases/{case_id}/notes", json={
        "note_text": "Confidential internal clinician impression - suspect somatic overlay.",
        "is_private": True
    }, headers=headers)

    # Clinician saves assessment & prescription
    await async_client.post(f"/api/v1/cases/{case_id}/assessment", json={
        "diagnostic_impression": "Musculoskeletal Strain",
        "treatment_plan": "Heat application and gentle stretching.",
        "patient_instructions": "Apply warm compress 3 times daily. Avoid heavy lifting.",
        "ai_alignment": "accepted"
    }, headers=headers)

    # Patient requests outcome using their own session cookie
    outcome_resp = await async_client.get(
        f"/api/v1/consultations/{case_id}/outcome",
        cookies=patient_cookie
    )
    assert outcome_resp.status_code == 200
    outcome = outcome_resp.json()

    assert outcome["diagnostic_summary"] == "Musculoskeletal Strain"
    assert outcome["patient_instructions"] == "Apply warm compress 3 times daily. Avoid heavy lifting."
    # Ensure private clinician notes are NOT in patient outcome payload
    assert "Confidential internal clinician impression" not in str(outcome)

    # IDOR check: a different patient session must not access this consultation
    other_init = await async_client.post("/api/v1/session/init", json={"locale": "en"})
    other_cookie = {"eucrasia_session": other_init.cookies.get("eucrasia_session")}
    idor_resp = await async_client.get(
        f"/api/v1/consultations/{case_id}/outcome",
        cookies=other_cookie
    )
    assert idor_resp.status_code == 403, "IDOR: another session must not access a different patient's outcome"