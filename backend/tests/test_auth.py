import pytest

@pytest.mark.asyncio
async def test_login_success(async_client, sample_practitioner):
    response = await async_client.post("/api/v1/auth/login", json={
        "email": "test@eucrasia.com",
        "password": "password123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert response.cookies.get("access_token") is not None

@pytest.mark.asyncio
async def test_login_invalid_password(async_client, sample_practitioner):
    response = await async_client.post("/api/v1/auth/login", json={
        "email": "test@eucrasia.com",
        "password": "wrongpassword"
    })
    assert response.status_code == 401
    
@pytest.mark.asyncio
async def test_me_without_token(async_client):
    response = await async_client.get("/api/v1/auth/me")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_me_with_token(async_client, sample_practitioner):
    login_resp = await async_client.post("/api/v1/auth/login", json={
        "email": "test@eucrasia.com",
        "password": "password123"
    })
    token = login_resp.json()["access_token"]
    
    response = await async_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    if response.status_code != 200:
        print("ERROR RESPONSE:", response.json())
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@eucrasia.com"
