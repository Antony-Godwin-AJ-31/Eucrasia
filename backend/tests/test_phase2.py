import pytest
import io
from fastapi import UploadFile
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.main import app
from app.services.safety_engine import analyze_safety, SafetyState
from app.services.file_service import FileService

def test_safety_engine_normal():
    state = analyze_safety("I have a headache", ["headache"], [], "NORMAL")
    assert state == SafetyState.NORMAL

def test_safety_engine_emergency():
    state = analyze_safety("I have severe chest pain", ["chest pain"], [], "NORMAL")
    assert state == SafetyState.EMERGENCY
    
    state2 = analyze_safety("I feel fine", [], [], "EMERGENCY")
    assert state2 == SafetyState.EMERGENCY

def test_safety_engine_crisis():
    state = analyze_safety("I want to harm myself", ["hopeless"], [], "NORMAL")
    assert state == SafetyState.CRISIS
    
    state2 = analyze_safety("I feel sad", [], ["self-harm risk detected"], "NORMAL")
    assert state2 == SafetyState.CRISIS

@pytest.mark.asyncio
async def test_file_upload_validation():
    # Test valid PDF
    pdf_content = b"%PDF-1.4 mock content"
    file = UploadFile(filename="test.pdf", file=io.BytesIO(pdf_content), headers={"content-type": "application/pdf"})
    
    path = await FileService.upload_pdf(file)
    assert path.endswith(".pdf")
    FileService.delete_file(path)
    
    # Test invalid type
    txt_content = b"just some text"
    file_txt = UploadFile(filename="test.txt", file=io.BytesIO(txt_content), headers={"content-type": "text/plain"})
    
    with pytest.raises(Exception) as excinfo:
        await FileService.upload_pdf(file_txt)
    assert "Only PDF" in str(excinfo.value)
    
    # Test size limit (simulate large file)
    large_content = b"0" * (6 * 1024 * 1024)
    file_large = UploadFile(filename="large.pdf", file=io.BytesIO(large_content), headers={"content-type": "application/pdf"})
    
    with pytest.raises(Exception) as excinfo2:
        await FileService.upload_pdf(file_large)
    assert "exceeds 5MB" in str(excinfo2.value)

@pytest.mark.asyncio
async def test_consultation_endpoints(async_client):
    # 0. Initialize a patient session (required after IDOR fix)
    init_resp = await async_client.post("/api/v1/session/init", json={"locale": "en"})
    assert init_resp.status_code == 200
    session_cookie = init_resp.cookies.get("eucrasia_session")
    assert session_cookie is not None
    cookies = {"eucrasia_session": session_cookie}

    # 1. Create Consultation
    resp = await async_client.post("/api/v1/consultations/", cookies=cookies)
    assert resp.status_code == 200
    c_id = resp.json()["id"]

    # 2. Add Intake
    resp2 = await async_client.post(f"/api/v1/consultations/{c_id}/intake", json={"responses": {"q1": "chest pain"}}, cookies=cookies)
    assert resp2.status_code == 200

    # 3. Add Symptoms
    resp3 = await async_client.post(f"/api/v1/consultations/{c_id}/symptoms", json={"name": "chest pain", "severity": 8}, cookies=cookies)
    assert resp3.status_code == 200

    # 4. Assess
    resp4 = await async_client.post(f"/api/v1/consultations/{c_id}/assess", cookies=cookies)
    assert resp4.status_code == 200
    assert resp4.json()["safety_state"] == "EMERGENCY"

    # 5. Export
    resp5 = await async_client.get(f"/api/v1/consultations/{c_id}/export", cookies=cookies)
    assert resp5.status_code == 200
    data = resp5.json()
    assert data["id"] == c_id
    assert len(data["symptoms"]) == 1
    assert data["safety_events"][0]["state"] == "EMERGENCY"

    # 6. Delete
    resp6 = await async_client.delete(f"/api/v1/consultations/{c_id}", cookies=cookies)
    assert resp6.status_code == 200

