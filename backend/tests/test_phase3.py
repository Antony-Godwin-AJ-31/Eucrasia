import pytest
from httpx import AsyncClient
from app.models.patient_session import PatientSession
from app.models.consultation import Consultation
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone, timedelta

@pytest.mark.asyncio
async def test_register_success(async_client: AsyncClient):
    resp = await async_client.post("/api/v1/auth/register", json={
        "email": "newdoc@eucrasia-test.com",
        "password": "Password123!",
        "full_name": "New Doctor",
        "specialty": "Cardiology"
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "newdoc@eucrasia-test.com"
    assert "id" in data
    assert "hashed_password" not in data

@pytest.mark.asyncio
async def test_register_duplicate_email(async_client: AsyncClient, sample_practitioner):
    resp = await async_client.post("/api/v1/auth/register", json={
        "email": "test@eucrasia.com",
        "password": "Password123!",
        "full_name": "New Doctor",
        "specialty": "Cardiology"
    })
    assert resp.status_code == 400

@pytest.mark.asyncio
async def test_protected_without_token(async_client: AsyncClient):
    resp = await async_client.get("/api/v1/cases/")
    assert resp.status_code == 401

@pytest.mark.asyncio
async def test_protected_with_token(async_client: AsyncClient, sample_practitioner):
    resp = await async_client.post("/api/v1/auth/login", json={
        "email": "test@eucrasia.com",
        "password": "password123"
    })
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    
    resp_cases = await async_client.get("/api/v1/cases/", headers={"Authorization": f"Bearer {token}"})
    assert resp_cases.status_code == 200
    assert isinstance(resp_cases.json(), list)

@pytest.mark.asyncio
async def test_get_practitioner_profile(async_client: AsyncClient, sample_practitioner):
    resp = await async_client.post("/api/v1/auth/login", json={
        "email": "test@eucrasia.com",
        "password": "password123"
    })
    token = resp.json()["access_token"]
    
    resp_profile = await async_client.get("/api/v1/practitioners/me", headers={"Authorization": f"Bearer {token}"})
    assert resp_profile.status_code == 200
    data = resp_profile.json()
    assert data["email"] == "test@eucrasia.com"

@pytest.mark.asyncio
async def test_create_note(async_client: AsyncClient, sample_practitioner, test_db: AsyncSession):
    ps = PatientSession(session_token_hash="abc", expires_at=datetime.now(timezone.utc) + timedelta(days=1), locale="en")
    test_db.add(ps)
    await test_db.commit()
    await test_db.refresh(ps)
    
    c = Consultation(patient_session_id=ps.id, assigned_practitioner_id=sample_practitioner.id)
    test_db.add(c)
    await test_db.commit()
    await test_db.refresh(c)
    
    resp = await async_client.post("/api/v1/auth/login", json={
        "email": "test@eucrasia.com",
        "password": "password123"
    })
    token = resp.json()["access_token"]
    
    resp_note = await async_client.post(f"/api/v1/cases/{c.id}/notes", headers={"Authorization": f"Bearer {token}"}, json={
        "note_text": "This is a test note",
        "is_private": True
    })
    assert resp_note.status_code == 201
    
    resp_update = await async_client.patch(f"/api/v1/cases/{c.id}/status", headers={"Authorization": f"Bearer {token}"}, json={
        "case_status": "under_review"
    })
    assert resp_update.status_code == 200

@pytest.mark.asyncio
async def test_case_status_update(async_client: AsyncClient):
    pass

@pytest.mark.asyncio
async def test_report_download_unauthorized(async_client: AsyncClient):
    resp = await async_client.get("/api/v1/cases/00000000-0000-0000-0000-000000000000/reports/00000000-0000-0000-0000-000000000000/download")
    assert resp.status_code == 401
